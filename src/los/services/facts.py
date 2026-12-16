"""Record facts for the screens: one transaction, a clear error, and the TRID elements.

Specification Part II sections 0.4 and 3.3, requirements 056 and 059. `record_facts` is the one way for a
service or a screen to write the facts of an entity row. `create_row` makes the key row first.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from los.db.connection import transaction
from los.db.schema import parent_table
from los.db.views import quote_identifier
from los.errors import FactError
from los.facts import Fact
from los.runtime import Runtime
from los.spec import implements
from los.types import UNKNOWN, new_id
from los.workflow.events import TRID_ELEMENT_EVENT, events_of, record_trid_element

DEFAULT_VERIFICATION = "stated"
WORKFLOW_ACTION_FACTS = frozenset({"action_taken", "action_taken_date"})
APPLICANT_ROLES = {"applicant", "co_applicant", "borrower", "co_borrower"}
PAST_DATES = frozenset({("party", "date_of_birth")})  # (entity, attribute) with a date that is not after today

# (entity, attribute) -> TRID element (Regulation Z 1026.2(a)(3)(ii)). An income figure comes from several attributes.
TRID_SOURCES: dict[tuple[str, str], str] = {
    ("party", "legal_name"): "name",
    ("party", "tax_id"): "ssn",
    ("party", "gross_revenue_prior_fy"): "income",
    ("financial_statement", "income_relied_on"): "income",
    ("income_line", "amount"): "income",
    ("collateral", "address"): "property_address",
    ("valuation", "value"): "estimated_value",
    ("credit_request", "requested_amount"): "loan_amount",
}


def create_row(
    rt: Runtime, entity: str, *, by: str, parents: Mapping[str, str] | None = None, entity_id: str | None = None
) -> str:
    """Insert the key row of an entity and return its ID (a `new_id()` unless `entity_id` is given).

    `parents` maps each parent column of the catalog (for example `application_id`) to a parent row ID.
    """
    if not by:
        raise FactError("Say who made the row (by).")
    try:
        definition = rt.catalog.entity(entity)
    except KeyError:
        raise FactError(f"The entity '{entity}' does not exist.") from None
    given = dict(parents or {})
    missing = [column for column in definition.parents if column not in given]
    extra = [column for column in given if column not in definition.parents]
    if missing or extra:
        raise FactError(f"{entity}: the parent keys are {', '.join(definition.parents) or 'none'}.")
    row_id = entity_id or new_id()
    columns = ["id", *definition.parents, "created_at", "created_by"]
    values = [row_id, *(given[c] for c in definition.parents), rt.clock.now().isoformat(), by]
    marks = ", ".join("?" for _ in columns)
    names = ", ".join(quote_identifier(c) for c in columns)
    try:
        rt.conn.execute(f"INSERT INTO {quote_identifier(entity)} ({names}) VALUES ({marks})", values)
    except Exception as error:  # noqa: BLE001 - a key or foreign-key error becomes a plain FactError
        raise FactError(f"{entity}: cannot make the row: {error}") from None
    return row_id


def application_of(rt: Runtime, entity: str, entity_id: str, *, applicant_only: bool = False) -> list[str]:
    """Return the IDs of the applications that an entity row belongs to, in ID order."""
    found: set[str] = set()
    _walk(rt, entity, entity_id, found, set(), applicant_only)
    return sorted(found)


def _walk(
    rt: Runtime, entity: str, entity_id: str, found: set[str], seen: set[tuple[str, str]], applicant_only: bool
) -> None:
    if (entity, entity_id) in seen:
        return
    seen.add((entity, entity_id))
    if entity == "application":
        found.add(entity_id)
        return
    if entity == "party":
        for row in rt.conn.execute("SELECT id, application_id FROM application_party WHERE party_id = ?", (entity_id,)):
            if applicant_only:
                role = rt.store.get("application_party", row["id"], "role")
                if role is None or role.value not in APPLICANT_ROLES:
                    continue
            found.add(row["application_id"])
        return
    if entity == "collateral":
        for row in rt.conn.execute(
            "SELECT DISTINCT credit_request_id FROM collateral_link WHERE collateral_id = ?", (entity_id,)
        ):
            _walk(rt, "credit_request", row[0], found, seen, applicant_only)
        return
    names = {e.entity for e in rt.catalog.entities()}
    try:
        parents = rt.catalog.entity(entity).parents
    except KeyError:
        raise FactError(f"The entity '{entity}' does not exist.") from None
    for column in parents:
        row = rt.conn.execute(
            f"SELECT {quote_identifier(column)} FROM {quote_identifier(entity)} WHERE id = ?", (entity_id,)
        ).fetchone()
        if row is not None:
            _walk(rt, parent_table(column, names), row[0], found, seen, applicant_only)


@implements("056")
def record_facts(
    rt: Runtime,
    entity: str,
    entity_id: str,
    values: Mapping[str, Any],
    *,
    by: str,
    source: str,
    as_of_date: date | str | None = None,
    verification_status: str = DEFAULT_VERIFICATION,
    supporting_document_id: str | None = None,
    change_reason: str | None = None,
) -> list[Fact]:
    """Store the values in one transaction and return the facts. Nothing is kept when one value is refused.

    A `FactError` names the field (`entity.attribute`) so that a form can show it. When a TRID element is now
    on file, the function records EV-02 for the element (once for each application); the sixth element gives EV-03.
    """
    facts: list[Fact] = []
    if entity == "hvcre_reclassification":
        raise FactError("Use the authorized HVCRE reclassification operation.", spec_ids=("150",))
    if entity == "credit_request" and "primary_purpose_analysis" in values:
        raise FactError("Use the purpose analysis operation to record or confirm the analysis.", spec_ids=("AR-01",))
    if entity == "credit_request" and "hpml_prior_sale_evidence" in values:
        raise FactError("Use the HPML prior sale review operation.", spec_ids=("AR-05",))
    if entity == "credit_request" and {
        "industry_class",
        "commodity_class",
        "business_activity_class",
        "classification_basis",
    }.intersection(values):
        raise FactError("Use the classification operation to record sourced local classifications.", spec_ids=("041",))
    if entity == "application" and not WORKFLOW_ACTION_FACTS.isdisjoint(values):
        raise FactError("Only the application workflow sets the action taken and its date.", spec_ids=("WF-2",))
    with transaction(rt.conn):
        if entity == "credit_request" and "ybs_experience_evidence" in values:
            if len(values) != 1:
                raise FactError("Record one YBS experience evidence act at a time.")
            from los.services.ybs_experience import prepare_experience

            value = prepare_experience(
                rt,
                entity_id,
                values["ybs_experience_evidence"],
                by=by,
                source=source,
                as_of_date=as_of_date,
                verification_status=verification_status,
                document_id=supporting_document_id,
            )
            values = {"ybs_experience_evidence": value}
        if entity == "credit_request" and "ybs_owner_inventory_evidence" in values:
            if len(values) != 1:
                raise FactError("Record one YBS owner inventory act at a time.")
            from los.services.ybs_owners import prepare_inventory

            value = prepare_inventory(
                rt,
                entity_id,
                values["ybs_owner_inventory_evidence"],
                by=by,
                source=source,
                as_of_date=as_of_date,
                verification_status=verification_status,
                document_id=supporting_document_id,
            )
            values = {"ybs_owner_inventory_evidence": value}
        escrow_fields = {"hpml_escrow_exception_assessment", "hpml_escrow_exception_approval"}
        if entity == "credit_request" and escrow_fields.intersection(values):
            if len(values) != 1:
                raise FactError("Record one escrow evidence act at a time.")
            attribute = next(iter(values))
            value = _escrow_evidence(
                rt,
                entity_id,
                attribute,
                values[attribute],
                by=by,
                source=source,
                as_of_date=as_of_date,
                verification_status=verification_status,
                document_id=supporting_document_id,
            )
            values = {attribute: value}
        if (
            entity == "valuation"
            and set(values) - {"relied_on_for_decision", "copies_delivered"}
            and rt.store.get("valuation", entity_id, "completed_at") is not None
        ):
            raise FactError("A completed valuation cannot be changed; use the revision operation.")
        for attribute, value in values.items():
            try:
                fact = rt.store.set(
                    entity,
                    entity_id,
                    attribute,
                    value,
                    source=source,
                    collected_by=by,
                    as_of_date=as_of_date,
                    verification_status=verification_status,
                    supporting_document_id=supporting_document_id,
                    change_reason=change_reason,
                )
            except FactError as error:
                raise FactError(error.message, field=f"{entity}.{attribute}", spec_ids=error.spec_ids) from error
            _check_not_in_future(rt, fact)
            facts.append(fact)
        if entity == "income_line" and {"agricultural", "amount", "ownership_share_pct"}.intersection(values):
            _derive_farm_income(rt, entity_id, by)
        for attribute, value in values.items():
            element = TRID_SOURCES.get((entity, attribute))
            if element is None or (isinstance(value, str) and value == UNKNOWN):
                continue
            for application_id in application_of(rt, entity, entity_id, applicant_only=True):
                _record_element_once(rt, application_id, element, by)
        if entity == "application_party" and values.get("role") in APPLICANT_ROLES:
            _record_known_applicant_elements(rt, entity_id, by)
    return facts


def _check_not_in_future(rt: Runtime, fact: Fact) -> None:
    """Refuse a date of birth after the date of the clock. The transaction of the caller removes the fact."""
    if (fact.entity, fact.attribute) not in PAST_DATES or not isinstance(fact.value, date):
        return
    if fact.value > rt.clock.today():
        field = f"{fact.entity}.{fact.attribute}"
        raise FactError(f"{field}: the date cannot be in the future.", field=field)


@implements("AR-14")
def _derive_farm_income(rt: Runtime, line_id: str, by: str) -> None:
    statement = rt.conn.execute("SELECT financial_statement_id FROM income_line WHERE id = ?", (line_id,)).fetchone()[0]
    total = Decimal(0)
    has_income = False
    for row in rt.conn.execute("SELECT id FROM income_line WHERE financial_statement_id = ?", (statement,)):
        facts = {k: v.value for k, v in rt.store.current("income_line", row[0]).items()}
        if facts.get("agricultural") is False:
            continue
        amount, share = facts.get("amount"), facts.get("ownership_share_pct")
        if facts.get("agricultural") is not True or not isinstance(amount, Decimal) or not isinstance(share, Decimal):
            has_income = False
            break
        total += amount * share
        has_income = True
    if has_income or rt.store.get("financial_statement", statement, "gross_cash_farm_income"):
        rt.store.set(
            "financial_statement",
            statement,
            "gross_cash_farm_income",
            total.quantize(Decimal("0.01")) if has_income else UNKNOWN,
            source="system_derived",
            verification_status="derived",
            collected_by=by,
            change_reason="Income lines changed.",
        )


def _record_known_applicant_elements(rt: Runtime, link_id: str, by: str) -> None:
    """A new applicant link can make facts already on file relevant to this application."""
    link = rt.conn.execute("SELECT application_id, party_id FROM application_party WHERE id = ?", (link_id,)).fetchone()
    rows = rt.conn.execute(
        "SELECT 'party', id FROM party WHERE id = ?"
        " UNION ALL SELECT 'financial_statement', id FROM financial_statement WHERE party_id = ?"
        " UNION ALL SELECT 'income_line', i.id FROM income_line i JOIN financial_statement f"
        " ON f.id = i.financial_statement_id WHERE f.party_id = ?",
        (link["party_id"],) * 3,
    )
    for entity, entity_id in rows:
        for (source_entity, attribute), element in TRID_SOURCES.items():
            if source_entity == entity:
                fact = rt.store.get(entity, entity_id, attribute)
                if fact is not None and fact.value != UNKNOWN:
                    _record_element_once(rt, link["application_id"], element, by)


def _record_element_once(rt: Runtime, application_id: str, element: str, by: str) -> None:
    on_file = {e.payload.get("element") for e in events_of(rt, application_id, TRID_ELEMENT_EVENT)}
    if element not in on_file:
        record_trid_element(rt, application_id, element, by=by)


def fact_history(rt: Runtime, entity: str, entity_id: str, attribute: str) -> list[Fact]:
    """Return all versions of one fact, oldest first, for the screens."""
    return rt.store.history(entity, entity_id, attribute)


def _escrow_instant(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", value
    ):
        raise FactError("Give an actual evidence time with an offset.")
    try:
        offset = re.search(r"([+-])(\d{2}):(\d{2})$", value)
        if offset and (int(offset.group(2)) > 23 or int(offset.group(3)) > 59):
            raise ValueError
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.utcoffset() is None:
            raise ValueError
        return stamp
    except ValueError:
        raise FactError("Give an actual evidence time with an offset.") from None


def _escrow_document(rt, application, document, at):
    """Bind an application-linked document and its current versioned metadata."""
    if not isinstance(document, str) or not document:
        raise FactError("Link a recorded source document.")
    events = [
        e
        for e in events_of(rt, application, "application_document_recorded")
        if e.payload.get("document_id") == document and e.occurred_at <= at and e.recorded_at <= at
    ]
    if len(events) != 1:
        raise FactError("The document must be recorded once on this application before the evidence act.")
    names = ("document_type", "source", "received_or_generated_at", "effective_date", "expires_at", "hash")
    facts = {name: rt.store.get("document", document, name) for name in names}
    if any(
        facts[name] is None
        for name in ("document_type", "source", "received_or_generated_at", "effective_date", "hash")
    ):
        raise FactError("Record the source, received time, effective date and content hash of the document.")
    from los.clock import INSTITUTION_ZONE

    local_day = at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    if any(fact is not None and _escrow_instant(fact.collected_at) > at for fact in facts.values()):
        raise FactError("The document metadata must be recorded before the evidence act.")
    received = facts["received_or_generated_at"].value
    effective = facts["effective_date"].value
    digest = facts["hash"].value
    expiry = facts["expires_at"].value if facts["expires_at"] else None
    if (
        not isinstance(received, datetime)
        or received.utcoffset() is None
        or received > at
        or not isinstance(effective, date)
        or effective > local_day
        or (expiry is not None and (not isinstance(expiry, date) or expiry < local_day))
        or not isinstance(digest, str)
        or not re.fullmatch(r"[0-9a-f]{64}", digest)
        or not isinstance(facts["source"].value, str)
        or not facts["source"].value.strip()
    ):
        raise FactError("The source document date, expiry or hash needs review.")
    return {
        "document_id": document,
        "event_id": events[0].event_id,
        "source_date": effective.isoformat(),
        "source_hash": digest,
        "versions": {name: str(fact.fact_id) if fact else None for name, fact in facts.items()},
    }


def _escrow_policy(rt, event_date, act_date):
    """Select the independent D09 policy at both the act and planned event dates."""
    from los.suite_data import read_los_policy_adoption

    result = []
    snapshot_fields = ("bundle_id", "key", "row_id", "source", "as_of", "start", "end")
    for key, expected in (
        ("lender.d09.default_exemption", "no default claim"),
        ("lender.d09.independent_exception_support", "dated independently reviewed evidence for selected exception"),
        ("lender.d09.qm_separate", "separate QM determination"),
    ):
        for day in (act_date, event_date):
            state = read_los_policy_adoption(rt.conn, key, day, unit="none", selector="event_date", value_type="text")
            if state.status != "active" or state.selected is None or state.selected.value != expected:
                raise FactError("The dated D09 policy is unavailable or requires review.")
            row = state.selected
            if key != "lender.d09.qm_separate":
                # Earlier assessments retain the snapshot of their exemption and independent-review policies.
                result.append({name: getattr(row, name) for name in snapshot_fields})
    return result


def _escrow_evidence(rt, request, attribute, value, *, by, source, as_of_date, verification_status, document_id):
    """Validate an assessment or independent review without deciding legal eligibility."""
    from los.clock import INSTITUTION_ZONE

    assessment_key = "hpml_escrow_exception_assessment"
    approval_key = "hpml_escrow_exception_approval"
    if not isinstance(value, dict) or source != "document" or verification_status != "stated":
        raise FactError("Use a documented, stated escrow evidence act.")
    if attribute == assessment_key:
        keys = {
            "application_id",
            "request_id",
            "selected_exception",
            "event_date",
            "document_id",
            "source_date",
            "source_vintage",
            "observed_at",
            "reason",
        }
    elif attribute == approval_key:
        keys = {
            "application_id",
            "request_id",
            "selected_exception",
            "assessment_fact_id",
            "document_id",
            "reviewed_at",
            "reason",
        }
    else:
        raise FactError("Unknown escrow evidence act.")
    if set(value) != keys or value.get("request_id") != request or value.get("selected_exception") != "small_creditor":
        raise FactError("Select the exact request and supported exception evidence.")
    application = rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
    user = rt.conn.execute("SELECT roles FROM app_user WHERE user_id=?", (by,)).fetchone()
    if not application or value.get("application_id") != application["application_id"] or not user:
        raise FactError("Select the exact application, request and staff user.")
    roles = json.loads(user["roles"])
    allowed = {"underwriter", "compliance"} if attribute == assessment_key else {"compliance"}
    if not allowed.intersection(roles):
        raise FactError("The user is not authorized for this evidence act.")
    if not isinstance(value.get("reason"), str) or not value["reason"].strip():
        raise FactError("Give a reason for the evidence act.")
    if document_id != value.get("document_id"):
        raise FactError("The supporting document must match the evidence act.")
    when = _escrow_instant(value["observed_at" if attribute == assessment_key else "reviewed_at"])
    now = rt.clock.now()
    day = when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    supplied_day = as_of_date.isoformat() if isinstance(as_of_date, date) else as_of_date
    if when > now or supplied_day != day.isoformat():
        raise FactError("The actual evidence time and as-of date must agree and cannot be future.")
    doc = _escrow_document(rt, application["application_id"], document_id, when)
    closing = rt.store.get("credit_request", request, "expected_closing_date")
    if closing is None or not isinstance(closing.value, date):
        raise FactError("Record the planned consummation date for this request.")
    if _escrow_instant(closing.collected_at) > when:
        raise FactError("The planned date must be recorded before the evidence act.")
    if closing.value < day:
        raise FactError("The evidence must precede the planned consummation date.")
    policy = _escrow_policy(rt, closing.value, day)
    common = {
        "attested_by": by,
        "as_of_date": day.isoformat(),
        "document_versions": doc,
        "planned_event_fact_id": str(closing.fact_id),
        "policy_rows": policy,
        "evidence_status": "attested_only",
    }
    if attribute == assessment_key:
        if (
            value["event_date"] != closing.value.isoformat()
            or value["source_date"] != doc["source_date"]
            or type(value["source_vintage"]) is not int
            or value["source_vintage"] != date.fromisoformat(doc["source_date"]).year
        ):
            raise FactError("The planned event, source date or vintage does not match its recorded evidence.")
    else:
        prior = rt.store.get("credit_request", request, assessment_key)
        if not prior or type(value["assessment_fact_id"]) is not int or value["assessment_fact_id"] != prior.fact_id:
            raise FactError("Review the exact current assessment version.")
        if prior.collected_by == by or prior.value.get("attested_by") == by:
            raise FactError("The reviewer must differ from the assessment author.")
        if document_id == prior.supporting_document_id:
            raise FactError("Use an independent review document.")
        if when <= _escrow_instant(prior.collected_at):
            raise FactError("The review must occur after the assessment was recorded.")
        original = prior.value
        prior_doc = _escrow_document(rt, application["application_id"], prior.supporting_document_id, when)
        if (
            original.get("document_versions") != prior_doc
            or original.get("planned_event_fact_id") != str(closing.fact_id)
            or original.get("policy_rows") != _escrow_policy(rt, closing.value, date.fromisoformat(prior.as_of_date))
        ):
            raise FactError("The assessment source, policy or planned event has changed.")
        common["assessment_author"] = prior.collected_by
        common["reviewer_role"] = "compliance"
    stored = {**value, **common}
    old = rt.store.get("credit_request", request, attribute)
    if old and old.value == stored:
        if (
            old.collected_by != by
            or old.source != source
            or old.supporting_document_id != document_id
            or old.as_of_date != day.isoformat()
            or old.verification_status != verification_status
        ):
            raise FactError("An exact replay cannot change the original evidence metadata.")
    elif old and attribute == approval_key and old.value.get("assessment_fact_id") == value["assessment_fact_id"]:
        raise FactError("This assessment already has a review; retain its original evidence.")
    return stored
