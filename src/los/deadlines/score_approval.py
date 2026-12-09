"""Prove that an approval was communicated to one consumer for one request."""

from __future__ import annotations

from datetime import datetime

from los.rules.ar18_risk_based_pricing import BORROWER_ROLES
from los.runtime import Runtime
from los.workflow.events import Event, events_of


def _order(event: Event) -> tuple[datetime, int]:
    return event.occurred_at, event.event_id


def _single_consumer(rt: Runtime, application_id: str, request_id: str, party_id: str, at: datetime) -> bool:
    requests = rt.conn.execute(
        "SELECT id, created_at FROM credit_request WHERE application_id = ?", (application_id,)
    ).fetchall()
    if len(requests) != 1 or requests[0]["id"] != request_id:
        return False
    links = rt.conn.execute(
        "SELECT ap.id, ap.party_id, ap.created_at, p.created_at AS party_created_at FROM application_party ap"
        " JOIN party p ON p.id = ap.party_id WHERE ap.application_id = ?",
        (application_id,),
    ).fetchall()
    try:
        if datetime.fromisoformat(requests[0]["created_at"]) > at:
            return False
        if any(datetime.fromisoformat(link[key]) > at for link in links for key in ("created_at", "party_created_at")):
            return False
    except (TypeError, ValueError):
        return False
    consumers = set()
    for link in links:
        role = rt.store.get("application_party", link["id"], "role")
        if role is None or role.value == "Unknown":
            return False
        if datetime.fromisoformat(role.collected_at) > at:
            return False
        if role.value in BORROWER_ROLES:
            kind = rt.store.get("party", link["party_id"], "party_kind")
            if kind is None or kind.value == "Unknown":
                return False
            if datetime.fromisoformat(kind.collected_at) > at:
                return False
            if kind.value == "individual":
                consumers.add(link["party_id"])
    return consumers == {party_id}


def _sent_to(rt: Runtime, application_id: str, party_id: str, event: Event) -> bool:
    payload = event.payload
    ids = payload.get("communication_ids")
    if payload.get("notice_id") != "N-01" or not isinstance(ids, list) or not ids:
        return False
    if not all(isinstance(item, str) and item for item in ids) or len(ids) != len(set(ids)):
        return False
    try:
        sent = datetime.fromisoformat(payload["sent_at"])
    except (KeyError, TypeError, ValueError):
        return False
    if sent.tzinfo is None or sent != event.occurred_at:
        return False
    found_recipient = False
    for item in ids:
        row = rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (item,)).fetchone()
        if row is None:
            return False
        try:
            row_time = datetime.fromisoformat(row["sent_at"])
        except (TypeError, ValueError):
            return False
        if row["application_id"] != application_id or row["template_id"] != "N-01" or row_time != sent:
            return False
        if row["recipient_party_id"] == party_id:
            found_recipient = True
    return found_recipient


def _names_request(event: Event, request_id: str) -> bool:
    ids = event.payload.get("approved_request_ids")
    return isinstance(ids, list) and request_id in ids


def _scope_consistent(event: Event, request_id: str) -> bool:
    return all(event.payload.get(key) in (None, request_id) for key in ("credit_request_id", "request_id")) and (
        "approved_request_ids" not in event.payload or _names_request(event, request_id)
    )


def approval_communicated(
    rt: Runtime,
    application_id: str,
    request_id: str,
    party_id: str,
    as_of: datetime,
    *,
    before_event_id: int | None = None,
) -> bool:
    """Prove the communication by the boundary; ambiguous historic evidence remains open."""
    from los.deadlines.ended_duties import lifecycle
    from los.deadlines.score_closure import denial_includes

    epoch = next(
        (
            reversal
            for reversal, denial in reversed(lifecycle(rt, application_id).reversals)
            if reversal.occurred_at <= as_of
            and (before_event_id is None or reversal.event_id < before_event_id)
            and denial_includes(rt, application_id, denial, request_id)
        ),
        None,
    )
    events = [
        event
        for event in events_of(rt, application_id)
        if event.occurred_at < as_of
        or (event.occurred_at == as_of and (before_event_id is None or event.event_id < before_event_id))
    ]
    if epoch is not None:
        events = [event for event in events if _order(event) > _order(epoch)]
    for send in events:
        if send.event_type != "EV-11" or send.payload.get("received_at"):
            continue
        action = send.payload.get("decision")
        if action not in {"approve", "approve_reduced", "counteroffer"}:
            continue
        decision_id = send.payload.get("decision_id")
        if "communication_ids" not in send.payload:
            if (
                action in {"approve", "approve_reduced"}
                and not send.payload.get("recipient_party_id")
                and _scope_consistent(send, request_id)
                and _single_consumer(rt, application_id, request_id, party_id, send.occurred_at)
            ):
                return True
            continue
        if not decision_id or not _sent_to(rt, application_id, party_id, send):
            continue
        if action in {"approve", "approve_reduced"}:
            for decision in events:
                if (
                    decision.event_type == "EV-10"
                    and decision.payload.get("decision_id") == decision_id
                    and decision.payload.get("decision") == action
                    and _order(decision) < _order(send)
                    and _scope_consistent(send, request_id)
                    and _scope_consistent(decision, request_id)
                    and (
                        _names_request(decision, request_id)
                        or (
                            "approved_request_ids" not in decision.payload
                            and _single_consumer(rt, application_id, request_id, party_id, decision.occurred_at)
                        )
                    )
                ):
                    return True
        if action in {"counteroffer", "approve_reduced"}:
            if not any(
                decision.event_type == "EV-10"
                and decision.payload.get("decision_id") == decision_id
                and decision.payload.get("decision") in {"counteroffer", "approve_reduced"}
                and _order(decision) < _order(send)
                for decision in events
            ):
                continue
            for accepted in events:
                if (
                    accepted.event_type == "counteroffer_accepted"
                    and accepted.payload.get("decision_id") == decision_id
                    and _order(send) < _order(accepted)
                    and _names_request(accepted, request_id)
                ):
                    return True
    return False
