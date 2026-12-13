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
        _documents(rt, [excess_document, refund_document])
        close = _event(rt, app, close_id, "EV-16")
        results = close.payload.get("tolerance_results")
        computed = results.get(request) if isinstance(results, dict) else None
        if computed is None:
            _request(rt, app, request)  # preserve the legacy single-request review path
            row = _deadline(rt, app, "DL-07a", close)
        else:
            from los.workflow.closing import TOLERANCE_OCCURRENCE

            if (
                rt.conn.execute(
                    "SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request, app)
                ).fetchone()
                is None
            ):
                raise FactError("The request does not belong to this application.")
            try:
                expected = Decimal(computed["refund"])
            except (KeyError, InvalidOperation, TypeError, ValueError):
                raise FactError("The locked tolerance result is invalid.") from None
            if expected <= 0 or refund_amount != expected:
                raise FactError("The refund does not match the computed cure for this request.")
            occurrences = [
                event
                for event in events_of(rt, app, TOLERANCE_OCCURRENCE)
                if event.payload.get("consummation_event_id") == close.event_id
                and event.payload.get("credit_request_id") == request
            ]
            if len(occurrences) != 1:
                raise WorkflowError("There is no unique tolerance occurrence for this request.")
            row = _deadline(rt, app, "DL-07a", occurrences[0])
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
        if "refund_paid" in snapshot:
            shown = snapshot["refund_paid"]
            try:
                matches = (
                    shown["document_id"] == refund_document
                    and datetime.fromisoformat(shown["occurred_at"]) == refund_at
                )
            except (KeyError, TypeError, ValueError):
                matches = False
            if not matches:
                raise FactError("The refund must match the evidence recorded with the corrected disclosure.")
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


TOLERANCE_EVIDENCE = "tolerance_settlement_evidence_recorded"
register_event_type(TOLERANCE_EVIDENCE, "Settlement evidence recorded for tolerance review")


def record_tolerance_evidence(rt: Runtime, app: str, body: dict, *, by: str) -> Event:
    """Store documented settlement evidence, without inferring a calculation or completeness."""
    from los.types import encode

    request = body["credit_request_id"]
    if (
        rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request, app)).fetchone()
        is None
    ):
        raise FactError("The request does not belong to this application.")
    _documents(rt, [body["evidence_document_id"]])
    charges = body["charges"]
    if not isinstance(charges, list):
        raise FactError("Charges must be a list.")
    seen = set()
    normalized = []
    for charge in charges:
        if not isinstance(charge, dict) or set(charge) != {"fee_id", "amount", "obtained"}:
            raise FactError("Each charge needs its fee ID, final amount, and obtained status.")
        fee_id = charge["fee_id"]
        if (
            not isinstance(fee_id, str)
            or fee_id in seen
            or rt.conn.execute("SELECT 1 FROM fee WHERE id = ? AND credit_request_id = ?", (fee_id, request)).fetchone()
            is None
        ):
            raise FactError("Each fee must uniquely belong to the request.")
        if charge["obtained"] is not True and charge["obtained"] is not False:
            raise FactError("State whether the service was obtained.")
        amount = Decimal(encode(charge["amount"], "Decimal"))
        if amount < 0 or (not charge["obtained"] and amount != 0):
            raise FactError("Invalid final amount for this charge.")
        seen.add(fee_id)
        normalized.append({"fee_id": fee_id, "amount": str(amount), "obtained": charge["obtained"]})
    amounts = {}
    for field in (
        "estimated_specific_credits",
        "estimated_general_credits",
        "actual_specific_credits",
        "actual_general_credits",
        "prior_refund",
    ):
        value = Decimal(encode(body[field], "Decimal"))
        if value < 0:
            raise FactError("Credit and refund amounts cannot be negative.")
        amounts[field] = str(value)
    evidence = [body["evidence_document_id"]]
    if Decimal(amounts["prior_refund"]) > 0:
        if body.get("prior_refund_reflected_in_final") is not False:
            raise FactError("The prior refund needs evidence that it is not already reflected in final charges.")
        refunded_at = body.get("prior_refund_occurred_at")
        if not isinstance(refunded_at, datetime) or refunded_at.tzinfo is None or refunded_at > rt.clock.now():
            raise FactError("A prior refund needs its actual past time.")
        refund_document = body.get("prior_refund_document_id")
        if refund_document == body["evidence_document_id"]:
            raise FactError("A prior refund needs independent evidence.")
        _documents(rt, [refund_document])
        evidence.append(refund_document)
    return record_event(
        rt,
        app,
        TOLERANCE_EVIDENCE,
        by=by,
        payload={
            "credit_request_id": request,
            "charges": normalized,
            **amounts,
            "settlement_final": body["settlement_final"],
            "prior_refund_occurred_at": body.get("prior_refund_occurred_at").isoformat()
            if body.get("prior_refund_occurred_at")
            else None,
        },
        evidence=evidence,
    )


