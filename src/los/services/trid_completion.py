"""Record already-performed, occurrence-scoped TRID corrections."""

import hashlib
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.deadlines.engine import deadlines_of, event_order
from los.errors import FactError, WorkflowError
from los.runtime import Runtime
from los.types import new_id
from los.workflow.events import Event, events_of, record_event, register_event_type

TOLERANCE_CURE = "tolerance_refund_and_corrected_disclosure_completed"
POST_CORRECTION = "post_consummation_corrected_disclosure_delivered"
POST_INFO = "post_consummation_event_info"
register_event_type(TOLERANCE_CURE, "Refund and corrected Closing Disclosure completed")
register_event_type(POST_CORRECTION, "Corrected post-consummation Closing Disclosure delivered or mailed")


def _request(rt: Runtime, app: str, request: str) -> None:
    rows = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (app,)).fetchall()
    if len(rows) != 1 or rows[0]["id"] != request:
        raise WorkflowError("The application must have one matching credit request for this completion.")


def _documents(rt: Runtime, identifiers: list[str]) -> None:
    if not all(
        isinstance(identifier, str)
        and identifier.strip()
        and rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (identifier,)).fetchone()
        for identifier in identifiers
    ):
        raise FactError("Each evidence document must exist.")


def _event(rt: Runtime, app: str, event_id: int, kind: str) -> Event:
    found = next((event for event in events_of(rt, app, kind) if event.event_id == event_id), None)
    if found is None:
        raise FactError("The referenced event does not belong to this application.")
    return found


def _deadline(rt: Runtime, app: str, rule: str, trigger: Event) -> object:
    rows = [
        row
        for row in deadlines_of(rt, app)
        if row.deadline_rule_id == rule
        and row.trigger_event_id == trigger.event_id
        and row.cls == "M"
        and row.status in {"open", "met", "missed"}
    ]
    if len(rows) != 1:
        raise WorkflowError("There is no unique matching deadline occurrence.")
    return rows[0]


def _notice(rt: Runtime, app: str, request: str, communication_id: str) -> tuple[Event, dict]:
    row = rt.conn.execute(
        "SELECT * FROM communication WHERE communication_id = ? AND application_id = ? AND template_id = 'N-08-CD'",
        (communication_id, app),
    ).fetchone()
    if row is None or row["method"] not in {"in_person", "us_mail", "courier", "electronic"}:
        raise FactError("The corrected Closing Disclosure delivery is not on file for this application.")
    linked = rt.conn.execute(
        "SELECT id FROM application_party WHERE application_id = ? AND party_id = ?", (app, row["recipient_party_id"])
    ).fetchall()
    if not any(
        (role := rt.store.get("application_party", item["id"], "role"))
        and role.value in ("applicant", "co_applicant", "borrower", "co_borrower")
        for item in linked
    ):
        raise FactError("The disclosure recipient is not an applicant.")
    try:
        snapshot = json.loads(row["data_snapshot"])
        sent_at = datetime.fromisoformat(row["sent_at"])
    except (ValueError, TypeError):
        raise FactError("The disclosure delivery evidence is invalid.") from None
    if hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]:
        raise FactError("The recorded disclosure evidence is invalid.")
    if not isinstance(snapshot, dict) or snapshot.get("credit_request_id") != request or sent_at.tzinfo is None:
        raise FactError("The disclosure does not identify the matching credit request.")
    sends = [
        e
        for e in events_of(rt, app, "notice_sent:N-08-CD")
        if isinstance(e.payload.get("communication_ids"), list)
        and communication_id in e.payload["communication_ids"]
        and e.occurred_at == sent_at
    ]
    if len(sends) != 1 or sent_at > rt.clock.now():
        raise FactError("The actual disclosure delivery is not established.")
    return sends[0], snapshot


def _scope(row: object) -> dict:
    return {
        "deadline_id": row.deadline_id,
        "deadline_rule_id": row.deadline_rule_id,
        "trigger_event_id": row.trigger_event_id,
        "subject_id": row.subject_id,
    }


