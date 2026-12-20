"""The gates before fees, verification, the credit decision and the adverse action notice (G-01 to G-04).

Blocker codes:

- G-01: `G01_NO_LOAN_ESTIMATE_RECEIPT`, `G01_NO_INTENT_TO_PROCEED`, `G01_REQUEST_NOT_IN_APPLICATION`, and the
  determination codes `AR-04_MISSING`, `AR-04_INDETERMINATE`.
- G-02: `G02_NO_LOAN_ESTIMATE`, and the determination codes for AR-04.
- G-03: `G03_STATUS`, `G03_AR10_INELIGIBLE`, `G03_AR11_PROHIBITED_SPECULATION`, `G03_AR11_PORTFOLIO_CAP_EXCEEDED`,
  `G03_AR12_NO_RECORD`, `G03_AR15_NOT_WITHIN_LIMIT`, `G03_IDENTITY_NOT_VERIFIED`, `G03_ALERT_NOT_DISPOSITIONED`,
  `G03_VALUATION_MISSING`, `G03_VALUATION_CREDENTIAL`, `G03_INTERIOR_INSPECTION`, and the determination codes
  for AR-10, AR-11, AR-12, AR-13 and AR-15.
- G-04: `G04_DECISION_UNKNOWN`, `G04_NO_REASONS`, `G04_REASON_NOT_IN_CODE_SET`, `G04_REASONS_NOT_REVIEWED`,
  `G04_REVIEWER_IS_DECIDER`, `G04_CONSUMER_REPORT_CONTENT`, `G04_REVIEW_RIGHTS_MISSING`, and the determination
  codes for AR-17.
"""

from __future__ import annotations

from datetime import datetime, time
from typing import Any
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.deadlines.trid import receipt_day
from los.errors import ControlError, FactError
from los.notices.render import _consumer_report_content
from los.reports.classification import supported_activity
from los.rules import determinations
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import events_of
from los.workflow.gates import Blocker, GateResult, determination_blockers, gate, result_of
from los.workflow.states import status_of

LOAN_ESTIMATE_EVENT = "EV-05"
LOAN_ESTIMATE_RECEIVED = "notice_received:N-08-LE"
INTENT_TO_PROCEED_EVENT = "EV-06"
CREDIT_REPORT_FEE = "credit_report"
COVERED = "covered"
DECISION_STATES = ("complete", "underwriting")
REVIEW_RIGHTS_PARAMETERS = ("review_request_days", "ecoa_agency_name_address")
ALERT_NONE = "none"
VERIFIED = "verified"
Y = "Y"
CERTIFIED_ONLY = ("state_certified",)
LICENSED_OR_CERTIFIED = ("state_certified", "state_licensed")


def _fact(rt: Runtime, entity: str, entity_id: str, attribute: str) -> Any:
    fact = rt.store.get(entity, entity_id, attribute)
    return None if fact is None else fact.value


def _request_ids(rt: Runtime, application_id: str) -> list[str]:
    rows = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (application_id,))
    return [row["id"] for row in rows.fetchall()]


# -- G-01 and G-02 --------------------------------------------------------------------------------


def _loan_estimate_receipt(rt: Runtime, application_id: str) -> datetime | None:
    """Return the first receipt that occurred. Date-only evidence has day precision."""
    now = rt.clock.now()
    zone = ZoneInfo(INSTITUTION_ZONE)
    receipts = []
    # The send records EV-05. A recorded receipt of the sent notice has its own event.
    found = events_of(rt, application_id, LOAN_ESTIMATE_EVENT) + events_of(rt, application_id, LOAN_ESTIMATE_RECEIVED)
    for event in found:
        if event.occurred_at > now:
            continue
        actual = str(event.payload.get("received_at") or "")
        if len(actual) > 10:
            receipt = datetime.fromisoformat(actual)
            if receipt.tzinfo is None:
                receipt = receipt.replace(tzinfo=zone)
        elif not actual and event.payload.get("receipt_basis") == "actual":
            receipt = event.occurred_at
        else:
            receipt = datetime.combine(receipt_day(rt, event, presumed_by_default=True), time.min, tzinfo=zone)
        if receipt <= now:
            receipts.append(receipt)
    return min(receipts, default=None)


