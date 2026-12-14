"""Validate a documented YBS experience observation, without classifying a borrower."""

import json
from datetime import date
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.errors import FactError
from los.suite_data import read_los_policy_adoption

ATTRIBUTE = "ybs_experience_evidence"
KEYS = {
    "application_id",
    "request_id",
    "application_party_id",
    "subject_id",
    "earliest_start",
    "latest_start",
    "planned_origination_date",
    "observed_at",
    "document_id",
    "role_fact_id",
    "liability_fact_id",
    "signs_note_fact_id",
    "party_kind_fact_id",
    "planned_date_fact_id",
    "previous_fact_id",
}


def _day(value):
    try:
        if not isinstance(value, str):
            raise ValueError
        result = date.fromisoformat(value)
        if result.isoformat() != value:
            raise ValueError
        return result
    except ValueError:
        raise FactError("Give an exact calendar date for the experience evidence.") from None


def prepare_experience(rt, request, value, *, by, source, as_of_date, verification_status, document_id):
    """Capture current scoped source versions for one staff-observed range."""
    from los.services.facts import _escrow_document, _escrow_instant

    if not isinstance(value, dict) or set(value) != KEYS or value.get("request_id") != request:
        raise FactError("Give the complete request-scoped experience evidence.")
    if any(
        not isinstance(value[key], str) or not value[key].strip()
        for key in ("application_id", "request_id", "application_party_id", "subject_id", "document_id")
    ):
        raise FactError("Give the exact application, request, subject and document identifiers.")
    if source != "document" or verification_status != "stated" or document_id != value["document_id"]:
        raise FactError("Use a stated observation with the matching source document.")
    user = rt.conn.execute("SELECT roles FROM app_user WHERE user_id=?", (by,)).fetchone()
    if not user or not {"loan_officer", "customer_service_rep", "underwriter", "compliance"}.intersection(
        json.loads(user["roles"])
    ):
        raise FactError("The user is not authorized for this evidence act.")
    app = rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request,)).fetchone()
    link = rt.conn.execute(
        "SELECT application_id, party_id FROM application_party WHERE id=?", (value["application_party_id"],)
    ).fetchone()
    if (
        not app
        or not link
        or app["application_id"] != value["application_id"]
        or link["application_id"] != app["application_id"]
        or link["party_id"] != value["subject_id"]
    ):
        raise FactError("Select the same application, request and primary obligor.")
    when = _escrow_instant(value["observed_at"])
    day = when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    supplied = as_of_date.isoformat() if isinstance(as_of_date, date) else as_of_date
    if when > rt.clock.now() or supplied != day.isoformat():
        raise FactError("The observation time and as-of date must agree and cannot be future.")
    early, late, planned = (_day(value[key]) for key in ("earliest_start", "latest_start", "planned_origination_date"))
    if early > late or late > day or planned < day:
        raise FactError("The range and planned date must follow the observation chronology.")
    checks = (
        ("application_party", value["application_party_id"], "role", "role_fact_id"),
        ("application_party", value["application_party_id"], "liability", "liability_fact_id"),
        ("application_party", value["application_party_id"], "signs_note", "signs_note_fact_id"),
        ("party", value["subject_id"], "party_kind", "party_kind_fact_id"),
        ("credit_request", request, "expected_closing_date", "planned_date_fact_id"),
    )
    captured = {}
    for entity, identity, attribute, version_key in checks:
        fact = rt.store.get(entity, identity, attribute)
        if (
            not fact
            or type(value[version_key]) is not int
            or value[version_key] != fact.fact_id
            or _escrow_instant(fact.collected_at) > when
            or (fact.as_of_date is not None and _day(fact.as_of_date) > day)
        ):
            raise FactError("The selected obligor or planned date evidence is stale or unavailable.")
        captured[attribute] = fact
    if (
        captured["role"].value not in {"applicant", "co_applicant", "borrower", "co_borrower"}
        or captured["liability"].value != "primary"
        or captured["signs_note"].value is not True
        or captured["party_kind"].value != "individual"
        or captured["expected_closing_date"].value != planned
    ):
        raise FactError("The subject must be a primary natural-person obligor on the planned request.")
    doc = _escrow_document(rt, app["application_id"], document_id, when)
    adoption = read_los_policy_adoption(
        rt.conn,
        "lender.d06.experience_range_review",
        planned,
        unit="none",
        selector="origination_date",
        value_type="text",
    )
    policy = adoption.selected
    if (
        adoption.status != "active"
        or policy is None
        or policy.value != "Review an experience date range that crosses the eligibility boundary."
    ):
        raise FactError("The planned-date D06 experience policy needs review.")
    old = rt.store.get("credit_request", request, ATTRIBUTE)
    previous = value["previous_fact_id"]
    if previous is not None and type(previous) is not int:
        raise FactError("Give the exact prior experience fact version.")
    policy_fields = ("bundle_id", "key", "row_id", "source", "as_of", "start", "end")
    policy_snapshot = {name: getattr(policy, name) for name in policy_fields}
    if old and all(old.value.get(k) == value[k] for k in KEYS):
        if (
            old.collected_by != by
            or old.source != source
            or old.supporting_document_id != document_id
            or old.as_of_date != day.isoformat()
            or old.verification_status != verification_status
            or old.value.get("document_versions") != doc
            or old.value.get("policy_selection") != policy_snapshot
        ):
            raise FactError("An exact replay cannot change the original metadata.")
        return old.value
    if previous != (old.fact_id if old else None):
        raise FactError("The prior experience fact version is stale.")
    return {
        **value,
        "attested_by": by,
        "evidence_status": "attested_only",
        "document_versions": doc,
        "policy_selection": policy_snapshot,
        "policy_date_status": "planned_only",
    }