def _record(rt: Runtime, app: str, kind: str, by: str, at: datetime, payload: dict, docs: list[str]) -> Event:
    for event in events_of(rt, app, kind):
        if event.occurred_at == at and event.payload == payload and event.evidence_document_ids == tuple(docs):
            return event
    return record_event(rt, app, kind, by=by, occurred_at=at, payload=payload, evidence=docs)


def tolerance_cure(
    rt: Runtime,
    app: str,
    request: str,
    close_id: int,
    refund_amount: Decimal,
    refund_at: datetime,
    refund_document: str,
    excess_document: str,
    communication_id: str,
    *,
    by: str,
) -> Event:
    with transaction(rt.conn):
        _request(rt, app, request)
        _documents(rt, [excess_document, refund_document])
        close = _event(rt, app, close_id, "EV-16")
        row = _deadline(rt, app, "DL-07a", close)
        send, snapshot = _notice(rt, app, request, communication_id)
        sent = send.occurred_at
        if (
            refund_amount <= 0
            or refund_at.tzinfo is None
            or not close.occurred_at <= refund_at <= rt.clock.now()
            or sent < close.occurred_at
        ):
            raise FactError("The refund amount and dates do not establish a completed cure.")
        try:
            reflects_refund = Decimal(str(snapshot.get("refund_amount"))) == refund_amount
        except (InvalidOperation, ValueError, TypeError):
            reflects_refund = False
        if not reflects_refund:
            raise FactError("The corrected disclosure does not show this refund.")
        payload = {
            **_scope(row),
            "credit_request_id": request,
            "refund_amount": str(refund_amount),
            "refund_occurred_at": refund_at.isoformat(),
            "corrected_cd_communication_id": communication_id,
        }
        return _record(rt, app, TOLERANCE_CURE, by, max(refund_at, sent), payload, [excess_document, refund_document])


def post_info(
    rt: Runtime,
    app: str,
    request: str,
    close_id: int,
    settlement_on: date,
    received_at: datetime,
    document: str,
    description: str,
    amount_change: str,
    *,
    by: str,
) -> Event:
    with transaction(rt.conn):
        _request(rt, app, request)
        _documents(rt, [document])
        close = _event(rt, app, close_id, "EV-16")
        close_day = close.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        if (
            not description.strip()
            or not amount_change.strip()
            or received_at.tzinfo is None
            or received_at > rt.clock.now()
        ):
            raise FactError("The settlement change and its receipt time are required.")
        learned = received_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        if (
            not close_day <= settlement_on <= learned
            or (settlement_on - close_day).days > 30
            or received_at < close.occurred_at
        ):
            raise FactError("The settlement or information date is outside the supported timing.")
        payload = {
            "credit_request_id": request,
            "subject_id": request,
            "consummation_event_id": close_id,
            "settlement_event_on": settlement_on.isoformat(),
            "amount_change": amount_change,
            "description": description,
            "consumer_amount_changed": True,
            "per_diem_interest_only": False,
        }
        return _record(rt, app, POST_INFO, by, received_at, payload, [document])


def post_correction(
    rt: Runtime, app: str, request: str, info_id: int, communication_id: str, document: str, *, by: str
) -> Event:
    with transaction(rt.conn):
        _request(rt, app, request)
        _documents(rt, [document])
        info = _event(rt, app, info_id, POST_INFO)
        if info.payload.get("credit_request_id") != request:
            raise FactError("The information event does not belong to this credit request.")
        if (
            info.payload.get("consumer_amount_changed") is not True
            or info.payload.get("per_diem_interest_only") is not False
        ):
            raise FactError("The information event does not establish a qualifying consumer-paid change.")
        close_id = info.payload.get("consummation_event_id")
        if not isinstance(close_id, int):
            raise FactError("The information event does not identify consummation.")
        close = _event(rt, app, close_id, "EV-16")
        try:
            settlement_on = date.fromisoformat(info.payload["settlement_event_on"])
        except (KeyError, ValueError, TypeError):
            raise FactError("The information event has no valid settlement date.") from None
        close_day = close.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        info_day = info.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        if not close_day <= settlement_on <= info_day or (settlement_on - close_day).days > 30:
            raise FactError("The information event does not establish a qualifying settlement date.")
        row = _deadline(rt, app, "DL-07b", info)
        send, snapshot = _notice(rt, app, request, communication_id)
        if (
            snapshot.get("information_event_id") != info_id
            or event_order(send) <= event_order(info)
            or snapshot.get("settlement_change") != info.payload.get("amount_change")
        ):
            raise FactError("The corrected disclosure does not establish this settlement change.")
        payload = {**_scope(row), "credit_request_id": request, "corrected_cd_communication_id": communication_id}
        return _record(rt, app, POST_CORRECTION, by, send.occurred_at, payload, [document])