@gate("G-01")
@implements("G-01", "058")
def fee_gate(rt: Runtime, application_id: str, *, credit_request_id: str, fee_type: str) -> GateResult:
    """Stop a fee (not a bona fide credit report fee) on a TRID loan before EV-05 is received and EV-06 is filed."""
    owner = rt.conn.execute("SELECT application_id FROM credit_request WHERE id = ?", (credit_request_id,)).fetchone()
    if owner is None or owner["application_id"] != application_id:
        return result_of(
            [
                Blocker(
                    "G01_REQUEST_NOT_IN_APPLICATION",
                    f"The credit request '{credit_request_id}' is not in the application '{application_id}'.",
                    "G-01",
                )
            ]
        )
    blockers = determination_blockers(rt, credit_request_id, ["AR-04"])
    if blockers:
        return result_of(blockers)
    if determinations.effective_outcome(rt.conn, "AR-04", credit_request_id) != COVERED:
        return result_of([])
    if fee_type == CREDIT_REPORT_FEE:
        return result_of([])
    receipt = _loan_estimate_receipt(rt, application_id)
    if receipt is None:
        blockers.append(
            Blocker(
                "G01_NO_LOAN_ESTIMATE_RECEIPT",
                f"A fee of the type {fee_type.replace('_', ' ')} is not allowed before the consumer receives "
                "the Loan Estimate (EV-05).",
                "G-01",
            )
        )
    now = rt.clock.now()
    if not any(
        event.occurred_at <= now and (receipt is None or receipt <= event.occurred_at)
        for event in events_of(rt, application_id, INTENT_TO_PROCEED_EVENT)
    ):
        blockers.append(
            Blocker(
                "G01_NO_INTENT_TO_PROCEED",
                f"A fee of the type {fee_type.replace('_', ' ')} needs intent to proceed (EV-06) after the consumer "
                "receives the Loan Estimate.",
                "G-01",
            )
        )
    return result_of(blockers)


@gate("G-02")
@implements("G-02")
def verification_documents_gate(rt: Runtime, application_id: str, **context: Any) -> GateResult:
    """Stop a request for verification documents on a TRID loan before the Loan Estimate is provided (EV-05).

    `context["credit_request_id"]` limits the check to one credit request. With none, each request counts.
    """
    wanted = context.get("credit_request_id")
    request_ids = _request_ids(rt, application_id)
    if wanted:
        if wanted not in request_ids:
            return result_of(
                [Blocker("G02_REQUEST_NOT_IN_APPLICATION", "The credit request is not in this application.", "G-02")]
            )
        request_ids = [wanted]
    blockers: list[Blocker] = []
    covered = False
    for credit_request_id in request_ids:
        found = determination_blockers(rt, credit_request_id, ["AR-04"])
        blockers.extend(found)
        if not found and determinations.effective_outcome(rt.conn, "AR-04", credit_request_id) == COVERED:
            covered = True
    if blockers:
        return result_of(blockers)
    if covered and not any(e.occurred_at <= rt.clock.now() for e in events_of(rt, application_id, LOAN_ESTIMATE_EVENT)):
        return result_of(
            [
                Blocker(
                    "G02_NO_LOAN_ESTIMATE",
                    "Verification documents cannot be required before the Loan Estimate is provided (EV-05).",
                    "G-02",
                )
            ]
        )
    return result_of([])


# -- G-03 -----------------------------------------------------------------------------------------


def _borrower_ids(rt: Runtime, application_id: str) -> list[str]:
    """The parties with primary liability. A link with no liability fact counts (the more restrictive reading)."""
    rows = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall()
    return [
        row["party_id"] for row in rows if _fact(rt, "application_party", row["id"], "liability") in (None, "primary")
    ]