TOLERANCE_REVISION = "tolerance_revision_evidence_recorded"
register_event_type(TOLERANCE_REVISION, "Evidence of a charge-specific tolerance revision")


def record_tolerance_revision(rt: Runtime, app: str, body: dict, *, by: str) -> Event:
    """Bind a documented change and its affected amounts to the actual disclosure."""
    from los.types import encode

    request = body["credit_request_id"]
    if (
        rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request, app)).fetchone()
        is None
    ):
        raise FactError("The request does not belong to this application.")
    _documents(rt, [body["evidence_document_id"]])
    kinds = {
        "changed_settlement": {"unexpected_event", "relied_information_changed", "new_information"},
        "changed_eligibility": {"creditworthiness", "security_value"},
        "consumer_requested": {"consumer_terms_request", "consumer_settlement_request"},
        "expiration": {"intent_after_offer_period"},
        "rate_lock": {"points_changed", "credits_changed"},
        "construction_delay": {"construction_delay"},
    }
    if body["reason"] not in kinds:
        raise FactError("This revision reason is not supported for automatic evaluation.")
    if (
        body.get("circumstance_kind") not in kinds[body["reason"]]
        or not isinstance(body.get("change_description"), str)
        or not body["change_description"].strip()
    ):
        raise FactError("Describe the documented cause and its kind.")
    reason_details = body.get("reason_details") or {}
    extra_evidence = []
    if not isinstance(reason_details, dict):
        raise FactError("Revision details must be an object.")
    if (reason_details.get("rate_dependent_credits") is True) != (
        body["reason"] == "rate_lock" and body["circumstance_kind"] == "credits_changed"
    ):
        raise FactError("Identify rate-dependent credit revisions explicitly.")
    if body["reason"] == "construction_delay":
        if not isinstance(reason_details, dict) or set(reason_details) != {
            "original_communication_id",
            "permit_status",
            "permit_issued_on",
            "permit_evidence_document_id",
        }:
            raise FactError("Construction needs the original disclosed reservation and documented permit status.")
        original = rt.conn.execute(
            "SELECT * FROM communication WHERE communication_id = ? AND application_id = ? "
            "AND template_id = 'N-08-LE' AND is_copy = 0",
            (reason_details["original_communication_id"], app),
        ).fetchone()
        _documents(rt, [reason_details["permit_evidence_document_id"]])
        try:
            original_data = json.loads(original["data_snapshot"]) if original else {}
            original_at = datetime.fromisoformat(original["sent_at"]) if original else None
            expected = date.fromisoformat(original_data["construction_expected_settlement_on"])
            reservation = original_data["construction_reservation"]
            permit_on = (
                date.fromisoformat(reason_details["permit_issued_on"]) if reason_details["permit_issued_on"] else None
            )
        except (KeyError, TypeError, ValueError):
            raise FactError("The original construction disclosure is incomplete.") from None
        fact = rt.store.get("credit_request", request, "initial_construction_of_dwelling")
        if (
            original is None
            or original_at is None
            or original_data.get("credit_request_id") != request
            or fact is None
            or fact.value is not True
            or reservation != "We may issue revised disclosures at any time prior to 60 days before consummation."
            or reservation not in original["content"]
            or expected.isoformat() not in original["content"]
            or hashlib.sha256(original["content"].encode()).hexdigest() != original["content_sha256"]
            or not any(
                original["communication_id"] in e.payload.get("communication_ids", []) and e.occurred_at == original_at
                for e in events_of(rt, app, "EV-05")
            )
            or reason_details["permit_status"] not in {"not_issued", "issued"}
            or (reason_details["permit_status"] == "not_issued" and permit_on is not None)
            or (reason_details["permit_status"] == "issued" and permit_on is None)
        ):
            raise FactError("The original notice or construction/permit evidence does not qualify.")
        extra_evidence.append(reason_details["permit_evidence_document_id"])
    if body["reason"] == "expiration":
        from los.calendars import BD_G, add_days

        if not isinstance(reason_details, dict) or set(reason_details) != {
            "original_communication_id",
            "intent_event_id",
            "offer_expires_on",
            "offer_period_evidence_document_id",
        }:
            raise FactError("Expiration needs the original estimate, intent and documented offer period.")
        offer_document = reason_details["offer_period_evidence_document_id"]
        _documents(rt, [offer_document])
        original = rt.conn.execute(
            "SELECT * FROM communication WHERE communication_id = ? AND application_id = ? "
            "AND template_id = 'N-08-LE' AND is_copy = 0",
            (reason_details["original_communication_id"], app),
        ).fetchone()
        if original is None:
            raise FactError("The original Loan Estimate is not on file.")
        try:
            original_snapshot = json.loads(original["data_snapshot"])
            original_at = datetime.fromisoformat(original["sent_at"])
            expires = date.fromisoformat(reason_details["offer_expires_on"])
        except (TypeError, ValueError):
            raise FactError("The original offer evidence is invalid.") from None
        if (
            original_snapshot.get("credit_request_id") != request
            or hashlib.sha256(original["content"].encode()).hexdigest() != original["content_sha256"]
            or not any(
                original["communication_id"] in e.payload.get("communication_ids", []) and e.occurred_at == original_at
                for e in events_of(rt, app, "EV-05")
            )
        ):
            raise FactError("The original estimate is not established for this request.")
        initial_day = original_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        if expires < add_days(initial_day, 10, BD_G, rt.calendars):
            raise FactError("The documented offer period ends before ten business days.")
        intents = [e for e in events_of(rt, app, "EV-06") if e.occurred_at >= original_at]
        count = rt.conn.execute("SELECT count(*) FROM credit_request WHERE application_id = ?", (app,)).fetchone()[0]
        intents = [
            e
            for e in intents
            if e.payload.get("credit_request_id") == request
            or (count == 1 and e.payload.get("credit_request_id") is None)
        ]
        selected = next((e for e in intents if e.event_id == reason_details["intent_event_id"]), None)
        if (
            selected is None
            or selected.occurred_at != body["information_received_at"]
            or selected.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() <= expires
            or any(e.occurred_at < selected.occurred_at for e in intents)
        ):
            raise FactError("The first documented intent must occur after the full offer period.")
        extra_evidence.append(offer_document)
    if body["reason"] == "rate_lock":
        if not isinstance(reason_details, dict) or set(reason_details) != {
            "original_communication_id",
            "lock_occurred_at",
            "lock_evidence_document_id",
            "rate_dependent_charge_ids",
        } | ({"rate_dependent_credits"} if reason_details.get("rate_dependent_credits") is True else set()):
            raise FactError(
                "A rate-lock revision needs the original unlocked LE, documented lock, and rate-dependent charges."
            )
        lock_document = reason_details["lock_evidence_document_id"]
        _documents(rt, [lock_document])
        original = rt.conn.execute(
            "SELECT * FROM communication WHERE communication_id = ? AND application_id = ? "
            "AND template_id = 'N-08-LE' AND is_copy = 0",
            (reason_details["original_communication_id"], app),
        ).fetchone()
        try:
            snapshot = json.loads(original["data_snapshot"]) if original else {}
            original_at = datetime.fromisoformat(original["sent_at"]) if original else None
            locked_at = datetime.fromisoformat(reason_details["lock_occurred_at"])
        except (TypeError, ValueError):
            raise FactError("The rate lock evidence is invalid.") from None
        if (
            original is None
            or snapshot.get("credit_request_id") != request
            or snapshot.get("rate_lock_expiry") != "no rate lock"
            or original_at is None
            or locked_at.tzinfo is None
            or locked_at <= original_at
            or locked_at != body["information_received_at"]
            or hashlib.sha256(original["content"].encode()).hexdigest() != original["content_sha256"]
            or not any(
                original["communication_id"] in e.payload.get("communication_ids", []) and e.occurred_at == original_at
                for e in events_of(rt, app, "EV-05")
            )
        ):
            raise FactError("The original estimate and documented lock do not establish an unlocked rate.")
        ids = reason_details["rate_dependent_charge_ids"]
        if (
            not isinstance(ids, list)
            or (not ids and reason_details.get("rate_dependent_credits") is not True)
            or len(ids) != len(set(ids))
            or set(ids) != set(body["affected_charges"])
        ):
            raise FactError("Identify each affected rate-dependent charge.")
        for identifier in ids:
            fee_type = rt.store.get("fee", identifier, "fee_type")
            if (
                fee_type is None
                or fee_type.value != "origination"
                or rt.conn.execute(
                    "SELECT 1 FROM fee WHERE id = ? AND credit_request_id = ?", (identifier, request)
                ).fetchone()
                is None
            ):
                raise FactError("This rate-lock path supports documented origination points only.")
        extra_evidence.append(lock_document)
    info = body["information_received_at"]
    if info.tzinfo is None or info > rt.clock.now():
        raise FactError("The information time must be a known past instant.")
    row = rt.conn.execute(
        "SELECT * FROM communication WHERE communication_id = ? AND application_id = ? AND is_copy = 0",
        (body["communication_id"], app),
    ).fetchone()
    if (
        row is None
        or row["template_id"] not in {"N-08-LE", "N-08-CD"}
        or row["method"] not in {"in_person", "us_mail", "courier", "electronic"}
    ):
        raise FactError("The revision must identify an actual delivered disclosure.")
    try:
        snapshot = json.loads(row["data_snapshot"])
        sent = datetime.fromisoformat(row["sent_at"])
    except (TypeError, ValueError):
        raise FactError("The disclosure evidence is invalid.") from None
    if (
        snapshot.get("credit_request_id") != request
        or sent < info
        or sent > rt.clock.now()
        or hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]
    ):
        raise FactError("The disclosure does not establish this request's revision.")
    event_type = "EV-05" if row["template_id"] == "N-08-LE" else "notice_sent:N-08-CD"
    if not any(
        body["communication_id"] in event.payload.get("communication_ids", []) and event.occurred_at == sent
        for event in events_of(rt, app, event_type)
    ):
        raise FactError("The disclosure send event is not established.")
    effects = body["affected_charges"]
    disclosed = snapshot.get("tolerance_charges")
    if (
        not isinstance(effects, dict)
        or (not effects and reason_details.get("rate_dependent_credits") is not True)
        or not isinstance(disclosed, list)
    ):
        raise FactError("Provide affected charge amounts and a structured disclosure snapshot.")
    if reason_details.get("rate_dependent_credits") is True:
        try:
            old_specific = Decimal(json.loads(original["data_snapshot"])["specific_lender_credits"])
            old_general = Decimal(json.loads(original["data_snapshot"])["general_lender_credits"])
            new_specific = Decimal(snapshot["specific_lender_credits"])
            new_general = Decimal(snapshot["general_lender_credits"])
            if (
                any(
                    not value.is_finite() or value < 0
                    for value in (old_specific, old_general, new_specific, new_general)
                )
                or new_specific + new_general == old_specific + old_general
            ):
                raise ValueError("not a credit reduction")
        except (KeyError, TypeError, ValueError, InvalidOperation):
            raise FactError("Both actual disclosures need specific and general credit amounts.") from None
        for source, values in ((original, (old_specific, old_general)), (row, (new_specific, new_general))):
            if any(
                f"{label}: {value}" not in source["content"]
                for label, value in zip(("Specific lender credits", "General lender credits"), values, strict=True)
            ):
                raise FactError("The actual disclosure must show both credit amounts.")
    identifiers = {item.get("fee_id") for item in disclosed if isinstance(item, dict)}
    normalized = {}
    for fee, amount in effects.items():
        value = Decimal(encode(amount, "Decimal"))
        if fee not in identifiers or value == 0:
            raise FactError("Each affected charge needs a documented change in this disclosure.")
        if value < 0:
            # Only a rate-lock points reduction has a mandatory lower baseline.
            # Both actual Loan Estimates must identify the same points line.
            if body["reason"] != "rate_lock" or row["template_id"] != "N-08-LE":
                raise FactError("A decrease requires documented rate-lock points on both Loan Estimates.")
            try:
                before = json.loads(original["data_snapshot"])
                old_points, new_points = before["points"], snapshot["points"]
                revised_lock_expiry = datetime.fromisoformat(snapshot["rate_lock_expiry"])
                old_amount = Decimal(str(old_points["amount"]))
                new_amount = Decimal(str(new_points["amount"]))
                old_lines = [item for item in before["tolerance_charges"] if item.get("fee_id") == fee]
                new_lines = [item for item in disclosed if item.get("fee_id") == fee]
                if (
                    revised_lock_expiry.tzinfo is None
                    or revised_lock_expiry.utcoffset() is None
                    or revised_lock_expiry < sent
                    or old_points["fee_id"] != fee
                    or new_points["fee_id"] != fee
                    or len(old_lines) != 1
                    or len(new_lines) != 1
                    or Decimal(str(old_lines[0]["amount"])) != old_amount
                    or Decimal(str(new_lines[0]["amount"])) != new_amount
                    or not old_amount.is_finite()
                    or not new_amount.is_finite()
                    or new_amount < 0
                    or new_amount - old_amount != value
                ):
                    raise ValueError
            except (KeyError, TypeError, ValueError, InvalidOperation):
                raise FactError("Both Loan Estimates must show the exact points decrease.") from None
        normalized[fee] = str(value)
    return record_event(
        rt,
        app,
        TOLERANCE_REVISION,
        by=by,
        payload={
            "credit_request_id": request,
            "communication_id": body["communication_id"],
            "reason": body["reason"],
            "circumstance_kind": body["circumstance_kind"],
            "change_description": body["change_description"].strip(),
            "information_received_at": info.isoformat(),
            "affected_charges": normalized,
            "reason_details": reason_details,
        },
        evidence=[body["evidence_document_id"], *extra_evidence],
    )