def record_corrected_disclosure(
    rt: Runtime,
    app: str,
    request: str,
    recipient: str,
    method: str,
    delivered_at: datetime,
    document: str,
    version_reference: str,
    change_kind: str,
    change_value: str,
    information_event_id: int | None,
    *,
    by: str,
) -> str:
    """Record staff-attested delivery of an identified external correction; no delivery occurs here."""
    with transaction(rt.conn):
        _request(rt, app, request)
        _documents(rt, [document])
        if method not in {"in_person", "us_mail", "courier"}:
            raise FactError("Use a supported written delivery method for this record.")
        if (
            delivered_at.tzinfo is None
            or delivered_at > rt.clock.now()
            or not version_reference.strip()
            or not change_value.strip()
        ):
            raise FactError("The delivery time, version and corrected item are required.")
        if change_kind not in {"refund_amount", "settlement_change"}:
            raise FactError("Choose the refund or settlement change being documented.")
        if change_kind == "refund_amount":
            try:
                amount = Decimal(change_value)
                if not amount.is_finite() or amount <= 0:
                    raise ValueError
            except (InvalidOperation, ValueError):
                raise FactError("The refund must be a positive amount.") from None
        links = rt.conn.execute(
            "SELECT id FROM application_party WHERE application_id = ? AND party_id = ?", (app, recipient)
        ).fetchall()
        if not any(
            (role := rt.store.get("application_party", link["id"], "role"))
            and role.value in ("applicant", "co_applicant", "borrower", "co_borrower")
            for link in links
        ):
            raise FactError("The disclosure recipient is not an applicant.")
        if change_kind == "settlement_change":
            if information_event_id is None:
                raise FactError("Identify the settlement information event.")
            info = _event(rt, app, information_event_id, POST_INFO)
            if (
                info.payload.get("credit_request_id") != request
                or info.payload.get("amount_change") != change_value
                or delivered_at < info.occurred_at
            ):
                raise FactError("The correction does not match the settlement information.")
        snapshot = {
            "credit_request_id": request,
            "evidence_document_id": document,
            "version_reference": version_reference,
            "information_event_id": information_event_id,
            change_kind: change_value,
        }
        content = (
            "Staff record of an already delivered corrected Closing Disclosure. "
            f"Document: {document}; version: {version_reference}; "
            f"{change_kind.replace('_', ' ')}: {change_value}."
        )
        identifier = new_id()
        rt.conn.execute(
            "INSERT INTO communication (communication_id, application_id, template_id, template_version, "
            "recipient_party_id, method, sent_at, content, content_sha256, data_snapshot, retention_class, "
            "created_at, created_by) VALUES (?, ?, 'N-08-CD', 'external-correction-record', "
            "?, ?, ?, ?, ?, ?, 'reg_z_disclosure', ?, ?)",
            (
                identifier,
                app,
                recipient,
                method,
                delivered_at.isoformat(),
                content,
                hashlib.sha256(content.encode()).hexdigest(),
                json.dumps(snapshot, sort_keys=True),
                rt.clock.now().isoformat(),
                by,
            ),
        )
        record_event(
            rt,
            app,
            "notice_sent:N-08-CD",
            by=by,
            occurred_at=delivered_at,
            payload={
                "notice_id": "N-08-CD",
                "communication_ids": [identifier],
                "sent_at": delivered_at.isoformat(),
                "recorded_external_delivery": True,
            },
            evidence=[document],
        )
        return identifier