def _records(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _identity_blockers(rt: Runtime, application_id: str) -> list[Blocker]:
    blockers: list[Blocker] = []
    for party_id in _borrower_ids(rt, application_id):
        records = _records(_fact(rt, "party", party_id, "identity_verification"))
        if not records or str(records[-1].get("result", "")).lower() != VERIFIED:
            blockers.append(
                Blocker(
                    "G03_IDENTITY_NOT_VERIFIED",
                    f"The identity of the party '{party_id}' is not verified.",
                    "G-03",
                )
            )
        alert = _fact(rt, "party", party_id, "alert_status")
        flags = _records(_fact(rt, "party", party_id, "red_flags"))
        if alert != ALERT_NONE and (not flags or any(not str(f.get("disposition", "")).strip() for f in flags)):
            blockers.append(
                Blocker(
                    "G03_ALERT_NOT_DISPOSITIONED",
                    f"The party '{party_id}' has an alert (or an unknown status) and a red flag has no disposition.",
                    "G-03",
                )
            )
    return blockers


def _valuation_blockers(rt: Runtime, application_id: str) -> list[Blocker]:
    blockers: list[Blocker] = []
    links = rt.conn.execute(
        "SELECT id, collateral_id FROM collateral_link WHERE credit_request_id IN"
        " (SELECT id FROM credit_request WHERE application_id = ?) ORDER BY rowid",
        (application_id,),
    ).fetchall()
    for link in links:
        found = determination_blockers(rt, link["id"], ["AR-13"])
        if found:
            blockers.extend(found)
            continue
        outcome = determinations.effective_outcome(rt.conn, "AR-13", link["id"])
        if outcome == "not_real_estate":
            continue
        details = determinations.current(rt.conn, "AR-13", link["id"]).details  # type: ignore[union-attr]
        valuations = [
            row["id"]
            for row in rt.conn.execute(
                "SELECT id FROM valuation WHERE collateral_id = ? ORDER BY rowid", (link["collateral_id"],)
            ).fetchall()
            if _fact(rt, "valuation", row["id"], "relied_on_for_decision") is True
        ]
        if not valuations:
            blockers.append(
                Blocker(
                    "G03_VALUATION_MISSING",
                    f"The collateral link '{link['id']}' has no valuation that the decision relies on.",
                    "G-03",
                )
            )
            continue
        allowed = {"appraisal_certified": CERTIFIED_ONLY, "appraisal_licensed_or_certified": LICENSED_OR_CERTIFIED}
        credentials = allowed.get(str(outcome))
        for valuation_id in valuations:
            kind = _fact(rt, "valuation", valuation_id, "valuation_kind")
            if credentials is not None and kind is not None and kind != "appraisal":
                blockers.append(
                    Blocker(
                        "G03_APPRAISAL_KIND",
                        f"The valuation '{valuation_id}' must be an appraisal for this collateral (AR-13).",
                        "AR-13",
                    )
                )
            credential = _fact(rt, "valuation", valuation_id, "credential")
            if credentials is not None and credential not in credentials:
                blockers.append(
                    Blocker(
                        "G03_VALUATION_CREDENTIAL",
                        f"The valuation '{valuation_id}' needs the credential: {', '.join(credentials)}.",
                        "AR-13",
                    )
                )
            interior = details.get("interior_visit_required") in (True, "true", "True")
            if interior and _fact(rt, "valuation", valuation_id, "interior_inspection") != Y:
                blockers.append(
                    Blocker(
                        "G03_INTERIOR_INSPECTION",
                        f"The valuation '{valuation_id}' needs an interior inspection (AR-05, AR-13).",
                        "AR-13",
                    )
                )
    return blockers


def joint_offer_exception(rt: Runtime, application_id: str) -> tuple[str, int | None]:
    """Assess actual intent and return a matching approved demo exception ID, if any."""
    from los.rules.ar_joint_intent import assess_joint_intent
    from los.rules.base import RuleContext
    from los.rules.sources import DatabaseSource

    joint_context = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
    joint = assess_joint_intent(joint_context, application_id)
    if joint.outcome == "late_joint_intent":
        stored = determinations.current(rt.conn, "G-03", application_id)
        approved = determinations.approved_override_of(rt.conn, stored.determination_id) if stored else None
        matching = (
            stored is not None
            and stored.outcome == joint.outcome
            and stored.details == joint.details
            and stored.facts_read == joint_context.facts_read
            and stored.missing_facts == joint.missing_facts
        )
        if matching and approved and approved["outcome"] == "late_demo_exception":
            return joint.outcome, approved["override_id"]
    return joint.outcome, None


@gate("G-03")
@implements("G-03")
def decision_gate(rt: Runtime, application_id: str, **context: Any) -> GateResult:
    """Stop the credit decision. Denial checks only status; offer checks also assess joint intent."""
    blockers: list[Blocker] = []
    status = status_of(rt, application_id)
    if status not in DECISION_STATES:
        blockers.append(
            Blocker(
                "G03_STATUS", f"The application is '{status}'. A decision needs 'complete' or 'underwriting'.", "G-03"
            )
        )
    if context.get("decision") == "deny":
        return result_of(blockers)
    from los.workflow.gates.atr import blockers as atr_blockers

    blockers.extend(
        atr_blockers(
            rt, application_id, "G-03", proposed_terms=context.get("proposed_terms"), decision=context.get("decision")
        )
    )
    from los.workflow.gates.mla_mapr_draft import mapr_blockers

    blockers.extend(mapr_blockers(rt, application_id, "G-03", context.get("proposed_terms")))
    from los.workflow.gates.mla_terms_draft import terms_blockers

    blockers.extend(terms_blockers(rt, application_id, "G-03", context.get("proposed_terms")))
    from los.services.organizations import valid_pair

    institution = _fact(rt, "application", application_id, "originating_institution_id")
    office = _fact(rt, "application", application_id, "originating_office_id")
    if not valid_pair(rt, institution, office):
        blockers.append(Blocker("G03_ORGANIZATION_MISSING", "Record the institution and its office.", "028"))
    activity_codes = {item.code for item in rt.catalog.codes("credit_request.business_activity_class")}
    for row in rt.conn.execute(
        "SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (application_id,)
    ):
        request_id = row["id"]
        purpose = determinations.effective_outcome(rt.conn, "AR-01", request_id)
        if purpose in {"business_commercial", "agricultural"}:
            facts = {
                "business_activity_class": _fact(rt, "credit_request", request_id, "business_activity_class"),
                "classification_basis": _fact(rt, "credit_request", request_id, "classification_basis"),
            }
            if supported_activity(facts, rt.clock.today(), activity_codes) is None:
                blockers.append(
                    Blocker(
                        "G03_ACTIVITY_CLASS_MISSING",
                        f"Credit request {request_id} needs a supported business activity class.",
                        "041",
                    )
                )
    joint_outcome, exception_id = joint_offer_exception(rt, application_id)
    if joint_outcome == "late_joint_intent":
        if exception_id is None:
            blockers.append(
                Blocker("G03_JOINT_INTENT_LATE", "Joint intent was stated after the application date.", "G-03")
            )
    elif joint_outcome not in {"not_joint", "joint_intent_proved"}:
        blockers.append(
            Blocker(
                "G03_JOINT_INTENT_MISSING",
                "Joint intent at application is not established for every applicant.",
                "G-03",
            )
        )

    found = determination_blockers(rt, application_id, ["AR-10", "AR-11", "AR-12", "AR-15"])
    ar15 = determinations.current(rt.conn, "AR-15", application_id)
    if ar15 is not None and {"included_guarantees", "recorded_exposure"} <= ar15.details.keys():
        found = [
            Blocker(item.code, ar15.rationale, item.spec_id) if item.code == "AR-15_INDETERMINATE" else item
            for item in found
        ]
    blockers.extend(found)

    def outcome(rule_id: str) -> str | None:
        return determinations.effective_outcome(rt.conn, rule_id, application_id)

    if outcome("AR-10") == "ineligible":
        blockers.append(Blocker("G03_AR10_INELIGIBLE", "The borrower is not eligible (AR-10).", "AR-10"))
    for found in ("prohibited_speculation", "portfolio_cap_exceeded"):
        if outcome("AR-11") == found:
            blockers.append(
                Blocker(
                    f"G03_AR11_{found.upper()}",
                    f"The scope of financing is outside the rules: {found} (AR-11).",
                    "AR-11",
                )
            )
    blockers.extend(ar11_scope_blockers(rt, application_id, "G03"))
    territory = determinations.current(rt.conn, "AR-12", application_id)
    decided = outcome("AR-12") not in (None, "indeterminate")
    if territory is not None and decided and territory.details.get("record_on_file") is not True:
        blockers.append(Blocker("G03_AR12_NO_RECORD", "The territory record is not on file (AR-12).", "AR-12"))
    if outcome("AR-15") == "over_limit":
        blockers.append(Blocker("G03_AR15_NOT_WITHIN_LIMIT", "The loan is over the lending limit (AR-15).", "AR-15"))
    blockers.extend(_identity_blockers(rt, application_id))
    blockers.extend(_valuation_blockers(rt, application_id))
    return result_of(blockers)


def ar11_scope_blockers(rt: Runtime, application_id: str, gate_code: str, *, as_of=None) -> list[Blocker]:
    """Hold a recorded out-of-scope purpose at an offer or closing."""
    blockers: list[Blocker] = []
    outcome = determinations.effective_outcome(rt.conn, "AR-11", application_id)
    scope = determinations.current(rt.conn, "AR-11", application_id)
    if scope and outcome == "part_time":
        from los.rules.base import RuleContext
        from los.rules.sources import DatabaseSource

        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), as_of or rt.clock.today())
        if ctx.binding_status() != "legacy":
            policy = ctx.policy_adoption(
                "lender.d15.part_time_approval", unit="none", selector="event_date", value_type="text"
            )
            if (
                policy.status == "active"
                and policy.selected.value == "second credit approval and stressed cash flow for less than full time"
            ):
                blockers.extend(
                    [
                        Blocker(
                            f"{gate_code}_D15_SECOND_APPROVAL_REVIEW",
                            "Record an independent second credit approval for the part-time operation.",
                            "AR-11",
                        ),
                        Blocker(
                            f"{gate_code}_D15_STRESS_WORKSHEET_REVIEW",
                            "Record and review a stressed cash-flow worksheet for the part-time operation.",
                            "AR-11",
                        ),
                    ]
                )
            elif policy.status != "before_adoption":
                blockers.append(
                    Blocker(f"{gate_code}_D15_POLICY_REVIEW", "Review the dated part-time approval policy.", "AR-11")
                )
    if scope and outcome in ("full_time", "part_time", "essentially_other_than_farming"):
        from los.rules.ar11_scope_of_financing import _allocations_outside_scope
        from los.rules.base import MissingFact, RuleContext
        from los.rules.sources import DatabaseSource

        recorded = scope.details.get("purpose_allocation_ids_outside_scope")
        known = isinstance(recorded, list) and all(isinstance(item, str) and item for item in recorded)
        allocations = rt.conn.execute(
            "SELECT 1 FROM purpose_allocation pa JOIN credit_request cr ON cr.id = pa.credit_request_id "
            "WHERE cr.application_id = ? LIMIT 1",
            (application_id,),
        ).fetchone()
        unknown = not known and outcome != "full_time" and not allocations
        outside = set(recorded if known else [])
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
        try:
            outside.update(item for item, _ in _allocations_outside_scope(ctx, application_id, outcome))
        except MissingFact:
            unknown = True
        if unknown:
            blockers.append(
                Blocker(f"{gate_code}_AR11_SCOPE_UNKNOWN", "Review the financing purpose scope (AR-11).", "AR-11")
            )
        if outside:
            blockers.append(
                Blocker(
                    f"{gate_code}_AR11_OUTSIDE_SCOPE",
                    "Purposes outside the financing scope (AR-11): " + ", ".join(sorted(outside)) + ".",
                    "AR-11",
                )
            )
    return blockers


