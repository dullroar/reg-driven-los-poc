"""Decision-scoped evidence of written FCA notice and actual receipt."""

from __future__ import annotations

import hashlib
from datetime import datetime

from los.errors import FactError
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import Event, events_of

WRITTEN = {"in_person", "us_mail", "courier", "electronic"}
ADVERSE = {"deny", "approve_reduced", "counteroffer"}


def required_notice_recipients(rt: Runtime, application_id: str) -> list[str]:
    """Return each primary applicant; use the designated recipient if none is marked primary."""
    rows = rt.conn.execute(
        "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
    ).fetchall()
    recipients = []
    for row in rows:
        role = rt.store.get("application_party", row["id"], "role")
        liability = rt.store.get("application_party", row["id"], "liability")
        if role and role.value not in {"applicant", "co_applicant", "borrower", "co_borrower"}:
            continue
        if liability and liability.value == "primary" and row["party_id"] not in recipients:
            recipients.append(row["party_id"])
    if not recipients:
        from los.notices.send import recipients_of

        try:
            return recipients_of(rt, application_id)[:1]
        except FactError:
            return []
    return recipients


def decision_notice_recipients(rt: Runtime, application_id: str, decision: Event) -> list[str]:
    """Return the decision's recorded applicants, or a conservative legacy fallback."""
    if decision.application_id != application_id or decision.event_type != "EV-10":
        return []
    if "primary_applicant_ids" not in decision.payload:
        return required_notice_recipients(rt, application_id)
    recipients = decision.payload["primary_applicant_ids"]
    if not isinstance(recipients, list) or not all(isinstance(item, str) and item for item in recipients):
        return []
    if len(recipients) != len(set(recipients)):
        return []
    for party in recipients:
        if not rt.conn.execute(
            "SELECT 1 FROM application_party WHERE application_id = ? AND party_id = ?", (application_id, party)
        ).fetchone():
            return []
    return recipients


def _decision(rt: Runtime, application_id: str, decision_id: str) -> Event | None:
    row = rt.conn.execute("SELECT application_id FROM credit_decision WHERE id = ?", (decision_id,)).fetchone()
    fact = rt.store.get("credit_decision", decision_id, "decision")
    if row is None or row["application_id"] != application_id or fact is None:
        return None
    return next(
        (
            event
            for event in reversed(events_of(rt, application_id, "EV-10"))
            if event.payload.get("decision_id") == decision_id and event.payload.get("decision") == fact.value
        ),
        None,
    )


def _datetime(value: object) -> datetime | None:
    try:
        result = datetime.fromisoformat(value)
        return result if result.utcoffset() is not None else None
    except (TypeError, ValueError):
        return None


@implements("DL-18")
def written_notice_sends(
    rt: Runtime, application_id: str, decision_id: str, *, communication_id: str | None = None
) -> dict[str, Event]:
    """Map each proved recipient to a written N-01 send of this exact decision."""
    decision = _decision(rt, application_id, decision_id)
    if decision is None:
        return {}
    recipients = set(decision_notice_recipients(rt, application_id, decision))
    sends: dict[str, Event] = {}
    for event in sorted(events_of(rt, application_id, "EV-11"), key=lambda item: (item.occurred_at, item.event_id)):
        payload = event.payload
        ids = payload.get("communication_ids")
        method = payload.get("method")
        sent_at = _datetime(payload.get("sent_at"))
        if (
            payload.get("decision_id") != decision_id
            or payload.get("decision") != decision.payload.get("decision")
            or payload.get("notice_id") != "N-01"
            or payload.get("received_at") is not None
            or method not in WRITTEN
            or not isinstance(ids, list)
            or not ids
            or not all(isinstance(item, str) for item in ids)
            or len(ids) != len(set(ids))
            or sent_at != event.occurred_at
            or event.occurred_at < decision.occurred_at
            or event.event_id <= decision.event_id
        ):
            continue
        for linked_id in ids:
            if communication_id is not None and linked_id != communication_id:
                continue
            row = rt.conn.execute("SELECT * FROM communication WHERE communication_id = ?", (linked_id,)).fetchone()
            if (
                row is None
                or row["application_id"] != application_id
                or row["template_id"] != "N-01"
                or row["recipient_party_id"] not in recipients
                or row["method"] != method
                or _datetime(row["sent_at"]) != sent_at
                or hashlib.sha256(row["content"].encode("utf-8")).hexdigest() != row["content_sha256"]
            ):
                continue
            sends.setdefault(row["recipient_party_id"], event)
    return sends


def _current_decision(rt: Runtime, application_id: str) -> str | None:
    decisions = events_of(rt, application_id, "EV-10")
    return decisions[-1].payload.get("decision_id") if decisions else None


@implements("DL-19")
def valid_actual_receipt(
    rt: Runtime, application_id: str, event: Event, *, decision_id: str | None = None, party_id: str | None = None
) -> bool:
    """Validate a recipient's actual receipt against its decision and stored communication."""
    payload = event.payload
    if (
        event.application_id != application_id
        or event.event_type not in {"EV-11", "notice_received:N-01"}
        or payload.get("notice_id") != "N-01"
        or payload.get("receipt_basis") != "actual"
        or not isinstance(payload.get("communication_id"), str)
        or not payload.get("communication_id")
        or _datetime(payload.get("received_at")) != event.occurred_at
    ):
        return False
    decision_id = decision_id or _current_decision(rt, application_id)
    decision = _decision(rt, application_id, decision_id) if decision_id else None
    if decision is None or decision.payload.get("decision") not in ADVERSE:
        return False
    row = rt.conn.execute(
        "SELECT * FROM communication WHERE communication_id = ?", (payload.get("communication_id"),)
    ).fetchone()
    if (
        row is None
        or row["application_id"] != application_id
        or row["receipt_basis"] != "actual"
        or _datetime(row["received_at"]) != event.occurred_at
        or (party_id and row["recipient_party_id"] != party_id)
    ):
        return False
    send = written_notice_sends(rt, application_id, decision_id, communication_id=row["communication_id"]).get(
        row["recipient_party_id"]
    )
    return bool(
        send
        and row["communication_id"] in send.payload["communication_ids"]
        and event.event_id > send.event_id
        and event.occurred_at >= send.occurred_at
    )


def latest_actual_receipt(
    rt: Runtime, application_id: str, *, decision_id: str | None = None, party_id: str | None = None
) -> Event | None:
    """Return the first actual receipt of the current decision or a specified decision."""
    if party_id is None:
        from los.notices.send import recipients_of

        try:
            party_id = recipients_of(rt, application_id)[0]
        except FactError:
            return None
    return min(
        (
            event
            for event_type in ("EV-11", "notice_received:N-01")
            for event in events_of(rt, application_id, event_type)
            if valid_actual_receipt(rt, application_id, event, decision_id=decision_id, party_id=party_id)
        ),
        key=lambda event: (event.occurred_at, event.event_id),
        default=None,
    )
