"""Match DL-30 delivery evidence to a single persistent duty occurrence."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime

from los.deadlines.score_approval import approval_communicated
from los.deadlines.score_duties import ScoreDuty
from los.runtime import Runtime
from los.workflow.events import Event, events_of


def _order(event: Event) -> tuple[datetime, int]:
    return event.occurred_at, event.event_id


def first_transaction_events(rt: Runtime, application_id: str, request_id: str) -> list[Event]:
    """Find modeled first draws for this request without using another loan's draw."""
    if (fact := rt.store.get("credit_request", request_id, "credit_form")) is not None and fact.value == "closed_end":
        return []
    result = []
    for event in events_of(rt, application_id, "EV-17"):
        if event.event_type != "EV-17":
            continue
        loan = event.payload.get("loan_id")
        row = rt.conn.execute("SELECT credit_request_id FROM loan WHERE id = ?", (loan,)).fetchone() if loan else None
        if row is None or row["credit_request_id"] == request_id:
            result.append(event)  # An unscoped draw is uncertain, not proof of safety.
    return result


def consummation_events(rt: Runtime, application_id: str, request_id: str) -> list[Event]:
    """Use request-scoped consummation; keep an ambiguous legacy event conservative."""
    result = []
    requests = {
        row["id"]
        for row in rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,))
    }
    for event in events_of(rt, application_id, "EV-16"):
        if event.event_type != "EV-16":
            continue
        amounts = event.payload.get("tolerance_results")
        if isinstance(amounts, dict):
            if not amounts or request_id in amounts:
                result.append(event)
            continue
        scope = event.payload.get("credit_request_id") or event.payload.get("subject_id")
        if scope == request_id or scope not in requests:
            result.append(event)
    return result


def unavailable_score_timing(evidence: dict, sent_at: datetime) -> bool:
    """Prove the (f) timing by prompt delivery or a review tied to this particular send time."""
    try:
        requested = datetime.fromisoformat(evidence["score_requested_at"])
        responded = datetime.fromisoformat(evidence["agency_responded_at"])
        reviewed_at = evidence.get("promptness_reviewed_for")
        reviewed = datetime.fromisoformat(reviewed_at) if reviewed_at else None
        return requested <= responded <= sent_at and (
            sent_at == responded or (evidence.get("promptness_reviewed") is True and reviewed == sent_at)
        )
    except (KeyError, TypeError, ValueError):
        return False


def _communication(rt: Runtime, application_id: str, duty: ScoreDuty, event: Event) -> str | None:
    payload = event.payload
    ids = payload.get("communication_ids")
    method = payload.get("method")
    if payload.get("notice_id") != duty.notice_id or not isinstance(ids, list) or len(ids) != 1:
        return None
    if not isinstance(ids[0], str) or not ids[0] or not isinstance(method, str):
        return None
    try:
        sent_at = datetime.fromisoformat(payload["sent_at"])
    except (KeyError, TypeError, ValueError):
        return None
    if sent_at.tzinfo is None or sent_at != event.occurred_at:
        return None
    row = rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (ids[0],)).fetchone()
    if row is None:
        return None
    try:
        communication_time = datetime.fromisoformat(row["sent_at"])
    except (TypeError, ValueError):
        return None
    if (row["application_id"], row["template_id"], row["recipient_party_id"], row["method"], row["is_copy"]) != (
        application_id,
        duty.notice_id,
        duty.party_id,
        method,
        0,
    ) or communication_time != sent_at:
        return None
    if duty.notice_id == "N-13" and method == "oral":
        return None
    try:
        snapshot = json.loads(row["data_snapshot"])
    except (TypeError, ValueError):
        return None
    if not isinstance(snapshot, dict):
        return None
    if (snapshot.get("score_notice_route"), snapshot.get("score_notice_basis_id")) != (duty.route, duty.basis_id):
        return None
    if duty.route == "n13_d" and snapshot.get("section_609g_combined") is not True:
        return None
    return ids[0]