# -- G-04 -----------------------------------------------------------------------------------------


def _review_rights_available(rt: Runtime) -> bool:
    today = rt.clock.today()
    return all(rt.params.get(name, today) is not None for name in REVIEW_RIGHTS_PARAMETERS)


@gate("G-04")
@implements("G-04", "022", "023")
def adverse_action_gate(rt: Runtime, application_id: str, *, decision_id: str, **context: Any) -> GateResult:
    """Stop an adverse action notice until the reasons are ranked and reviewed and the notice content is on file."""
    row = rt.conn.execute("SELECT application_id FROM credit_decision WHERE id = ?", (decision_id,)).fetchone()
    if row is None or row["application_id"] != application_id:
        return result_of(
            [
                Blocker(
                    "G04_DECISION_UNKNOWN",
                    f"The decision '{decision_id}' is not a decision of '{application_id}'.",
                    "G-04",
                )
            ]
        )
    blockers: list[Blocker] = []
    reasons = _fact(rt, "credit_decision", decision_id, "adverse_reasons")
    items = reasons if isinstance(reasons, list) else []
    if not items:
        blockers.append(Blocker("G04_NO_REASONS", "The decision has no ranked reasons.", "G-04"))
    for item in items:
        code = item.get("code") if isinstance(item, dict) else item
        if not isinstance(code, str) or not rt.catalog.has_code("DenialReason", code):
            blockers.append(Blocker("G04_REASON_NOT_IN_CODE_SET", f"'{code}' is not a code of DenialReason.", "G-04"))
    reviewers = _fact(rt, "credit_decision", decision_id, "reasons_reviewed_by")
    reviewers = [reviewers] if isinstance(reviewers, str) else list(reviewers or [])
    deciders = _fact(rt, "credit_decision", decision_id, "decided_by") or []
    if not reviewers:
        blockers.append(
            Blocker("G04_REASONS_NOT_REVIEWED", "No reviewer confirmed the reasons against the file.", "G-04")
        )
    elif not set(reviewers) - set(deciders):
        blockers.append(
            Blocker("G04_REVIEWER_IS_DECIDER", "A reviewer other than the decider must confirm the reasons.", "G-04")
        )
    found = determination_blockers(rt, application_id, ["AR-17"])
    blockers.extend(found)
    if not found and determinations.effective_outcome(rt.conn, "AR-17", application_id) == "content_required":
        try:
            _consumer_report_content(rt, application_id)
        except (ControlError, FactError) as error:
            blockers.append(Blocker("G04_CONSUMER_REPORT_CONTENT", error.message, "AR-17"))
    if not _review_rights_available(rt):
        blockers.append(
            Blocker(
                "G04_REVIEW_RIGHTS_MISSING", "The review-rights text is not available (a parameter is not set).", "G-04"
            )
        )
    return result_of(blockers)
