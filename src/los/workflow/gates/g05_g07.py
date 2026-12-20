"""The gates before consummation, disbursement and booking (G-05 to G-07).

Blocker codes (the part before `{n}` is fixed; a determination or a condition adds its own code):

- G-05: `G05_INDETERMINATE_DETERMINATION`, `G05_BEFORE_EARLIEST_CONSUMMATION_DATE`, `DL-13_NOT_MET` to
  `DL-34_NOT_MET` (the condition deadlines of `CONDITION_RULES`), `G05_AT_RISK_DISCLOSURE_MISSING`,
  `G05_JOINT_INTENT_EVIDENCE_MISSING`, `G05_SIGNING_AUTHORITY_MISSING`, `G05_TERMS_MISSING`, `G05_TERMS_DIFFER`,
  `G05_FLOOD_COVERAGE_SHORT`.
- G-06: `G06_DISBURSEMENT_UNKNOWN`, `G06_STATUS`, `G06_LIEN_POSITION_NOT_CONFIRMED`,
  `G06_FLOOD_POLICY_NOT_IN_FORCE`, `G06_FLOOD_COVERAGE_SHORT`, `G06_HAZARD_INSURANCE_MISSING`,
  `G06_CONTRIBUTED_CAPITAL_NOT_VERIFIED`,
  `G06_PAYEE_NOT_VERIFIED`, `G06_NOT_AUTHORIZED`, `G06_AUTHORIZER_IS_RELEASER`, `G06_PAYEE_CHANGER_IS_RELEASER`,
  and the determination codes for AR-16 and AR-19.
- G-07: `G07_LOAN_UNKNOWN`, `G07_TERMS_MISSING`, `G07_TERMS_DIFFER`, `G07_GL_ACCOUNT_MAP_MISSING`,
  `G07_CALL_REPORT_CATEGORY_MISSING`, `G07_RISK_WEIGHT_MISSING`, `G07_CECL_SEGMENT_MISSING`,
  `G07_YBS_FLAGS_MISSING`, `G07_SNAPSHOT_EXISTS`.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.controls import CHANGE_PAYEE_VS_RELEASE, check_duty_pair
from los.deadlines.conditions import condition_state
from los.deadlines.engine import _rules, applies, deadlines_of, event_day, stop_events
from los.errors import ControlError, WorkflowError
from los.rules import determinations
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import Event, events_of
from los.workflow.gates import Blocker, GateResult, condition_blocker, determination_blockers, gate, result_of
from los.workflow.gates.valuation_copy import valuation_copy_assessment
from los.workflow.states import status_of
from los.workflow.terms import reconcile

CONDITION_RULES = (
    "DL-13",
    "DL-14",
    "DL-15",
    "DL-16",
    "DL-17",
    "DL-24",
    "DL-25",
    "DL-26",
    "DL-27",
    "DL-28",
    "DL-29",
    # DL-30 also covers the row "DL-30 score". AR-18 decides which of the two rows applies.
    "DL-30",
    # b03-deadlines-final-status: both duties must be complete before credit is extended.
    "DL-33",
    "DL-34",
)


APPLICANT_ROLES = ("applicant", "co_applicant", "borrower", "co_borrower")
NOT_AN_ENTITY = "sole_proprietorship"
DISBURSEMENT_STATES = ("consummated", "funded")
FLOOD_CONDITION = "DL-28"
DESIGNATED = "designated_loan"
CONTRIBUTED_CAPITAL_EXCLUSION = "contributed_capital"
Y = "Y"
BOOKED_FACTS = (
    ("gl_account_map", "G07_GL_ACCOUNT_MAP_MISSING", "general ledger account map"),
    ("call_report_category", "G07_CALL_REPORT_CATEGORY_MISSING", "Call Report category"),
    ("risk_weight", "G07_RISK_WEIGHT_MISSING", "risk weight"),
    ("cecl_segment", "G07_CECL_SEGMENT_MISSING", "CECL segment"),
)
YBS_FLAGS = ("ybs_young", "ybs_beginning", "ybs_small")


def fact_value(rt: Runtime, entity: str, entity_id: str, attribute: str) -> Any:
    """The current value of a fact, or `None` when the fact is absent."""
    fact = rt.store.get(entity, entity_id, attribute)
    return None if fact is None else fact.value


def _present(value: Any) -> bool:
    return value not in (None, "", [], {}, "Unknown")


def request_ids(rt: Runtime, application_id: str) -> list[str]:
    """The credit requests of an application, in ID order."""
    rows = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (application_id,))
    return [row["id"] for row in rows.fetchall()]


def links_of(rt: Runtime, credit_request_id: str) -> list[dict[str, str]]:
    """The collateral links of a credit request: `{"id": ..., "collateral_id": ...}`, in ID order."""
    rows = rt.conn.execute(
        "SELECT id, collateral_id FROM collateral_link WHERE credit_request_id = ? ORDER BY rowid", (credit_request_id,)
    )
    return [{"id": row["id"], "collateral_id": row["collateral_id"]} for row in rows.fetchall()]


def loan_request(rt: Runtime, loan_id: str) -> tuple[str, str] | None:
    """`(credit_request_id, application_id)` of a loan, or `None` when the loan does not exist."""
    row = rt.conn.execute(
        "SELECT l.credit_request_id AS request_id, c.application_id AS application_id FROM loan l"
        " JOIN credit_request c ON c.id = l.credit_request_id WHERE l.id = ?",
        (loan_id,),
    ).fetchone()
    return None if row is None else (row["request_id"], row["application_id"])


def _day(value: Any, default: date) -> date:
    if value is None:
        return default
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def _territory_cutoff(rt: Runtime, application_id: str, closing_day: date, candidate: Any) -> datetime | None:
    """Resolve the proposed or visible actual closing instant."""
    actual = [
        event
        for event in events_of(rt, application_id, "EV-16")
        if event.occurred_at <= rt.clock.now() and event.recorded_at <= rt.clock.now()
    ]
    try:
        proposed = (
            candidate if isinstance(candidate, datetime) else datetime.fromisoformat(candidate) if candidate else None
        )
        if proposed is not None and (
            proposed.tzinfo is None or proposed.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() != closing_day
        ):
            proposed = None
    except (TypeError, ValueError):
        proposed = None
    if candidate is not None and proposed is None:
        return None
    fallback = (
        rt.clock.now()
        if closing_day >= rt.clock.today()
        else datetime.combine(closing_day, datetime.min.time(), tzinfo=ZoneInfo(INSTITUTION_ZONE))
    )
    cutoff = min((event.occurred_at for event in actual), default=proposed or fallback)
    cutoff = min(cutoff, rt.clock.now())
    return cutoff


def _territory_notices_proved(
    rt: Runtime, application_id: str, request_id: str, institutions: list[str], cutoff: datetime, closing_day: date
) -> bool:
    """Check each identified recipient against the retained N-11 content and time."""
    import json

    from los.errors import FactError
    from los.notices.content import n11_data

    try:
        expected = n11_data(rt, application_id, request_id)
    except (FactError, ControlError):
        expected = None
    sent = rt.conn.execute(
        "SELECT recipient_party_id, sent_at, data_snapshot FROM communication "
        "WHERE application_id = ? AND template_id = 'N-11'",
        (application_id,),
    )
    proved = set()
    for row in sent:
        try:
            when = datetime.fromisoformat(row["sent_at"])
            snapshot = json.loads(row["data_snapshot"])
            if (
                isinstance(snapshot, dict)
                and expected is not None
                and all(snapshot.get(k) == v for k, v in expected.items())
                and when.tzinfo is not None
                and when < cutoff
                and when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() <= closing_day
            ):
                proved.add(row["recipient_party_id"])
        except (TypeError, ValueError):
            continue
    return set(institutions) <= proved


def _zero_peer_signoff(rt: Runtime, application_id: str, fact: Any, cutoff: datetime) -> Any | None:
    """Authenticate a separate attestation of the immediately preceding search."""
    import json

    review = fact.value if fact and isinstance(fact.value, dict) else {}
    signoff = review.get("zero_peer_signoff")
    history = rt.store.history("application", application_id, "territory_review")
    if not isinstance(signoff, dict) or len(history) < 2 or history[-1].fact_id != fact.fact_id:
        return None
    prior = history[-2]
    prior_review = prior.value if isinstance(prior.value, dict) else {}
    search = prior_review.get("similar_credit_search")
    if (
        set(signoff) != {"search_fact_id", "reviewed_by", "reviewed_at"}
        or type(signoff.get("search_fact_id")) is not int
        or signoff["search_fact_id"] != prior.fact_id
        or {k: v for k, v in review.items() if k != "zero_peer_signoff"} != prior_review
        or "zero_peer_signoff" in prior_review
        or prior_review.get("institution_ids") != []
        or prior_review.get("institutions_complete") is not True
        or not isinstance(search, dict)
        or search.get("complete") is not True
        or not isinstance(search.get("basis"), str)
        or not search["basis"].strip()
        or not isinstance(search.get("lender_policy_reference"), str)
        or not search["lender_policy_reference"].strip()
        or search.get("peers") != {}
        or not isinstance(signoff.get("reviewed_by"), str)
        or signoff["reviewed_by"] != fact.collected_by
        or fact.collected_by == prior.collected_by
        or prior.superseded_at != fact.collected_at
        or prior_review.get("reviewed_by") != prior.collected_by
        or fact.source != "document"
        or prior.source != "document"
        or not fact.supporting_document_id
        or not prior.supporting_document_id
        or fact.supporting_document_id == prior.supporting_document_id
    ):
        return None
    try:
        actors = (prior.collected_by, fact.collected_by)
        for actor in actors:
            row = rt.conn.execute("SELECT roles FROM app_user WHERE user_id=?", (actor,)).fetchone()
            if row is None or "compliance" not in json.loads(row["roles"]):
                return None
        search_reviewed = datetime.fromisoformat(prior_review["reviewed_at"])
        searched = datetime.fromisoformat(prior.collected_at)
        signed = datetime.fromisoformat(signoff["reviewed_at"])
        recorded = datetime.fromisoformat(fact.collected_at)
        policy_day = date.fromisoformat(search["lender_policy_date"])
        if (
            any(item.tzinfo is None for item in (search_reviewed, searched, signed, recorded))
            or not search_reviewed <= searched < signed <= recorded < cutoff
            or policy_day > search_reviewed.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        ):
            return None
        from los.rules.sources import DatabaseSource
        from los.suite_data import read_los_policy_adoption

        source = DatabaseSource(rt.conn, rt.catalog, rt.params)
        if source.binding_status() != "matched":
            return None
        adopted_on = recorded.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        for key, expected in (
            ("lender.d05.no_peer_signoff", "independent signoff for no-peer search"),
            (
                "lender.d05.compliance_search_review",
                "Compliance verifies the list search basis institution identity and event order; "
                "uncertain scope is reviewed.",
            ),
        ):
            policy = read_los_policy_adoption(
                rt.conn, key, adopted_on, unit="none", selector="event_date", value_type="text"
            )
            if (
                policy.status != "active"
                or policy.bundle_id != source.matched_release()
                or policy.selected is None
                or policy.selected.value != expected
            ):
                return None
        for doc, actor, deadline in (
            (prior.supporting_document_id, prior.collected_by, searched),
            (fact.supporting_document_id, fact.collected_by, signed),
        ):
            events = [
                event
                for event in events_of(rt, application_id, "application_document_recorded")
                if event.payload.get("document_id") == doc
                and event.recorded_by == actor
                and event.occurred_at <= event.recorded_at <= deadline
            ]
            if len(events) != 1:
                return None
    except (KeyError, TypeError, ValueError):
        return None
    return prior


def _territory_review_blocker(
    rt: Runtime, application_id: str, closing_day: date, candidate: Any = None
) -> Blocker | None:
    """Require scoped evidence in addition to the generic DL-33 event."""
    current = determinations.current(rt.conn, "AR-12", application_id)
    if current is None:
        return None
    if current.subject_entity == "application":
        from los.rules.base import RuleContext, evaluate
        from los.rules.sources import DatabaseSource

        fresh = evaluate(
            "AR-12", RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today()), application_id
        )
        if fresh.outcome != current.outcome or fresh.details.get("operations_counties") != current.details.get(
            "operations_counties"
        ):
            return Blocker(
                "G05_TERRITORY_REVIEW", "Review the current territory classification before closing.", "AR-12"
            )
    if current.outcome not in {"notice_required", "concurrence_required", "board_policy_required"}:
        return None
    fact = rt.store.get("application", application_id, "territory_review")
    review = fact.value if fact and isinstance(fact.value, dict) else {}
    cutoff = _territory_cutoff(rt, application_id, closing_day, candidate)
    if cutoff is None:
        return Blocker("G05_TERRITORY_REVIEW", "Review the proposed closing time and territory evidence.", "AR-12")
    signed_zero_peer = False
    if review.get("institution_ids") == [] and "zero_peer_signoff" in review:
        prior = _zero_peer_signoff(rt, application_id, fact, cutoff)
        if prior is None:
            return Blocker(
                "G05_TERRITORY_NO_PEER_SIGNOFF_REVIEW",
                "Review the independent sign-off for the scoped no-peer search.",
                "AR-12",
            )
        fact, review = prior, prior.value
        signed_zero_peer = True
    counties = current.details.get("operations_counties")
    institutions = review.get("institution_ids")
    links = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
    )
    link_rows = links.fetchall()
    linked = {
        row["party_id"]
        for row in link_rows
        if (role := rt.store.get("application_party", row["id"], "role"))
        and role.value == "territory_notice_institution"
    }
    requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,)).fetchall()
    request_id = requests[0]["id"] if len(requests) == 1 else None
    principal = rt.store.get("application", application_id, "notice_recipient_party_id")
    borrower = (
        principal.value
        if principal
        else next(
            (
                row["party_id"]
                for row in link_rows
                if (role := rt.store.get("application_party", row["id"], "role"))
                and role.value in {"applicant", "borrower"}
            ),
            None,
        )
    )
    form = rt.store.get("credit_request", request_id, "credit_form") if request_id else None
    product = rt.store.get("credit_request", request_id, "product_id") if request_id else None
    valid = (
        fact is not None
        and fact.supporting_document_id is not None
        and any(
            event.payload.get("document_id") == fact.supporting_document_id
            for event in events_of(rt, application_id, "application_document_recorded")
            if event.occurred_at <= rt.clock.now() and event.recorded_at <= rt.clock.now()
        )
        and review.get("application_id") == application_id
        and request_id is not None
        and review.get("credit_request_id") == request_id
        and borrower is not None
        and review.get("borrower_party_id") == borrower
        and form is not None
        and review.get("credit_form") == form.value
        and product is not None
        and review.get("product_id") == product.value
        and isinstance(counties, list)
        and bool(counties)
        and isinstance(review.get("counties"), list)
        and all(isinstance(c, str) for c in review["counties"])
        and set(review["counties"]) == set(counties)
        and isinstance(institutions, list)
        and all(isinstance(item, str) and item for item in institutions)
        and len(set(institutions)) == len(institutions)
        and set(institutions) == linked
        and review.get("institutions_complete") is True
        and isinstance(review.get("reviewed_by"), str)
        and review["reviewed_by"] == fact.collected_by
    )
    if valid:
        import json

        user = rt.conn.execute("SELECT roles FROM app_user WHERE user_id = ?", (review["reviewed_by"],)).fetchone()
        valid = user is not None and "compliance" in json.loads(user["roles"])
    if valid:
        try:
            reviewed = datetime.fromisoformat(review["reviewed_at"])
            collected = datetime.fromisoformat(fact.collected_at)
            valid = (
                reviewed.tzinfo is not None
                and reviewed <= collected <= rt.clock.now()
                and reviewed.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() <= closing_day
            )
        except (KeyError, TypeError, ValueError):
            valid = False
    if valid:
        valid = reviewed < cutoff
    if valid and not institutions and not signed_zero_peer:
        return Blocker(
            "G05_TERRITORY_NO_PEER_SIGNOFF_REVIEW",
            "Record an independent authenticated sign-off for the scoped no-peer search.",
            "AR-12",
        )
    if valid and current.outcome == "notice_required":
        valid = _territory_notices_proved(rt, application_id, request_id, institutions, cutoff, closing_day)
    elif valid:
        concurrence = review.get("concurrences")
        valid = isinstance(concurrence, dict) and set(concurrence) == set(institutions)
        if valid:
            try:
                times = [datetime.fromisoformat(concurrence[item]) for item in institutions]
                valid = all(
                    t.tzinfo is not None
                    and t < cutoff
                    and t.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() <= closing_day
                    for t in times
                )
            except (TypeError, ValueError):
                valid = False
        if current.outcome == "board_policy_required":
            valid = (
                valid
                and review.get("no_significant_volume_shift") is True
                and review.get("loan_designated") is True
                and review.get("monitoring_arranged") is True
            )
    if valid:
        return None
    return Blocker("G05_TERRITORY_REVIEW", "Review the scoped territory evidence before closing.", "AR-12")


# -- insurance (G-05 and G-06) --------------------------------------------------------------------


def _policies_of(rt: Runtime, collateral_id: str) -> list[str]:
    rows = rt.conn.execute("SELECT id FROM insurance_policy WHERE collateral_id = ? ORDER BY rowid", (collateral_id,))
    return [row["id"] for row in rows.fetchall()]


def _active_policy(rt: Runtime, policy_id: str, coverage_type: str, day: date) -> bool:
    """True when the policy is of the type and is in force on `day`. A policy with no type is a flood policy."""
    if (fact_value(rt, "insurance_policy", policy_id, "coverage_type") or "flood") != coverage_type:
        return False
    start = fact_value(rt, "insurance_policy", policy_id, "effective_date")
    end = fact_value(rt, "insurance_policy", policy_id, "expiry_date")
    return start is not None and end is not None and start <= day <= end


def _flood_money(value: Any) -> Decimal | None:
    """Accept only nonnegative, finite money with no fraction of a cent."""
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        return None
    try:
        amount = Decimal(value)
        if not amount.is_finite() or amount < 0 or amount != amount.quantize(Decimal("0.01")):
            return None
        return amount
    except (InvalidOperation, ValueError):
        return None


def _other_live_flood_exposure(rt: Runtime, request_id: str, designated: dict[str, dict[str, Any]]) -> bool:
    """Find another known live request secured by a covered physical building."""
    collateral_ids = set().union(*(item["collaterals"] for item in designated.values()))
    for other in rt.conn.execute("SELECT id FROM credit_request WHERE id != ? ORDER BY rowid", (request_id,)):
        other_id = other["id"]
        has_loan = rt.conn.execute("SELECT 1 FROM loan WHERE credit_request_id = ? LIMIT 1", (other_id,)).fetchone()
        live_amounts = (
            _flood_money(fact_value(rt, "credit_request", other_id, field))
            for field in ("commitment_amount", "outstanding_principal_balance")
        )
        if not has_loan and not any(value is not None and value > 0 for value in live_amounts):
            continue
        for link in links_of(rt, other_id):
            rows = rt.conn.execute(
                "SELECT id FROM structure WHERE collateral_id = ?", (link["collateral_id"],)
            ).fetchall()
            if not rows and link["collateral_id"] in collateral_ids:
                return True
            for row in rows:
                identity = fact_value(rt, "structure", row["id"], "physical_building_id") or row["id"]
                if identity in designated:
                    return True
    return False


@implements("AR-16")
def _flood_coverage_blockers(
    rt: Runtime, request_id: str, day: date, gate_id: str, *, building_only: bool = False
) -> list[Blocker]:
    """Check the loan-wide minimum and the coverage evidence of every designated building."""
    code = f"{gate_id.replace('-', '')}_FLOOD_COVERAGE_SHORT"

    def blocked(reason: str) -> list[Blocker]:
        return [Blocker(code, f"Review flood coverage of credit request '{request_id}': {reason}", "AR-16")]

    links = links_of(rt, request_id)
    collateral_by_link = {link["id"]: link["collateral_id"] for link in links}
    buildings: dict[str, dict[str, Any]] = {}
    required: set[Decimal] = set()
    recorded_contents: list[Any] = []
    for link in links:
        current = determinations.current(rt.conn, "AR-16", link["id"])
        outcome = determinations.effective_outcome(rt.conn, "AR-16", link["id"])
        if current is None or outcome in (None, "indeterminate", "determination_required"):
            return blocked("a flood determination is missing or needs review.")
        entries = current.details.get("buildings")
        if outcome == DESIGNATED:
            total = _flood_money(current.details.get("required_coverage"))
            if total is None or not isinstance(entries, list) or not entries:
                return blocked("the loan minimum or building details are not decided.")
            required.add(total)
            recorded_contents.append(current.details.get("contents"))
        elif not entries:
            continue
        if not isinstance(entries, list):
            return blocked("building details need review.")
        for building in entries:
            if not isinstance(building, dict) or not isinstance(building.get("building_id"), str):
                return blocked("a building identity is missing.")
            building_id = building["building_id"]
            status = building.get("status")
            if not building_id or status not in {DESIGNATED, "exempt", "not_in_sfha", "in_sfha_no_nfip"}:
                return blocked("a building determination needs review.")
            cap = _flood_money(building.get("cap")) if status == DESIGNATED else None
            if status == DESIGNATED and (cap is None or cap <= 0):
                return blocked("a designated building has no insurable limit.")
            category = building.get("nfip_limit_key")
            existing = buildings.get(building_id)
            if existing and (existing["status"], existing["cap"], existing["nfip_limit_key"]) != (
                status,
                cap,
                category,
            ):
                return blocked("the same building has conflicting determinations.")
            if existing is None:
                existing = buildings[building_id] = {
                    "status": status,
                    "cap": cap,
                    "nfip_limit_key": category,
                    "collaterals": set(),
                }
            collateral = building.get("collateral_id")
            if collateral not in collateral_by_link.values():
                return blocked("a building is not linked to this credit request.")
            existing["collaterals"].add(collateral)
            linked_ids = building.get("link_ids", [])
            if not isinstance(linked_ids, list) or any(item not in collateral_by_link for item in linked_ids):
                return blocked("a building link is not part of this credit request.")
            existing["collaterals"].update(collateral_by_link[item] for item in linked_ids)
    if not required:
        return []
    if len(required) != 1:
        return blocked("the loan minimum differs between determinations.")
    minimum = next(iter(required))
    if minimum == 0:
        return blocked("the zero balance does not establish coverage for the prospective extension.")
    designated = {key: value for key, value in buildings.items() if value["status"] == DESIGNATED}
    if not designated:
        return blocked("no designated building is identified.")
    from los.rules.ar16_flood import contents_scope
    from los.rules.base import MissingFact, RuleContext
    from los.rules.sources import DatabaseSource

    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), day)
    scope_buildings = [
        {"building_id": key, "status": value["status"], "nfip_limit_key": value["nfip_limit_key"]}
        for key, value in buildings.items()
    ]
    explicit_allocation = False
    if ctx.binding_status() != "legacy":
        adoption = ctx.policy_adoption(
            "lender.d12.building_contents_allocations", unit="none", selector="event_date", value_type="text"
        )
        if ctx.binding_status() != "matched" or adoption.bundle_id != ctx.matched_release():
            return blocked("the dated allocation policy needs review.")
        if adoption.status == "active":
            if (
                adoption.selected is None
                or adoption.selected.value != "separate documented building and pledged contents"
            ):
                return blocked("the dated allocation policy needs review.")
            explicit_allocation = True
        elif adoption.status != "before_adoption":
            return blocked("the dated allocation policy needs review.")
    if explicit_allocation:
        for key, expected in (
            ("lender.d12.disputed_policy_review", "qualified reviewer for disputed private or mutual aid policy"),
            ("lender.d12.mandatory_acceptance", "preserve mandatory acceptance rights"),
        ):
            review_policy = ctx.policy_adoption(key, unit="none", selector="event_date", value_type="text")
            if (
                review_policy.status != "active"
                or review_policy.bundle_id != ctx.matched_release()
                or review_policy.selected is None
                or review_policy.selected.value != expected
            ):
                return blocked("the dated private policy review requirements need review.")
    contents = None
    if not building_only:
        try:
            contents = contents_scope(ctx, request_id, scope_buildings)
        except MissingFact:
            return blocked("the pledged contents and their coverage limit need review.")
        if any(item != contents for item in recorded_contents):
            return blocked("the pledged contents changed after the flood determination.")
    contents_coverage = Decimal("0")
    if _other_live_flood_exposure(rt, request_id, designated):
        return blocked("another live loan or commitment shares a covered building; review the combined exposure.")
    coverage = dict.fromkeys(designated, Decimal("0"))
    policies = {policy for link in links for policy in _policies_of(rt, link["collateral_id"])}
    identities: dict[tuple[str, str], tuple[Decimal, Any, Decimal]] = {}
    for policy in sorted(policies):
        if not _active_policy(rt, policy, "flood", day):
            continue
        allocation = fact_value(rt, "insurance_policy", policy, "building_allocations")
        collateral = rt.conn.execute("SELECT collateral_id FROM insurance_policy WHERE id = ?", (policy,)).fetchone()[0]
        eligible = [key for key, value in designated.items() if collateral in value["collaterals"]]
        if not eligible and not (isinstance(allocation, dict) and set(allocation) & designated.keys()):
            continue
        kind = fact_value(rt, "insurance_policy", policy, "policy_kind")
        if kind not in (None, "nfip", "private"):
            return blocked("the flood policy kind needs review.")
        if kind == "private":
            basis = fact_value(rt, "insurance_policy", policy, "private_policy_basis")
            assessment = fact_value(rt, "insurance_policy", policy, "flood_private_acceptance")
            names = (
                "policy_kind",
                "private_policy_basis",
                "building_coverage",
                "building_allocations",
                "effective_date",
                "expiry_date",
                "coverage_type",
                "contents_coverage",
                "flood_contents_building_id",
                "carrier",
                "policy_number",
            )
            versions = {
                name: fact.fact_id if (fact := rt.store.get("insurance_policy", policy, name)) else None
                for name in names
            }
            if (
                not isinstance(assessment, dict)
                or assessment.get("policy_id") != policy
                or assessment.get("basis") != basis
                or basis
                not in {
                    "compliance_aid_statement",
                    "mandatory_acceptance_reviewed",
                    "discretionary_acceptance",
                    "mutual_aid",
                }
                or assessment.get("accepted") is not True
                or not isinstance(assessment.get("reference"), str)
                or not assessment["reference"].strip()
                or not isinstance(assessment.get("reviewed_by"), str)
                or not assessment["reviewed_by"].strip()
                or assessment.get("fact_versions") != versions
            ):
                return blocked("the private flood policy needs a current documented staff acceptance review.")
            if explicit_allocation and basis in {"discretionary_acceptance", "mutual_aid"}:
                from los.services.flood_policy_review import valid as valid_dispute_review

                app = rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request_id,)).fetchone()
                if app is None or not valid_dispute_review(rt, app[0], request_id, policy):
                    return blocked("the private or mutual-aid policy needs qualified dispute review.")
        limit = _flood_money(fact_value(rt, "insurance_policy", policy, "building_coverage"))
        if limit is None:
            return blocked("an active flood policy has no valid building coverage amount.")
        if allocation is None:
            if explicit_allocation:
                return blocked("the building allocation is not documented.")
            if len(eligible) != 1 or sum(collateral in item["collaterals"] for item in buildings.values()) != 1:
                return blocked("the policy does not identify coverage for each building.")
            allocations = {eligible[0]: limit}
        elif isinstance(allocation, dict) and allocation:
            allocations = {key: _flood_money(value) for key, value in allocation.items()}
            if any(not isinstance(key, str) or not key or value is None for key, value in allocations.items()):
                return blocked("the building allocation is malformed.")
            if sum(allocations.values(), Decimal("0")) > limit:
                return blocked("the building allocation exceeds the policy limit.")
        else:
            return blocked("the building allocation is missing or malformed.")
        contents_limit = Decimal("0")
        if contents:
            target = fact_value(rt, "insurance_policy", policy, "flood_contents_building_id")
            raw_contents = fact_value(rt, "insurance_policy", policy, "contents_coverage")
            if target == contents["building_id"] and collateral in designated[target]["collaterals"]:
                contents_limit = _flood_money(raw_contents)
                if contents_limit is None:
                    return blocked("the pledged contents coverage amount needs review.")
        carrier = fact_value(rt, "insurance_policy", policy, "carrier")
        number = fact_value(rt, "insurance_policy", policy, "policy_number")
        if carrier and number:
            identity = (str(carrier).strip().casefold(), str(number).strip().casefold())
            previous = identities.get(identity)
            if previous is not None:
                if previous != (limit, allocations, contents_limit):
                    return blocked("duplicate policy identity has conflicting coverage.")
                continue
            identities[identity] = (limit, allocations, contents_limit)
        contents_coverage += contents_limit
        for building_id, amount in allocations.items():
            if building_id in coverage:
                coverage[building_id] += amount
    credited = sum((min(coverage[key], value["cap"]) for key, value in designated.items()), Decimal("0"))
    if contents:
        if contents_coverage <= 0:
            return blocked("the pledged contents have no scoped coverage.")
        credited += min(contents_coverage, Decimal(contents["cap"]))
    if any(value <= 0 for value in coverage.values()) or credited < minimum:
        return blocked(f"required coverage is {minimum:.2f}; supported coverage is {credited:.2f}.")
    return []


# -- G-05 -----------------------------------------------------------------------------------------


def _indeterminate_blockers(rt: Runtime, application_id: str) -> list[Blocker]:
    """One blocker for each current determination of the application that is `indeterminate`."""
    subjects = [application_id]
    for credit_request_id in request_ids(rt, application_id):
        subjects.append(credit_request_id)
        for link in links_of(rt, credit_request_id):
            subjects.extend([link["id"], link["collateral_id"]])
    blockers: list[Blocker] = []
    for subject in dict.fromkeys(subjects):
        rows = rt.conn.execute(
            "SELECT DISTINCT rule_id FROM determination WHERE subject_id = ? AND superseded_at IS NULL"
            " ORDER BY rule_id",
            (subject,),
        ).fetchall()
        for row in rows:
            if row["rule_id"] == "G-03":
                # Joint intent at closing is assessed from current facts below, not an offer exception.
                continue
            if row["rule_id"] == "AR-22":
                # The closing ATR check below uses the executed terms and the time of the obligation.
                continue
            outcome = determinations.effective_outcome(rt.conn, row["rule_id"], subject)
            current = determinations.current(rt.conn, "AR-14", subject) if row["rule_id"] == "AR-14" else None
            actual_ybs_unknown = (
                row["rule_id"] == "AR-14"
                and current is not None
                and (
                    current.details.get("scope_status") == "unresolved"
                    or (
                        current.outcome == "indeterminate"
                        and current.details.get("scope_status") not in ("included", "excluded")
                    )
                )
            )
            actual_respa = determinations.current(rt.conn, "AR-20", subject) if row["rule_id"] == "AR-20" else None
            actual_respa_unknown = actual_respa is not None and determinations.is_blocking(actual_respa.outcome)
            if determinations.is_blocking(outcome) or actual_ybs_unknown or actual_respa_unknown:
                blockers.append(
                    Blocker(
                        "G05_INDETERMINATE_DETERMINATION",
                        f"The determination {row['rule_id']} of '{subject}' is indeterminate. A fact is missing.",
                        row["rule_id"],
                    )
                )
    return blockers


def _hpml_subordinate_without_principal(rt: Runtime, request_id: str, actual: Any, cutoff: datetime) -> bool:
    """Recognize a genuine subordinate result that did not read any principal."""
    if actual.details.get("appraisal_exemption") == "small_loan":
        return False
    receipt = actual.details.get("threshold_receipt")
    if receipt is not None:
        from los.rules.base import RuleContext, evaluate
        from los.rules.sources import DatabaseSource

        if not isinstance(receipt, dict):
            return False
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), cutoff.date())
        fresh = evaluate("AR-05", ctx, request_id)
        if (
            fresh.outcome != actual.outcome
            or fresh.details.get("threshold_receipt") != receipt
            or fresh.details.get("threshold") != actual.details.get("threshold")
            or ctx.facts_read != actual.facts_read
        ):
            return False
    else:
        from los.rules.sources import DatabaseSource

        if DatabaseSource(rt.conn, rt.catalog, rt.params).binding_status() != "legacy":
            return False
        if "hpml_spread_subordinate" not in actual.params_read:
            return False
        found = rt.params.get("hpml_spread_subordinate", cutoff.date())
        if found is None or str(found[1]) != str(actual.params_read["hpml_spread_subordinate"]):
            return False
        try:
            if Decimal(str(found[0])) != Decimal(str(actual.details.get("threshold"))):
                return False
        except (InvalidOperation, TypeError, ValueError):
            return False
    collateral = actual.details.get("principal_dwelling_collateral_id")
    for key, version in actual.facts_read.items():
        parts = key.split(":")
        if len(parts) != 3 or parts[0] != "collateral_link" or parts[2] != "lien_position":
            continue
        link = rt.conn.execute(
            "SELECT 1 FROM collateral_link WHERE id=? AND credit_request_id=? AND collateral_id=?",
            (parts[1], request_id, collateral),
        ).fetchone()
        fact = rt.store.get("collateral_link", parts[1], "lien_position")
        if link and fact and str(fact.fact_id) == str(version) and type(fact.value) is int and fact.value > 1:
            try:
                collected = datetime.fromisoformat(fact.collected_at)
                evaluated = datetime.fromisoformat(actual.evaluated_at)
                return collected.utcoffset() is not None and collected <= evaluated
            except (TypeError, ValueError):
                return False
    return False


def _hpml_principal_matches(rt: Runtime, request_id: str, actual: Any, cutoff: datetime | None) -> bool:
    """Compare the determination's selected fact version with this request's executed terms."""
    from los.rules.ar05_hpml import PRINCIPAL_FIELDS

    if cutoff is None or cutoff.utcoffset() is None or cutoff > rt.clock.now():
        return False
    try:
        evaluated = datetime.fromisoformat(actual.evaluated_at)
        if evaluated.utcoffset() is None or evaluated > cutoff:
            return False
    except (TypeError, ValueError):
        return False
    names = PRINCIPAL_FIELDS
    selected = next(
        (
            fact
            for name in names
            if (fact := rt.store.get("credit_request", request_id, name)) is not None and fact.value is not None
        ),
        None,
    )
    read_names = [name for name in names if f"credit_request:{request_id}:{name}" in actual.facts_read]
    if not read_names:
        return _hpml_subordinate_without_principal(rt, request_id, actual, cutoff)
    if selected is None or actual.facts_read.get(f"credit_request:{request_id}:{selected.attribute}") != str(
        selected.fact_id
    ):
        return False
    executed = rt.conn.execute(
        "SELECT amount, recorded_at FROM term_set WHERE credit_request_id=? AND stage='executed' "
        "ORDER BY term_set_id DESC LIMIT 1",
        (request_id,),
    ).fetchone()
    if executed is None:
        return False
    try:
        recorded = datetime.fromisoformat(executed["recorded_at"])
        collected = datetime.fromisoformat(selected.collected_at)
        if any(instant.utcoffset() is None or instant > cutoff for instant in (recorded, collected)):
            return False
        if collected > evaluated:
            return False
        amount = Decimal(str(executed["amount"]))
        return amount.is_finite() and amount == Decimal(str(selected.value))
    except (InvalidOperation, TypeError, ValueError):
        return False


def _current_approval_day(rt: Runtime, application_id: str, requests: list[str]) -> date | None:
    """Use an actual current approval only when its terms and scope still match."""
    from los.workflow.terms import current_terms

    events = events_of(rt, application_id, "EV-10")
    if not events or not requests:
        return None
    event = events[-1]
    if (
        event.occurred_at.utcoffset() is None
        or event.recorded_at.utcoffset() is None
        or event.occurred_at > rt.clock.now()
        or event.recorded_at > rt.clock.now()
        or event.payload.get("state") != "approved"
        or event.payload.get("approved_request_ids") != sorted(requests)
    ):
        return None
    decision_id = event.payload.get("decision_id")
    if (
        not isinstance(decision_id, str)
        or not rt.conn.execute(
            "SELECT 1 FROM credit_decision WHERE id=? AND application_id=?", (decision_id, application_id)
        ).fetchone()
    ):
        return None
    decision = rt.store.get("credit_decision", decision_id, "decision")
    decided = rt.store.get("credit_decision", decision_id, "decided_at")
    if (
        not decision
        or decision.value != event.payload.get("decision")
        or not decided
        or decided.value != event.occurred_at
    ):
        return None
    for request in requests:
        approved = current_terms(rt, request, "approved")
        executed = current_terms(rt, request, "executed")
        row = rt.conn.execute(
            "SELECT recorded_at, recorded_by FROM term_set WHERE credit_request_id=? AND stage='approved' "
            "ORDER BY term_set_id DESC LIMIT 1",
            (request,),
        ).fetchone()
        if not approved or approved != executed or not row or row["recorded_by"] != event.recorded_by:
            return None
        try:
            if datetime.fromisoformat(row["recorded_at"]) != event.recorded_at:
                return None
        except (TypeError, ValueError):
            return None
    scope = determinations.current(rt.conn, "AR-11", application_id)
    if scope is None or scope.outcome != "part_time":
        return None
    for key, version in scope.facts_read.items():
        parts = key.split(":", 2)
        if len(parts) != 3:
            return None
        fact = rt.store.get(*parts)
        if fact is None or str(fact.fact_id) != str(version):
            return None
        try:
            if datetime.fromisoformat(fact.collected_at) > event.recorded_at:
                return None
        except (TypeError, ValueError):
            return None
    return event.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()


def _hpml_appraisal_blockers(rt: Runtime, application_id: str, closing: date, cutoff: datetime | None) -> list[Blocker]:
    """Check modeled second-appraisal evidence against each actual request result."""
    blockers = []
    versions: dict[str, Event] | None = None
    requests = request_ids(rt, application_id)
    for request_id in requests:
        actual = determinations.current(rt.conn, "AR-05", request_id)
        from los.controls import checked_dated_policy

        if (
            actual is not None
            and actual.outcome in {"hpml", "not_hpml"}
            and (
                not checked_dated_policy(
                    rt,
                    "lender.d10.consummation_principal",
                    closing,
                    selector="consummation_date",
                    expected="principal at consummation",
                )
                or not _hpml_principal_matches(rt, request_id, actual, cutoff)
            )
        ):
            blockers.append(
                Blocker(
                    "G05_HPML_PRINCIPAL_REVIEW",
                    f"Review the HPML principal for '{request_id}' against executed terms.",
                    "AR-05",
                )
            )
        if actual is None or actual.outcome != "hpml":
            continue
        if not checked_dated_policy(
            rt,
            "lender.d09.historic_replay",
            closing,
            selector="event_date",
            expected="retain valid dated historical scenarios",
        ):
            blockers.append(
                Blocker("G05_HPML_HISTORY_REVIEW", f"Review the HPML history policy for '{request_id}'.", "AR-05")
            )
        details = actual.details
        if details.get("appraisal_exemption") in {"streamlined_refinance", "mobile_home_boat_trailer"}:
            blockers.append(
                Blocker(
                    "G05_HPML_DUTY_UNVERIFIED",
                    f"Review the HPML appraisal exemption for '{request_id}' using current supporting criteria.",
                    "AR-05",
                )
            )
        if details.get("appraisal_exemption") == "small_loan":
            from los.rules.ar05_hpml import _loan_amount
            from los.rules.base import MissingFact, RuleContext
            from los.rules.sources import DatabaseSource

            context = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), closing)
            try:
                binding = context.binding_status()
                if binding == "matched":
                    selected = context.setting(
                        "hpml.appraisal.small_loan_exemption",
                        unit="USD",
                        selector="consummation_date",
                        value_type="decimal",
                        as_of=closing,
                    )
                    if selected is None:
                        raise MissingFact("parameter", "hpml.appraisal.small_loan_exemption", "dated_row")
                    limit = selected.value
                elif binding == "legacy":
                    limit = context.param(
                        f"hpml_appraisal_exemption.{closing.year}.amount"
                    )  # check_rule_reads: ignore (annual table)
                else:
                    raise MissingFact("parameter", "hpml.appraisal.small_loan_exemption", "verified_release")
                valid_small_loan = _loan_amount(context, request_id) <= limit
            except MissingFact:
                valid_small_loan = False
            if not valid_small_loan:
                blockers.append(
                    Blocker(
                        "G05_HPML_DUTY_UNVERIFIED",
                        f"Review the HPML small-loan appraisal exemption for '{request_id}' at consummation.",
                        "AR-05",
                    )
                )
        if details.get("appraisal_exemption") == "qualified_mortgage":
            from los.services.atr import supports_qm_appraisal_exemption

            if not supports_qm_appraisal_exemption(rt, request_id, closing):
                blockers.append(
                    Blocker(
                        "G05_HPML_DUTY_UNVERIFIED",
                        f"Review the HPML appraisal exemption for '{request_id}' using the current closing evidence.",
                        "AR-05",
                    )
                )
        for key, label in (("escrow_required", "escrow"), ("appraisal_required", "first appraisal")):
            if key in details and (details[key] is None or str(details[key]).lower() == "unknown"):
                blockers.append(
                    Blocker(
                        "G05_HPML_DUTY_UNVERIFIED", f"The HPML {label} duty for '{request_id}' is not decided.", "AR-05"
                    )
                )
        status = details.get("second_appraisal_status")
        live_reason = None
        if status == "not_required" and details.get("appraisal_required") is True:
            from los.rules.ar05_hpml import InvalidResaleChronology, _is_dwelling_purchase, _resale_appraisal
            from los.rules.base import MissingFact, RuleContext
            from los.rules.sources import DatabaseSource

            context = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), closing)
            try:
                if _is_dwelling_purchase(context, request_id):
                    collateral_id = details.get("principal_dwelling_collateral_id")
                    if not isinstance(collateral_id, str):
                        raise MissingFact("credit_request", request_id, "hpml_prior_sale_evidence")
                    required, _ = _resale_appraisal(context, request_id, collateral_id)
                    status = "required" if required else "not_required"
            except (MissingFact, InvalidResaleChronology):
                status = "pending"
                live_reason = "Current written prior sale and agreement review is missing, stale or conflicting."
        if status == "pending":
            reason = live_reason or details.get("second_appraisal_reason")
            explanation = f" {reason.strip()}" if isinstance(reason, str) and reason.strip() else ""
            blockers.append(
                Blocker(
                    "G05_HPML_SECOND_APPRAISAL_PENDING",
                    f"The second appraisal for '{request_id}' is pending.{explanation}",
                    "AR-05",
                )
            )
            continue
        if status != "required" and details.get("second_appraisal_required") is not True:
            continue
        collateral = details.get("principal_dwelling_collateral_id")
        if collateral not in {link["collateral_id"] for link in links_of(rt, request_id)}:
            collateral = None
        shared = collateral is not None and any(
            collateral in {link["collateral_id"] for link in links_of(rt, other)}
            for other in requests
            if other != request_id
        )
        if versions is None:
            versions = {}
            for event in events_of(rt, application_id, "EV-08"):
                valuation_id = event.payload.get("valuation_id")
                if not isinstance(valuation_id, str):
                    continue
                prior = versions.get(valuation_id)
                if prior is None or (event.occurred_at, event.event_id) > (prior.occurred_at, prior.event_id):
                    versions[valuation_id] = event
        evaluators: set[str] = set()
        for valuation_id, version in versions.items():
            scoped = version.payload.get("credit_request_id")
            if event_day(version) > closing or (scoped != request_id and (shared or scoped is not None)):
                continue
            row = rt.conn.execute("SELECT collateral_id FROM valuation WHERE id = ?", (valuation_id,)).fetchone()
            if row is None or collateral is None or row["collateral_id"] != collateral:
                continue
            facts = rt.store.current("valuation", valuation_id)
            values = {name: fact.value for name, fact in facts.items()}
            completed = values.get("completed_at")
            evaluator = values.get("evaluator_party_id")
            if not (
                isinstance(completed, datetime) and isinstance(evaluator, str) and evaluator and evaluator != "Unknown"
            ):
                continue
            if rt.conn.execute("SELECT 1 FROM party WHERE id = ?", (evaluator,)).fetchone() is None:
                continue
            expiry = values.get("credential_expiry")
            completion_day = completed.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
            if completion_day > closing or (isinstance(expiry, date) and expiry < completion_day):
                continue
            if (
                values.get("valuation_kind") == "appraisal"
                and values.get("credential") in {"state_licensed", "state_certified"}
                and values.get("interior_inspection") == "Y"
            ):
                evaluators.add(evaluator)
        if len(evaluators) < 2:
            scope = (
                " Identify which appraisals support this request when requests share the dwelling." if shared else ""
            )
            blockers.append(
                Blocker(
                    "G05_HPML_SECOND_APPRAISAL_REQUIRED",
                    f"The request '{request_id}' needs two completed appraisals for its dwelling, "
                    f"with different evaluators and recorded licensed or certified credentials.{scope}",
                    "AR-05",
                )
            )
    return blockers


def _duty_blocker(rt: Runtime, application_id: str, rule_id: str) -> Blocker | None:
    """`condition_blocker` for any deadline rule of the list, also a rule with a day count.

    A condition that `condition_state` calls `open` blocks also when its rows say that it passes. Thus the list
    of conditions and the gate agree.

    `condition_blocker` reads the deadline rows. With no row it asks `condition_state`, which knows only the
    rules with the method `condition` or `function`. For a rule with a day count and no row, the duty is open
    when the rule applies (an absent or `indeterminate` determination counts as applies, DT-1).
    """
    family = [r for r in _rules(rt) if r.spec_id == rule_id or r.spec_id.startswith(rule_id + " ")]
    has_row = any(d.deadline_rule_id == rule_id for d in deadlines_of(rt, application_id))
    is_condition = bool(family) and all(r.method in ("condition", "function") for r in family)
    # A rule with a second row ID ("DL-30 score") can be met with no row under its own ID. `condition_blocker`
    # reads only the own ID, so `condition_state`, which reads each row of the rule, decides here.
    if is_condition and not has_row and len(family) > 1 and condition_state(rt, application_id, rule_id) == "met":
        return None
    if has_row or not family or is_condition:
        found = condition_blocker(rt, application_id, rule_id)
        if found is None and is_condition and condition_state(rt, application_id, rule_id) == "open":
            text = f"The condition {rule_id} is not satisfied. No record of it is on file."
            found = Blocker(f"{rule_id}_NOT_MET", text, rule_id)
        return found
    if any(applies(rt, application_id, r) for r in family if r.spec_id == rule_id):
        return Blocker(
            f"{rule_id}_NOT_MET", f"The condition {rule_id} is not satisfied. No record of it is on file.", rule_id
        )
    return None


def _roles(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    return [str(item) for item in value] if isinstance(value, list) else []


def _party_blockers(rt: Runtime, application_id: str) -> list[Blocker]:
    blockers: list[Blocker] = []
    rows = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall()
    applicants = [
        r for r in rows if set(_roles(fact_value(rt, "application_party", r["id"], "role"))) & set(APPLICANT_ROLES)
    ]
    from los.rules.ar_joint_intent import assess_joint_intent
    from los.rules.base import RuleContext
    from los.rules.sources import DatabaseSource

    context = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
    assessment = assess_joint_intent(context, application_id)
    if assessment.outcome not in {"not_joint", "joint_intent_proved"}:
        blockers.append(
            Blocker(
                "G05_JOINT_INTENT_EVIDENCE_MISSING",
                "The application does not establish joint intent at application for each applicant.",
                "G-05",
            )
        )
    for row in applicants:
        party_kind = fact_value(rt, "party", row["party_id"], "party_kind")
        entity_type = fact_value(rt, "party", row["party_id"], "entity_type")
        if party_kind != "legal_entity" and (not _present(entity_type) or entity_type == NOT_AN_ENTITY):
            continue
        if not _present(fact_value(rt, "application_party", row["id"], "signing_authority_evidence")):
            blockers.append(
                Blocker(
                    "G05_SIGNING_AUTHORITY_MISSING",
                    f"The entity borrower '{row['party_id']}' has no evidence of signing authority.",
                    "G-05",
                )
            )
    return blockers


def _stock_blockers(rt: Runtime, credit_request_ids: list[str]) -> list[Blocker]:
    blockers: list[Blocker] = []
    for credit_request_id in credit_request_ids:
        rows = rt.conn.execute(
            "SELECT id FROM stock_purchase WHERE credit_request_id = ? ORDER BY rowid", (credit_request_id,)
        ).fetchall()
        for row in rows:
            if not _present(fact_value(rt, "stock_purchase", row["id"], "at_risk_disclosure_id")):
                blockers.append(
                    Blocker(
                        "G05_AT_RISK_DISCLOSURE_MISSING",
                        f"The stock purchase '{row['id']}' has no at-risk disclosure on file.",
                        "G-05",
                    )
                )
    return blockers


@implements("IC-3", "201")
def _terms_blockers(rt: Runtime, credit_request_ids: list[str], stage_a: str, stage_b: str, code: str, gate_id: str):
    """One blocker for each credit request whose two term sets differ or are missing (IC-3)."""
    blockers: list[Blocker] = []
    for credit_request_id in credit_request_ids:
        try:
            differences = reconcile(rt, credit_request_id, stage_a, stage_b)
        except WorkflowError as error:
            blockers.append(Blocker(f"{gate_id.replace('-', '')}_TERMS_MISSING", error.message, gate_id))
            continue
        if differences:
            text = "; ".join(f"{d.field}: {stage_a} {d.value_a}, {stage_b} {d.value_b}" for d in differences)
            blockers.append(
                Blocker(
                    code, f"The terms of '{credit_request_id}' differ between {stage_a} and {stage_b}: {text}.", gate_id
                )
            )
    return blockers


@implements("DL-06")
def _pending_corrected_receipts(rt: Runtime, application_id: str, closing_date: date) -> set[str]:
    """Find scoped corrections that require a new wait and lack qualifying receipt evidence."""
    from los.deadlines.trid import CORRECTED_CD_RECEIVED

    received = {
        (event.payload.get("credit_request_id"), event.payload.get("communication_id"))
        for event in events_of(rt, application_id, CORRECTED_CD_RECEIVED)
        if event_day(event) <= closing_date
        and isinstance(event.payload.get("credit_request_id"), str)
        and isinstance(event.payload.get("communication_id"), str)
    }
    pending = set()
    for event in events_of(rt, application_id, "notice_sent:N-08-CD"):
        payload = event.payload
        correction = payload.get("correction")
        request = payload.get("credit_request_id")
        identifiers = payload.get("communication_ids")
        if (
            isinstance(correction, dict)
            and correction.get("new_wait_required") is True
            and isinstance(request, str)
            and request
            and isinstance(identifiers, list)
            and identifiers
            and isinstance(identifiers[0], str)
            and event_day(event) <= closing_date
            and (request, identifiers[0]) not in received
        ):
            pending.add(request)
    return pending


@gate("G-05")
@implements("G-05", "201")
def consummation_gate(rt: Runtime, application_id: str, **context: Any) -> GateResult:
    """Stop consummation until each condition of G-05 holds. `context["consummation_date"]` defaults to today."""
    blockers = _indeterminate_blockers(rt, application_id)
    from los.workflow.gates.mla_mapr_draft import mapr_blockers, prepayment_blockers

    consummation_date = _day(context.get("consummation_date"), rt.clock.today())
    revisions = rt.conn.execute(
        "SELECT v.* FROM valuation_version v JOIN event e ON e.event_id = v.event_id "
        "WHERE v.application_id = ? AND v.predecessor_event_id IS NOT NULL "
        "AND date(e.occurred_at) <= ? AND v.event_id = (SELECT MAX(x.event_id) FROM valuation_version x "
        "JOIN event xe ON xe.event_id = x.event_id WHERE x.application_id = v.application_id "
        "AND x.valuation_id = v.valuation_id AND date(xe.occurred_at) <= ?)",
        (application_id, consummation_date.isoformat(), consummation_date.isoformat()),
    ).fetchall()
    for revision in revisions:
        reviewed = rt.conn.execute(
            "SELECT 1 FROM valuation_revision_review WHERE event_id = ?", (revision["event_id"],)
        ).fetchone()
        reliance = rt.store.get("valuation", revision["valuation_id"], "relied_on_for_decision")
        if not reviewed or reliance is None or reliance.value is not True:
            blockers.append(
                Blocker(
                    "G05_VALUATION_REVISION_REVIEW",
                    "An independent underwriter must review the revised valuation before closing.",
                    "AR-13",
                )
            )
    blockers.extend(mapr_blockers(rt, application_id, "G-05", expected_advance_on=consummation_date))
    blockers.extend(prepayment_blockers(rt, application_id))
    from los.workflow.gates.mla_terms_draft import terms_blockers

    blockers.extend(terms_blockers(rt, application_id, "G-05", expected_advance_on=consummation_date))
    if consummation_date < rt.clock.today():
        from los.workflow.gates.mla_coverage_draft import coverage_state

        scoped_events = events_of(rt, application_id, "mla_transaction_attested_draft")
        for request_row in rt.conn.execute("SELECT id FROM credit_request WHERE application_id=?", (application_id,)):
            request = request_row["id"]
            scoped = any(
                event.payload.get("credit_request_id") == request
                and event.occurred_at <= rt.clock.now()
                and event.recorded_at <= rt.clock.now()
                and event.evidence_document_ids
                for event in scoped_events
            )
            prior_covered = rt.conn.execute(
                "SELECT 1 FROM determination WHERE rule_id='AR-21' AND subject_id=? AND outcome='covered' LIMIT 1",
                (request,),
            ).fetchone()
            if scoped or prior_covered or coverage_state(rt, application_id, request) in ("covered", "review"):
                blockers.append(
                    Blocker(
                        "G05_MLA_HISTORICAL_REVIEW",
                        f"Review historical military lending coverage, rate and contract evidence for '{request}'.",
                        "240",
                    )
                )
    hpml_cutoff = _territory_cutoff(rt, application_id, consummation_date, context.get("consummation_at"))
    blockers.extend(_hpml_appraisal_blockers(rt, application_id, consummation_date, hpml_cutoff))
    from los.deadlines.fca_eir_evidence import grouped_notice_status

    grouped_eir = grouped_notice_status(rt, application_id, no_later_than=consummation_date)
    if grouped_eir is not None and not all(grouped_eir.values()):
        blockers.append(
            Blocker(
                "DL-24_NOT_MET",
                "Each applicable credit request needs its current written disclosure by closing.",
                "DL-24",
            )
        )
    ids = request_ids(rt, application_id)
    from los.deadlines.ended_duties import lifecycle
    from los.deadlines.mla_disclosure_evidence_private import assess_party, obligation_time
    from los.deadlines.mla_disclosure_occurrence_private import active_scopes, covered_requests

    mla_epoch = lifecycle(rt, application_id).epoch
    mla_when = obligation_time(
        rt, application_id, requested_day=consummation_date, candidate=context.get("consummation_at")
    )
    from los.workflow.gates.atr import blockers as atr_blockers

    blockers.extend(atr_blockers(rt, application_id, "G-05", at=mla_when))
    mla_scopes = active_scopes(rt, application_id)
    for request in covered_requests(rt, application_id):
        if not any(scope[0] == request for scope in mla_scopes):
            blockers.append(Blocker("DL-41_NOT_MET", f"The covered borrowers for '{request}' need review.", "DL-41"))
    from los.deadlines.mla_regz_evidence_draft import assessed as assessed_regz
    from los.workflow.gates.mla_coverage_draft import coverage_state

    for request, party, _ in mla_scopes:
        if (
            coverage_state(rt, application_id, request) == "covered"
            and assessed_regz(rt, application_id, request, party, mla_when) is None
        ):
            blockers.append(
                Blocker(
                    "G05_MLA_REGZ_REVIEW",
                    f"The Regulation Z disclosure for '{party}' on '{request}' needs separate evidence.",
                    "244",
                )
            )
        assessment = assess_party(rt, application_id, request, party, obligation_at=mla_when, not_before=mla_epoch)
        if assessment.status != "met":
            blockers.append(
                Blocker("DL-41_NOT_MET", f"The MLA disclosure for '{party}' on '{request}' needs evidence.", "DL-41")
            )
    from los.deadlines.engine import TRID_CLOCK_REVIEW

    for deadline in deadlines_of(rt, application_id):
        if deadline.status == "open" and deadline.note == TRID_CLOCK_REVIEW:
            blockers.append(
                Blocker(
                    f"{deadline.deadline_rule_id}_SOURCE_REVIEW",
                    f"The dated clock for {deadline.deadline_rule_id} needs review.",
                    deadline.deadline_rule_id,
                )
            )
    waiting = [r for r in _rules(rt) if r.spec_id in ("DL-02", "DL-05")]
    recorded_waits = {
        d.deadline_rule_id
        for d in deadlines_of(rt, application_id)
        if d.status in ("open", "met", "waived") and d.due_at is not None
    }
    for rule in waiting:
        if applies(rt, application_id, rule) and rule.spec_id not in recorded_waits:
            blockers.append(
                Blocker(f"{rule.spec_id}_NOT_MET", f"The event for {rule.spec_id} is not on file.", rule.spec_id)
            )
    correction_rule = next((rule for rule in _rules(rt) if rule.spec_id == "DL-06"), None)
    if correction_rule is not None and applies(rt, application_id, correction_rule):
        for request in sorted(_pending_corrected_receipts(rt, application_id, consummation_date)):
            blockers.append(
                Blocker(
                    "DL-06_NOT_MET",
                    f"The corrected Closing Disclosure for '{request}' needs receipt evidence.",
                    "DL-06",
                )
            )
    earliest = max(
        (
            d.due_at
            for d in deadlines_of(rt, application_id)
            if d.deadline_rule_id not in ("DL-14 waiting", "DL-16 waiting")
            and d.status in ("open", "met")
            and d.cls == "M"
            and d.due_at is not None
            and any(r.spec_id == d.deadline_rule_id and r.method == "not_before" for r in _rules(rt))
        ),
        default=None,
    )
    for spec_id, hpml in (("DL-14", False), ("DL-16", True)):
        rule = next((r for r in _rules(rt) if r.spec_id == spec_id), None)
        if rule and applies(rt, application_id, rule):
            valid, reason, copy_wait = valuation_copy_assessment(rt, application_id, consummation_date, hpml=hpml)
            if copy_wait is not None:
                earliest = max(earliest, copy_wait) if earliest else copy_wait
                if hpml:
                    blockers.append(Blocker(f"{spec_id}_NOT_MET", reason, spec_id))
            elif not valid:
                blockers.append(Blocker(f"{spec_id}_NOT_MET", reason, spec_id))
    if earliest is not None and consummation_date < earliest:
        blockers.append(
            Blocker(
                "G05_BEFORE_EARLIEST_CONSUMMATION_DATE",
                f"Consummation on {consummation_date.isoformat()} is before the earliest date {earliest.isoformat()}.",
                "DL-R2",
            )
        )
    from los.deadlines.flood_sibling_evidence import flood_notice_timing_blocked

    if flood_notice_timing_blocked(rt, application_id, consummation_date):
        blockers.append(Blocker("DL-27_NOT_MET", "Review the flood notice timing before closing.", "DL-27"))
    from los.services.flood_notice_review import blocked as flood_notice_policy_blocked

    if flood_notice_policy_blocked(rt, application_id, consummation_date):
        blockers.append(Blocker("DL27_POLICY_REVIEW", "Review flood notice servicing and content evidence.", "DL-27"))
    for rule_id in CONDITION_RULES:
        if rule_id in ("DL-14", "DL-16") or (
            rule_id == "DL-24" and grouped_eir is not None and not all(grouped_eir.values())
        ):
            continue
        found = _duty_blocker(rt, application_id, rule_id)
        if found is not None:
            blockers.append(found)
    territory = _territory_review_blocker(rt, application_id, consummation_date, context.get("consummation_at"))
    if territory is not None:
        blockers.append(territory)
    if condition_state(rt, application_id, "DL-17") != "not_applicable" and not any(
        blocker.code == "DL-17_NOT_MET" for blocker in blockers
    ):
        escrow_rule = next((rule for rule in _rules(rt) if rule.spec_id == "DL-17"), None)
        if escrow_rule is not None and not stop_events(rt, application_id, escrow_rule, as_of=mla_when):
            blockers.append(
                Blocker(
                    "DL-17_NOT_MET",
                    "Each applicable request needs an established escrow account before consummation.",
                    "DL-17",
                )
            )
    from los.workflow.gates.g01_g04 import ar11_scope_blockers

    approval_day = _current_approval_day(rt, application_id, ids)
    blockers.extend(ar11_scope_blockers(rt, application_id, "G05", as_of=approval_day or consummation_date))
    for credit_request_id in ids:
        blockers.extend(_flood_coverage_blockers(rt, credit_request_id, consummation_date, "G-05"))
    blockers.extend(_stock_blockers(rt, ids))
    blockers.extend(_party_blockers(rt, application_id))
    blockers.extend(_terms_blockers(rt, ids, "approved", "executed", "G05_TERMS_DIFFER", "G-05"))
    return result_of(blockers)


# -- G-06 -----------------------------------------------------------------------------------------


def _insurance_blockers(rt: Runtime, application_id: str, links: list[dict[str, str]]):
    blockers: list[Blocker] = []
    flood_in_force = any(
        _active_policy(rt, policy, "flood", rt.clock.today())
        for link in links
        for policy in _policies_of(rt, link["collateral_id"])
    )
    for link in links:
        collateral_id = link["collateral_id"]
        policies = _policies_of(rt, collateral_id)
        today = rt.clock.today()
        found = determination_blockers(rt, link["id"], ["AR-16"])
        blockers.extend(found)
        if not found and determinations.effective_outcome(rt.conn, "AR-16", link["id"]) == DESIGNATED:
            unmet = condition_blocker(rt, application_id, FLOOD_CONDITION)
            if unmet is not None or not flood_in_force:
                blockers.append(
                    Blocker(
                        "G06_FLOOD_POLICY_NOT_IN_FORCE",
                        f"The collateral '{collateral_id}' has no evidence of flood insurance in force.",
                        FLOOD_CONDITION,
                    )
                )
        has_structure = fact_value(rt, "collateral", collateral_id, "has_structure") == Y or (
            rt.conn.execute("SELECT 1 FROM structure WHERE collateral_id = ?", (collateral_id,)).fetchone() is not None
        )
        if not has_structure:
            continue
        if not any(_active_policy(rt, policy_id, "hazard", today) for policy_id in policies):
            blockers.append(
                Blocker(
                    "G06_HAZARD_INSURANCE_MISSING",
                    f"The collateral '{collateral_id}' has a structure and no hazard insurance in force.",
                    "G-06",
                )
            )
    return blockers


def _capital_blockers(rt: Runtime, disbursement_id: str, credit_request_id: str) -> list[Blocker]:
    found = determination_blockers(rt, credit_request_id, ["AR-19"])
    if found:
        return found
    current = determinations.current(rt.conn, "AR-19", credit_request_id)
    if (
        current is not None
        and current.rule_version == "1"
        and current.outcome == "not_hvcre"
        and current.details.get("exclusion") in {"contributed_capital", "agricultural_land"}
    ):
        return [
            Blocker(
                "G06_AR19_REEVALUATION_REQUIRED",
                "Re-evaluate the legacy HVCRE exclusion using current evidence before releasing funds.",
                "AR-19",
            )
        ]
    named = (
        determinations.effective_outcome(rt.conn, "AR-19", credit_request_id) == "not_hvcre"
        and current is not None
        and current.details.get("exclusion") == CONTRIBUTED_CAPITAL_EXCLUSION
    )
    nominal = fact_value(rt, "disbursement", disbursement_id, "nominal") is True
    verified = fact_value(rt, "credit_request", credit_request_id, "contribution_before_first_advance") == Y
    if named and not nominal and not verified:
        return [
            Blocker(
                "G06_CONTRIBUTED_CAPITAL_NOT_VERIFIED",
                "The HVCRE exclusion relies on contributed capital. It is not verified before this advance.",
                "AR-19",
            )
        ]
    return []


def _duty_blockers(rt: Runtime, application_id: str, disbursement_id: str, releaser: str | None) -> list[Blocker]:
    authorizer = fact_value(rt, "disbursement", disbursement_id, "authorized_by")
    blockers: list[Blocker] = []
    if not _present(authorizer):
        blockers.append(Blocker("G06_NOT_AUTHORIZED", "The disbursement is not authorized.", "203"))
    if not releaser:
        return blockers
    # The disbursement record requires two different users, even with an IC-2 control on file.
    # See f04-review-workflow-disbursement-separation.
    if authorizer == releaser:
        blockers.append(Blocker("G06_AUTHORIZER_IS_RELEASER", "The disbursement authorizer cannot release it.", "203"))
    payee = rt.store.get("disbursement", disbursement_id, "payee")
    try:
        check_duty_pair(rt, application_id, CHANGE_PAYEE_VS_RELEASE, [payee.collected_by] if payee else [], releaser)
    except ControlError as error:
        blockers.append(Blocker("G06_PAYEE_CHANGER_IS_RELEASER", error.message, "203"))
    return blockers


@gate("G-06")
@implements("G-06", "203")
def disbursement_gate(rt: Runtime, application_id: str, *, disbursement_id: str, **context: Any) -> GateResult:
    """Stop a release until each condition of G-06 holds. `context["released_by"]` names the releaser."""
    row = rt.conn.execute(
        "SELECT d.loan_id AS loan_id FROM disbursement d WHERE d.id = ?", (disbursement_id,)
    ).fetchone()
    found = None if row is None else loan_request(rt, row["loan_id"])
    if found is None or found[1] != application_id:
        return result_of(
            [
                Blocker(
                    "G06_DISBURSEMENT_UNKNOWN",
                    f"The disbursement '{disbursement_id}' is not a disbursement of '{application_id}'.",
                    "G-06",
                )
            ]
        )
    credit_request_id = found[0]
    blockers: list[Blocker] = []
    status = status_of(rt, application_id)
    if status not in DISBURSEMENT_STATES:
        blockers.append(
            Blocker("G06_STATUS", f"The application is '{status}'. A release needs 'consummated' or 'funded'.", "G-06")
        )
    links = links_of(rt, credit_request_id)
    for link in links:
        if fact_value(rt, "collateral_link", link["id"], "lien_position_confirmed") is not True:
            blockers.append(
                Blocker(
                    "G06_LIEN_POSITION_NOT_CONFIRMED",
                    f"The lien position of the collateral link '{link['id']}' is not confirmed.",
                    "G-06",
                )
            )
    blockers.extend(_insurance_blockers(rt, application_id, links))
    blockers.extend(_flood_coverage_blockers(rt, credit_request_id, rt.clock.today(), "G-06"))
    blockers.extend(_capital_blockers(rt, disbursement_id, credit_request_id))
    payee = fact_value(rt, "disbursement", disbursement_id, "payee")
    if not _present(payee) or not _present(fact_value(rt, "disbursement", disbursement_id, "payee_verification")):
        blockers.append(Blocker("G06_PAYEE_NOT_VERIFIED", "The payee is not verified.", "203"))
    releaser = context.get("released_by") or fact_value(rt, "disbursement", disbursement_id, "released_by")
    blockers.extend(_duty_blockers(rt, application_id, disbursement_id, releaser))
    return result_of(blockers)


# -- G-07 -----------------------------------------------------------------------------------------


@gate("G-07")
@implements("G-07", "202")
def booking_gate(rt: Runtime, application_id: str, *, loan_id: str, **context: Any) -> GateResult:
    """Stop booking until the booked terms equal the executed terms and the booking facts are set."""
    found = loan_request(rt, loan_id)
    if found is None or found[1] != application_id:
        return result_of(
            [Blocker("G07_LOAN_UNKNOWN", f"The loan '{loan_id}' is not a loan of '{application_id}'.", "G-07")]
        )
    blockers = _terms_blockers(rt, [found[0]], "approved", "executed", "G07_TERMS_DIFFER", "G-07")
    blockers.extend(_terms_blockers(rt, [found[0]], "executed", "booked", "G07_TERMS_DIFFER", "G-07"))
    for attribute, code, label in BOOKED_FACTS:
        if not _present(fact_value(rt, "loan", loan_id, attribute)):
            blockers.append(Blocker(code, f"The {label} of the loan '{loan_id}' is not set.", "G-07"))
    # Scope and flags must be supported by the actual determination, not an override or stale loan flags.
    ybs = determinations.current(rt.conn, "AR-14", found[0])
    scope = ybs.details.get("scope_status") if ybs else None
    if ybs is None or scope not in ("included", "excluded") or ybs.outcome == "indeterminate":
        blockers.append(Blocker("G07_YBS_FLAGS_MISSING", "The YBS classification is not established.", "G-07"))
    elif scope == "excluded":
        if ybs.outcome != "not_applicable":
            blockers.append(Blocker("G07_YBS_FLAGS_MISSING", "The YBS classification is inconsistent.", "G-07"))
    else:
        flags = {name: ybs.details.get(name.removeprefix("ybs_")) for name in YBS_FLAGS}
        missing = [
            name
            for name, value in flags.items()
            if type(value) is not bool or fact_value(rt, "loan", loan_id, name) is not value
        ]
        if ybs.outcome not in ("ybs", "not_ybs") or missing:
            blockers.append(
                Blocker("G07_YBS_FLAGS_MISSING", "The YBS flags do not match the supported classification.", "G-07")
            )
    if rt.conn.execute("SELECT 1 FROM origination_snapshot WHERE loan_id = ?", (loan_id,)).fetchone() is not None:
        blockers.append(
            Blocker("G07_SNAPSHOT_EXISTS", f"The origination snapshot of '{loan_id}' is written already.", "G-07")
        )
    return result_of(blockers)
