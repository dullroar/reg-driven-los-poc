"""Per-consumer evidence for the risk-based pricing notice routes.

Evidence is an immutable staff attestation scoped to a request and consumer. It is
not delivery evidence. A later event replaces the earlier attestation for that pair.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from los.errors import FactError
from los.rules.determinations import effective_outcome
from los.runtime import Runtime
from los.workflow.events import events_of, record_event, register_event_type

EVENT = "score_notice_basis_recorded"
register_event_type(EVENT, "Staff recorded the basis of a consumer score notice")


@dataclass(frozen=True)
class Basis:
    route: str
    report_id: str | None = None
    score_id: str | None = None
    provider: str | None = None
    evidence_event_id: int | None = None
    evidence: dict[str, Any] | None = None
    reason: str = ""


def _fact(rt: Runtime, entity: str, entity_id: str, name: str) -> Any:
    value = rt.store.get(entity, entity_id, name)
    return value.value if value else None


def _belongs(rt: Runtime, application_id: str, request_id: str, party_id: str) -> bool:
    request = rt.conn.execute(
        "SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request_id, application_id)
    ).fetchone()
    links = rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id = ? AND party_id = ?", (application_id, party_id)
    ).fetchall()
    return bool(
        request
        and _fact(rt, "party", party_id, "party_kind") == "individual"
        and any(
            _fact(rt, "application_party", row["id"], "role")
            in {"applicant", "co_applicant", "borrower", "co_borrower"}
            for row in links
        )
    )


def _report(rt: Runtime, party_id: str, report_id: str | None, score_id: str | None) -> bool:
    if (
        not report_id
        or not rt.conn.execute(
            "SELECT 1 FROM credit_report WHERE id = ? AND party_id = ?", (report_id, party_id)
        ).fetchone()
    ):
        return False
    return not score_id or bool(
        rt.conn.execute(
            "SELECT 1 FROM credit_score WHERE id = ? AND credit_report_id = ?", (score_id, report_id)
        ).fetchone()
    )


def _grant(rt: Runtime, application_id: str, request_id: str) -> bool:
    decisions = events_of(rt, application_id, "EV-10")
    if not decisions:
        return False
    event = max(decisions, key=lambda item: item.event_id)
    decision_id = event.payload.get("decision_id")
    decision = _fact(rt, "credit_decision", decision_id, "decision") if decision_id else None
    approved = event.payload.get("approved_request_ids")
    return decision in ("approve", "approve_reduced") and isinstance(approved, list) and request_id in approved


def _other_score_on_file(rt: Runtime, party_id: str, agency: str, requested_at: datetime) -> bool:
    """Conservatively flag another agency's score after this request.

    Reports are party-scoped, so the store cannot prove that a later report was
    obtained for a different credit request. An unknown agency also needs review.
    """
    rows = rt.conn.execute(
        "SELECT s.created_at, r.id AS report_id FROM credit_score s "
        "JOIN credit_report r ON r.id = s.credit_report_id WHERE r.party_id = ?",
        (party_id,),
    ).fetchall()
    for row in rows:
        pulled = _fact(rt, "credit_report", row["report_id"], "pulled_at")
        try:
            recorded = datetime.fromisoformat(row["created_at"])
            obtained = (
                pulled if isinstance(pulled, datetime) else datetime.fromisoformat(str(pulled)) if pulled else recorded
            )
            if any(value.tzinfo is None or value.utcoffset() is None for value in (recorded, obtained)):
                return True
            if max(obtained, recorded) < requested_at:
                continue
        except (TypeError, ValueError):
            return True
        found_agency = _fact(rt, "credit_report", row["report_id"], "cra_name")
        if not isinstance(found_agency, str) or found_agency.strip().casefold() != agency.strip().casefold():
            return True
    return False


def _time(value: Any) -> bool:
    try:
        parsed = datetime.fromisoformat(value)
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except (TypeError, ValueError):
        return False


def record_basis(
    rt: Runtime, application_id: str, request_id: str, party_id: str, evidence: dict[str, Any], *, by: str
) -> int:
    """Record explicit evidence; absence and negative answers remain distinct."""
    if not _belongs(rt, application_id, request_id, party_id):
        raise FactError("The request and individual borrower must belong to the application.")
    allowed = {
        "route",
        "report_id",
        "score_id",
        "provider",
        "score_used",
        "regular_scores",
        "regular_disclosures",
        "regular_agency",
        "regular_agency_no_score",
        "other_agency_score_obtained",
        "score_requested_at",
        "agency_responded_at",
        "promptness_reviewed",
        "promptness_reviewed_for",
    }
    if not isinstance(evidence, dict) or set(evidence) - allowed or evidence.get("route") not in {"n12", "d", "f"}:
        raise FactError("Give a valid score notice basis and known evidence fields.")
    for key in (
        "score_used",
        "regular_scores",
        "regular_disclosures",
        "regular_agency_no_score",
        "other_agency_score_obtained",
        "promptness_reviewed",
    ):
        if key in evidence and type(evidence[key]) is not bool:
            raise FactError(f"{key} must be true or false.")
    for key in ("report_id", "score_id", "provider", "regular_agency"):
        if key in evidence and (not isinstance(evidence[key], str) or not evidence[key].strip()):
            raise FactError(f"{key} must be nonempty text.")
    for key in ("score_requested_at", "agency_responded_at", "promptness_reviewed_for"):
        if key in evidence and not _time(evidence[key]):
            raise FactError(f"{key} must have a UTC offset.")
    if evidence.get("report_id") and not _report(rt, party_id, evidence["report_id"], evidence.get("score_id")):
        raise FactError("The report and score must belong to this consumer.")
    if evidence.get("score_id") and not evidence.get("report_id"):
        raise FactError("A score needs its report.")
    prior = [
        event
        for event in events_of(rt, application_id, EVENT)
        if event.payload.get("request_id") == request_id and event.payload.get("party_id") == party_id
    ]
    if prior:
        latest = max(prior, key=lambda event: event.event_id)
        if latest.payload.get("evidence") == evidence:
            return latest.event_id
    event = record_event(
        rt, application_id, EVENT, by=by, payload={"request_id": request_id, "party_id": party_id, "evidence": evidence}
    )
    return event.event_id


def resolve(rt: Runtime, application_id: str, request_id: str, party_id: str) -> Basis:
    """Resolve one consumer's basis without writing events or treating a flag as score use."""
    if not _belongs(rt, application_id, request_id, party_id):
        return Basis("review", reason="The request or consumer is not in scope.")
    outcome = effective_outcome(rt.conn, "AR-18", request_id)
    events = [
        e
        for e in events_of(rt, application_id, EVENT)
        if e.payload.get("request_id") == request_id and e.payload.get("party_id") == party_id
    ]
    event = max(events, key=lambda item: item.event_id) if events else None
    data = event.payload.get("evidence", {}) if event else {}
    route = data.get("route")
    report, score, provider = data.get("report_id"), data.get("score_id"), data.get("provider")
    if not event:
        # Existing pricing facts do not say whether the score was supplied or
        # selected automatically. They cannot establish an explicit use.
        return Basis("review", reason="No explicit consumer score basis is on file.")
    result = dict(report_id=report, score_id=score, provider=provider, evidence_event_id=event.event_id, evidence=data)
    if route == "n12" and outcome == "notice_required" and _report(rt, party_id, report, score):
        if data.get("score_used") is False and not score:
            return Basis("n12_no_score", **result)
        if data.get("score_used") is True and score and provider:
            return Basis("n12_score", **result)
    if (
        route == "d"
        and outcome == "score_disclosure_exception"
        and report
        and score
        and provider
        and _report(rt, party_id, report, score)
    ):
        return Basis("n13_d", **result)
    if route == "f" and outcome in ("notice_required", "score_disclosure_exception"):
        requested, responded = data.get("score_requested_at"), data.get("agency_responded_at")
        if (
            data.get("regular_scores") is True
            and data.get("regular_disclosures") is True
            and data.get("regular_agency_no_score") is True
            and data.get("other_agency_score_obtained") is False
            and data.get("regular_agency")
            and _time(requested)
            and _time(responded)
            and datetime.fromisoformat(requested) <= datetime.fromisoformat(responded)
            and not _other_score_on_file(rt, party_id, data["regular_agency"], datetime.fromisoformat(requested))
            and _grant(rt, application_id, request_id)
        ):
            return Basis("n13_f", **result)
    return Basis("review", **result, reason="The route or its evidence is incomplete or inconsistent.")