def _joint_communication(
    rt: Runtime, application_id: str, duty: ScoreDuty, event: Event, registered: list[ScoreDuty]
) -> bool:
    """Prove a joint score-free send for exactly two recipient duties."""
    payload = event.payload
    ids = payload.get("communication_ids")
    duty_ids = payload.get("score_duty_ids")
    basis_ids = payload.get("score_notice_basis_ids")
    if (
        duty.route != "n12_no_score"
        or payload.get("notice_id") != "N-12"
        or payload.get("score_notice_route") != duty.route
        or payload.get("credit_request_id") != duty.request_id
        or not isinstance(ids, list)
        or len(ids) != 2
        or not all(isinstance(item, str) and item for item in ids)
        or len(set(ids)) != 2
        or not isinstance(duty_ids, dict)
        or not isinstance(basis_ids, dict)
        or len(duty_ids) != 2
        or set(duty_ids) != set(basis_ids)
        or duty.party_id not in duty_ids
    ):
        return False
    if duty_ids[duty.party_id] != duty.trigger.event_id or basis_ids[duty.party_id] != duty.basis_id:
        return False
    assessments = [
        item for item in events_of(rt, application_id, "score_duties_assessed") if item.event_id < event.event_id
    ]
    if not assessments:
        return False
    assessment = max(assessments, key=lambda item: item.event_id)
    retained = assessment.payload.get("retained", [])
    if not isinstance(retained, list):
        return False
    matches = {item.trigger.event_id: item for item in registered}
    if any(type(value) is not int for value in duty_ids.values()) or len(set(duty_ids.values())) != 2:
        return False
    for party, trigger_id in duty_ids.items():
        if type(trigger_id) is not int or type(basis_ids[party]) is not int:
            return False
        found = matches.get(trigger_id)
        if (
            found is None
            or found.party_id != party
            or found.request_id != duty.request_id
            or found.notice_id != "N-12"
            or found.route != "n12_no_score"
            or found.basis_id != basis_ids[party]
            or (
                found.trigger.event_id not in retained
                and found.trigger.payload.get("assessment_id") != assessment.event_id
            )
            or event.event_id <= found.trigger.event_id
            or _order(event) < _order(found.trigger)
        ):
            return False
    try:
        sent_at = datetime.fromisoformat(payload["sent_at"])
    except (KeyError, TypeError, ValueError):
        return False
    if sent_at.tzinfo is None or sent_at != event.occurred_at or payload.get("method") == "oral":
        return False
    rows = [
        rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (item,)).fetchone() for item in ids
    ]
    if any(row is None for row in rows):
        return False
    if {row["recipient_party_id"] for row in rows} != set(duty_ids) or [row["is_copy"] for row in rows] != [0, 1]:
        return False
    snapshots = []
    for row in rows:
        try:
            actual_time = datetime.fromisoformat(row["sent_at"])
            snapshot = json.loads(row["data_snapshot"])
        except (TypeError, ValueError):
            return False
        if (
            row["application_id"] != application_id
            or row["template_id"] != "N-12"
            or row["method"] != payload.get("method")
            or actual_time != sent_at
            or not isinstance(snapshot, dict)
        ):
            return False
        snapshots.append(snapshot)
    if (
        rows[0]["content_sha256"] != rows[1]["content_sha256"]
        or rows[0]["content"] != rows[1]["content"]
        or hashlib.sha256(rows[0]["content"].encode("utf-8")).hexdigest() != rows[0]["content_sha256"]
        or snapshots[0] != snapshots[1]
    ):
        return False
    snapshot = snapshots[0]
    address = snapshot.get("shared_address")
    names = snapshot.get("addressees")
    if (
        snapshot.get("score_notice_route") != "n12_no_score"
        or snapshot.get("score_notice_basis_ids") != basis_ids
        or snapshot.get("scores") != []
        or not isinstance(names, list)
        or len(names) != 2
        or not all(isinstance(name, str) and name.strip() for name in names)
        or not isinstance(address, dict)
        or not all(
            isinstance(address.get(key), str) and address[key].strip()
            for key in ("line1", "city", "state", "postal_code")
        )
    ):
        return False
    for row, name in zip(rows, names, strict=True):
        facts = rt.conn.execute(
            "SELECT value, collected_at FROM fact WHERE entity = 'party' AND entity_id = ?"
            " AND attribute = 'legal_name'",
            (row["recipient_party_id"],),
        ).fetchall()
        if not any(fact["value"] == name and datetime.fromisoformat(fact["collected_at"]) <= sent_at for fact in facts):
            return False
    return True


def matching_stop(rt: Runtime, application_id: str, duty: ScoreDuty, registered: list[ScoreDuty]) -> Event | None:
    """Return the first valid delivery for this occurrence, leaving ambiguous evidence unmatched."""
    events = events_of(rt, application_id)
    closing = consummation_events(rt, application_id, duty.request_id)
    first_transactions = first_transaction_events(rt, application_id, duty.request_id)
    for event in events:
        if event.event_type != "risk_based_pricing_notice_sent":
            continue
        payload = event.payload
        joint = "score_duty_ids" in payload
        if joint:
            if not _joint_communication(rt, application_id, duty, event, registered):
                continue
        else:
            communication_id = _communication(rt, application_id, duty, event)
            if communication_id is None or duty.route == "review" or type(duty.basis_id) is not int:
                continue
            if (payload.get("score_notice_route"), payload.get("score_notice_basis_id")) != (duty.route, duty.basis_id):
                continue
            if (
                payload.get("credit_request_id") != duty.request_id
                or payload.get("score_duty_id") != duty.trigger.event_id
            ):
                continue
        if event.event_id <= duty.trigger.event_id or _order(event) < _order(duty.trigger):
            continue
        if any(_order(event) >= _order(first) for first in first_transactions):
            continue
        linked = set(payload["communication_ids"])
        claim = (payload.get("score_duty_id"), payload.get("score_duty_ids"))
        if any(
            earlier.event_id < event.event_id
            and earlier.event_type == event.event_type
            and isinstance(earlier.payload.get("communication_ids"), list)
            and any(isinstance(item, str) and item in linked for item in earlier.payload["communication_ids"])
            and (earlier.payload.get("score_duty_id"), earlier.payload.get("score_duty_ids")) != claim
            for earlier in events
        ):
            continue
        if duty.route in {"n12_score", "n12_no_score"}:
            recipients = payload["score_duty_ids"] if joint else (duty.party_id,)
            if not all(
                approval_communicated(
                    rt, application_id, duty.request_id, party, event.occurred_at, before_event_id=event.event_id
                )
                for party in recipients
            ):
                continue
            if any(_order(event) >= _order(close) for close in closing):
                continue
        elif duty.route in {"n13_d", "n13_f"}:
            if any(event.occurred_at > close.occurred_at for close in closing):
                continue
            if duty.route == "n13_f":
                basis_events = [item for item in events if item.event_id == duty.basis_id]
                if len(basis_events) != 1:
                    continue
                evidence = basis_events[0].payload.get("evidence", {})
                if not unavailable_score_timing(evidence, event.occurred_at):
                    continue
        else:
            continue
        return event
    return None
