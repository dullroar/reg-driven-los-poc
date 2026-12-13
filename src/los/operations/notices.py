"""Notice operations: which notices apply, what they say, how they go out and how their receipt is recorded.

Specification Part II sections 7 and 8, N-R1 to N-R3, RR-1. The text of a notice comes from `los.notices`. One small
table below joins each notice ID to the function that builds its data and the service function that sends it.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, time
from typing import Any
from zoneinfo import ZoneInfo

from los.clock import INSTITUTION_ZONE
from los.deadlines.conditions import PREDICATES, condition_state
from los.deadlines.engine import deadlines_of, load_rules
from los.deadlines.score_duties import active_duties
from los.errors import ControlError, FactError, LosError, WorkflowError
from los.notices import content
from los.notices.render import appraisal_notice_data, notice_of_action_data, render
from los.notices.send import (
    DOCUMENTARY_PREVIEWS,
    check_applies,
    load_notices,
    record_electronic_evidence,
    territory_recipients,
)
from los.notices.send import record_receipt as record_communication_receipt
from los.operations.registry import BadRequest, Call, GateBlocked, NotFound, operation
from los.rules.determinations import current, effective_outcome
from los.runtime import Runtime
from los.services import decision as decision_service
from los.services import disclosures
from los.spec import implements
from los.workflow.gates import check
from los.workflow.states import status_of

Data = Callable[[Runtime, str], dict[str, Any]]
Send = Callable[..., list[str]]


@dataclass(frozen=True)
class NoticeKind:
    """What the operations know about one notice that a person can send."""

    data: Data
    send: Send
    stops: tuple[str, ...]  # the events that meet the deadline rows of this notice


def _decision_of(rt: Runtime, application_id: str) -> str:
    row = rt.conn.execute(
        "SELECT id FROM credit_decision WHERE application_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1",
        (application_id,),
    ).fetchone()  # read model
    if row is None:
        raise BadRequest("This notice needs a credit decision. The application has none yet.")
    return str(row["id"])


def _n01_data(rt: Runtime, application_id: str) -> dict[str, Any]:
    return notice_of_action_data(rt, application_id, _decision_of(rt, application_id))


def _n01_send(rt: Runtime, application_id: str, *, by: str, method: str) -> list[str]:
    decision_id = _decision_of(rt, application_id)
    try:
        return decision_service.send_notice_of_action(rt, application_id, decision_id, by=by, method=method)
    except ControlError as error:
        if "G-04" in error.spec_ids:
            raise GateBlocked(check(rt, "G-04", application_id, decision_id=decision_id)) from error
        raise


NOTICES: dict[str, NoticeKind] = {
    "N-01": NoticeKind(_n01_data, _n01_send, ("EV-10", "EV-11")),
    "N-02": NoticeKind(content.n02_data, disclosures.send_incompleteness_notice, ("notice_sent:N-02",)),
    "N-03": NoticeKind(
        lambda rt, app: appraisal_notice_data(rt), disclosures.send_appraisal_rights_notice, ("appraisal_notice_sent",)
    ),
    "N-04": NoticeKind(content.n04_data, disclosures.send_fca_disclosure, ("notice_sent:N-04",)),
    "N-05": NoticeKind(content.n05_data, disclosures.send_rate_review_notice, ("notice_sent:N-05",)),
    "N-06": NoticeKind(content.n06_data, disclosures.send_flood_notice, ("notice_sent:N-06", "notice_received:N-06")),
    "N-07": NoticeKind(content.n07_data, disclosures.send_flood_escrow_notice, ("notice_sent:N-07",)),
    "N-08-LE": NoticeKind(content.n08_le_data, disclosures.send_loan_estimate, ("EV-05",)),
    "N-08-CD": NoticeKind(content.n08_cd_data, disclosures.send_closing_disclosure, ("EV-14",)),
    "N-10": NoticeKind(content.n10_data, disclosures.request_monitoring_information, ("notice_sent:N-10",)),
    "N-11": NoticeKind(content.n11_data, disclosures.send_territory_notice, ("notice_sent:N-11",)),
    "N-12": NoticeKind(
        content.n12_data, disclosures.send_risk_based_pricing_notice, ("risk_based_pricing_notice_sent",)
    ),
    "N-13": NoticeKind(content.n13_data, disclosures.send_credit_score_disclosure, ("risk_based_pricing_notice_sent",)),
}
# The notices that print the credit score of one person. Only that person gets them.
SCORE_NOTICES = ("N-12", "N-13")


def _application(call: Call) -> str:
    application_id = call.path["application_id"]
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise NotFound(f"there is no application {application_id}")  # read model
    return application_id


def _kind(call: Call) -> tuple[str, NoticeKind]:
    notice_id = call.path["notice_id"]
    if notice_id not in load_notices(call.rt):
        raise NotFound(f"there is no notice {notice_id}")
    kind = NOTICES.get(notice_id)
    if kind is None:
        raise BadRequest(f"the notice {notice_id} has no send or preview in this operation")
    return notice_id, kind


@operation(
    "notices.applicable",
    "GET",
    "/applications/{application_id}/notices",
    summary="List the notices that apply to an application now",
)
def applicable_notices(call: Call) -> dict:
    """Result: `{"items": [{"notice_id", "title", "citation", "deadline_rule_id", "due_at" (a date or null),
    "status", "sent_count"}], "sent": [{"communication_id", "notice_id", "title", "recipient_party_id",
    "recipient_name", "is_copy", "method", "sent_at", "received_at"}]}`. `sent` holds each stored communication of
    the application, the oldest first.
    A notice applies when a deadline row that it meets is open (the rows come from the determinations),
    or a condition that it meets is open. Each N-12 or N-13 item identifies its own `credit_request_id`,
    `recipient_party_id` and `recipient_name`. `sent_count` is how many communications of the notice
    are stored. 404 for an unknown application."""
    application_id = _application(call)
    rt = call.rt
    notices = load_notices(rt)
    rules = load_rules(rt.reference_dir)
    open_rows = [row for row in deadlines_of(rt, application_id, "open") if row.cls == "M"]
    open_by_trigger = {row.trigger_event_id: row for row in open_rows}
    score_duties = active_duties(rt, application_id)
    items: list[dict[str, Any]] = []
    for notice_id, kind in NOTICES.items():
        sent = rt.conn.execute(  # read model
            "SELECT COUNT(*) AS n FROM communication WHERE application_id = ? AND template_id = ?",
            (application_id, notice_id),
        ).fetchone()["n"]
        if notice_id == "N-04":
            from los.deadlines.fca_eir_evidence import grouped_notice_status

            grouped = grouped_notice_status(rt, application_id)
            if grouped is not None:
                try:
                    recipient = disclosures.recipients_of(rt, application_id)[0]
                except LosError:
                    recipient = None
                name = rt.store.get("party", recipient, "legal_name") if recipient else None
                for request_id, complete in grouped.items():
                    if not complete:
                        try:
                            content.n04_data(rt, application_id, request_id)
                            ready = recipient is not None
                        except LosError:
                            ready = False
                        item = _item(notice_id, notices, "DL-24", None, "open" if ready else "review", sent)
                        item.update(
                            ready_to_send=ready,
                            credit_request_id=request_id,
                            recipient_party_id=recipient,
                            recipient_name=name.value if name else None,
                        )
                        items.append(item)
                continue
        if notice_id in SCORE_NOTICES:
            for duty in score_duties:
                row = open_by_trigger.get(duty.trigger.event_id)
                if duty.notice_id == notice_id and row is not None:
                    name = rt.store.get("party", duty.party_id, "legal_name")
                    item = _item(notice_id, notices, row.deadline_rule_id, None, row.status, sent)
                    item.update(
                        credit_request_id=duty.request_id,
                        recipient_party_id=duty.party_id,
                        recipient_name=name.value if name else None,
                    )
                    items.append(item)
            continue
        try:
            check_applies(rt, application_id, notice_id)
        except WorkflowError:
            continue  # a deadline row can stay open until the engine runs again
        if notice_id == "N-02":
            # DL-09 stops on several events, so the loop below does not find it.
            if status_of(rt, application_id) == "incomplete":
                for row in open_rows:
                    if row.deadline_rule_id == "DL-09":
                        due = row.due_at.isoformat() if row.due_at else None
                        items.append(_item(notice_id, notices, "DL-09", due, row.status, sent))
            continue
        if notice_id == "N-11":
            territory = current(rt.conn, "AR-12", application_id)
            if (
                territory
                and effective_outcome(rt.conn, "AR-12", application_id) == "notice_required"
                and not territory.details.get("record_on_file")
            ):
                items.append(_item(notice_id, notices, "DL-33", None, "open", sent))
            continue
        for rule in rules:
            if rule.stops_on not in kind.stops:
                continue
            base = rule.spec_id.split(" ")[0]
            if rule.method == "condition" or base in PREDICATES:
                if condition_state(rt, application_id, base) == "open":
                    items.append(_item(notice_id, notices, rule.spec_id, None, "open", sent))
                continue
            for row in open_rows:
                if row.deadline_rule_id == rule.spec_id:
                    due = row.due_at.isoformat() if row.due_at else None
                    items.append(_item(notice_id, notices, rule.spec_id, due, row.status, sent))
    for notice_id, rule_id in DOCUMENTARY_PREVIEWS.items():
        for row in open_rows:
            if row.deadline_rule_id == rule_id:
                due = row.due_at.isoformat() if row.due_at else None
                item = _item(notice_id, notices, rule_id, due, "review", 0)
                item.update(
                    ready_to_send=False,
                    documentary_only=True,
                    credit_request_id=row.subject_id,
                    trigger_event_id=row.trigger_event_id,
                )
                items.append(item)
    return {"items": items, "sent": _sent(call, application_id, notices)}


def _sent(call: Call, application_id: str, notices: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    rows = call.rt.conn.execute(  # read model
        "SELECT communication_id, template_id, recipient_party_id, is_copy, method, sent_at, received_at"
        " FROM communication WHERE application_id = ? ORDER BY sent_at, communication_id",
        (application_id,),
    ).fetchall()
    found = []
    for row in rows:
        name = call.rt.store.current("party", row["recipient_party_id"]).get("legal_name")
        found.append(
            {
                "communication_id": row["communication_id"],
                "notice_id": row["template_id"],
                "title": notices.get(row["template_id"], {}).get("title", "Notice"),
                "recipient_party_id": row["recipient_party_id"],
                "recipient_name": name.value if name else None,
                "is_copy": bool(row["is_copy"]),
                "method": row["method"],
                "sent_at": row["sent_at"],
                "received_at": row["received_at"],
            }
        )
    return found


def _item(
    notice_id: str, notices: dict[str, dict[str, str]], rule_id: str, due: str | None, status: str, sent: int
) -> dict[str, Any]:
    row = notices[notice_id]
    return {
        "notice_id": notice_id,
        "title": row["title"],
        "citation": row["cite"],
        "deadline_rule_id": rule_id,
        "due_at": due,
        "status": status,
        "sent_count": sent,
    }


@operation(
    "notices.preview",
    "GET",
    "/applications/{application_id}/notices/{notice_id}/preview",
    summary="Show the text that a notice would have now",
)
@implements("N-14", "N-15", "N-16", "N-17", "N-18", "N-20")
def preview_notice(call: Call) -> dict:
    """Result: `{"notice_id", "template_version", "text", "data_snapshot"}`. It stores nothing.
    For N-01, optional query `recipient_party_id` selects that recipient's copy. For N-12 and N-13 use
    `credit_request_id` and `recipient_party_id` when there is more than one choice. `joint_recipient_party_id`
    is for a score-free N-12 addressed to two consumers at the same address. For N-04, N-06 and N-07, use
    `credit_request_id` to select the credit request. 404 for an unknown application or
    notice. N-14 through N-18 show fictional examples and do not create proof of provision.
    400 `bad_request` for an unsupported notice. 403 `control` or 422 `invalid_fact` for missing evidence."""
    application_id = _application(call)
    notice_id = call.path["notice_id"]
    if notice_id == "N-20":
        from los.operations.mla_disclosure_private import n20_preview_data

        data = n20_preview_data(
            call.rt, application_id, call.query.get("credit_request_id"), call.query.get("recipient_party_id")
        )
    elif notice_id in DOCUMENTARY_PREVIEWS:
        data = {"mode": "simulation"}
    else:
        _, kind = _kind(call)
        data = _preview_data(call, application_id, notice_id, kind)
    rendered = render(notice_id, data)
    return {
        "notice_id": notice_id,
        "template_version": rendered.template_version,
        "text": rendered.text,
        "data_snapshot": rendered.data_snapshot,
    }


def _preview_data(call: Call, application_id: str, notice_id: str, kind: NoticeKind) -> dict:
    if notice_id == "N-01":
        data = notice_of_action_data(
            call.rt,
            application_id,
            _decision_of(call.rt, application_id),
            recipient_party_id=call.query.get("recipient_party_id"),
        )
    elif notice_id in SCORE_NOTICES:
        request_id, recipients = disclosures.score_notice_context(
            call.rt,
            application_id,
            notice_id,
            credit_request_id=call.query.get("credit_request_id"),
            recipient_party_id=call.query.get("recipient_party_id"),
            joint_recipient_party_id=call.query.get("joint_recipient_party_id"),
        )
        data = content.score_notice_data(call.rt, application_id, notice_id, request_id, recipients)
    elif notice_id in {"N-04", "N-06", "N-07", "N-08-LE", "N-08-CD"}:
        data = kind.data(call.rt, application_id, call.query.get("credit_request_id"))
    else:
        data = kind.data(call.rt, application_id)
    return data


@operation(
    "trid.send_closing_disclosure",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/closing-disclosure/send",
    summary="Send a Closing Disclosure for one credit request",
    roles=("closer",),
    body={"method": "Code"},
)
def send_closing_disclosure(call: Call) -> dict:
    """Send to the designated recipients. Refuse a request from another application or an inapplicable notice."""
    app = _application(call)
    request_id = call.path["credit_request_id"]
    if (
        call.rt.conn.execute(
            "SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request_id, app)
        ).fetchone()
        is None
    ):
        raise FactError("The credit request does not belong to this application.")
    check_applies(call.rt, app, "N-08-CD")
    content_data = content.n08_cd_data(call.rt, app, request_id)
    if "closing_disclosure" not in content_data or "cash_to_close_comparison" not in content_data:
        raise FactError("The Closing Disclosure needs complete settlement and comparison evidence before send.")
    ids = disclosures.send_closing_disclosure(
        call.rt, app, by=call.user["user_id"], method=call.body["method"], credit_request_id=request_id
    )
    return {"ok": True, "notice_id": "N-08-CD", "communication_ids": ids}


@operation(
    "notices.record_electronic_evidence",
    "POST",
    "/applications/{application_id}/electronic-delivery-evidence",
    summary="Record electronic delivery evidence for one recipient",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"party_id": "Id", "kind": "Code", "occurred_at": "Timestamp", "evidence": "Object"},
)
def record_delivery_evidence(call: Call) -> dict:
    """Record a sourced agreement, consumer consent, withdrawal, material change or delivery assessment.

    Each evidence object needs `reference`. A delivery also names `notice_id`, `form` and `retainable`.
    Consumer consent names `disclosures_at`, `hardware_statement_at`, `confirmation_at`, `notice_ids`, `form`,
    and true values for `affirmative`, `electronic_confirmation`, `access_demonstrated` and
    `required_statement_complete` and `hardware_statement_complete`. A renewed consent after a material change
    also needs `revised_withdrawal_rights` true. Timestamps include offsets. Evidence is an assertion for review.
    """
    app = _application(call)
    evidence_id = record_electronic_evidence(
        call.rt,
        app,
        call.body["party_id"],
        call.body["kind"],
        call.body["occurred_at"],
        call.body["evidence"],
        by=call.user["user_id"],
    )
    return {"evidence_id": evidence_id}


@operation(
    "notices.send",
    "POST",
    "/applications/{application_id}/notices/{notice_id}/send",
    summary="Send one notice and store the text as sent",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={
        "recipient_party_id": "Id",
        "method": "Code",
        "valuation_id": "Id?",
        "credit_request_id": "Id?",
        "joint_recipient_party_id": "Id?",
        "revision_reason": "Text?",
    },
)
def send_notice(call: Call) -> dict:
    """Result: `{"ok": true, "notice_id", "communication_ids"}`: the original first, then the copies (N-R2).
    Select an identified territory institution for N-11. All identified institutions receive it.
    For N-12 and N-13, select the consumer and the credit request. A score-free N-12 may name a second consumer
    at the same address. All other score notices go to one consumer. A retry with a valid send already on file
    returns the existing communication. N-13 refuses oral delivery. A missing basis needs review (403 `control`).
    N-04 and N-08-LE use `credit_request_id` for the selected loan. A revised N-08-LE needs `revision_reason`.
    Grouped disclosures need written delivery.
    N-06 and N-07 use `credit_request_id` and go out together when the escrow notice applies. Both need written
    delivery. Select the designated recipient for other notices. `valuation_id` is allowed for N-03
    only: the copy of that valuation is then recorded as delivered. 403 `control` for an electronic notice with no
    consent (N-R3) or a refused gate. 400 `bad_request` for another recipient or a notice that this operation does
    not send. 404 for an unknown application or notice. 422 `invalid_fact` for a method that is not known.
    409 `workflow` for N-08-LE or N-08-CD when AR-04 is not `covered`, and for N-04 when AR-09 is `not_required`.
    A missing or `indeterminate` determination does not stop the send."""
    application_id = _application(call)
    if call.path["notice_id"] == "N-20":
        raise ControlError("This fictional summary cannot be sent or used as disclosure evidence.", spec_ids=("N-20",))
    notice_id, kind = _kind(call)
    body = call.body
    if body.get("revision_reason") and notice_id != "N-08-LE":
        raise BadRequest("A revision reason is for a Loan Estimate only.")
    if body.get("joint_recipient_party_id") and notice_id not in SCORE_NOTICES:
        raise BadRequest("A joint recipient is for a score notice only.")
    if body.get("credit_request_id") and notice_id not in (*SCORE_NOTICES, "N-04", "N-06", "N-07", "N-08-LE"):
        raise BadRequest("A credit request is for an FCA, score, flood or Loan Estimate notice only.")
    if notice_id == "N-11":
        if body["recipient_party_id"] not in territory_recipients(call.rt, application_id):
            raise BadRequest("Select an FCS institution identified for this territory notice.")
    elif notice_id in SCORE_NOTICES:
        if body.get("valuation_id"):
            raise BadRequest("valuation_id is for N-03 only", {"valuation_id": "not allowed for this notice"})
        details = {
            "credit_request_id": body.get("credit_request_id"),
            "recipient_party_id": body["recipient_party_id"],
        }
        if notice_id == "N-12":
            details["joint_recipient_party_id"] = body.get("joint_recipient_party_id")
        elif body.get("joint_recipient_party_id"):
            raise BadRequest("N-13 must be separate for each consumer.")
        ids = kind.send(call.rt, application_id, by=call.user["user_id"], method=body["method"], **details)
        return {"ok": True, "notice_id": notice_id, "communication_ids": ids}
    else:
        designated = disclosures.recipients_of(call.rt, application_id)[0]
        if body["recipient_party_id"] != designated:
            raise BadRequest(
                f"The notice recipient of this application is {designated}.",
                {"recipient_party_id": "Select the notice recipient of the application."},
            )
    valuation_id = body.get("valuation_id")
    if valuation_id and notice_id != "N-03":
        raise BadRequest("valuation_id is for N-03 only", {"valuation_id": "not allowed for this notice"})
    # Before the data of the notice is built: a loan that is exempt often has no data for the notice.
    check_applies(call.rt, application_id, notice_id)
    by = call.user["user_id"]
    details = (
        {"credit_request_id": body.get("credit_request_id")} if notice_id in {"N-04", "N-06", "N-07", "N-08-LE"} else {}
    )
    if notice_id == "N-08-LE":
        details["revision_reason"] = body.get("revision_reason")
    ids = kind.send(call.rt, application_id, by=by, method=body["method"], **details)
    if valuation_id:
        disclosures.deliver_valuation_copy(call.rt, application_id, valuation_id, by=by, method=body["method"])
    return {"ok": True, "notice_id": notice_id, "communication_ids": ids}


def _communication(call: Call) -> Any:
    communication_id = call.path["communication_id"]
    row = call.rt.conn.execute(  # read model
        "SELECT * FROM communication WHERE communication_id = ?", (communication_id,)
    ).fetchone()
    if row is None:
        raise NotFound(f"there is no communication {communication_id}")
    return row


@operation(
    "notices.communication",
    "GET",
    "/communications/{communication_id}",
    summary="Show a stored communication exactly as it was sent",
)
def get_communication(call: Call) -> dict:
    """Result: `{"communication_id", "application_id", "notice_id", "template_version", "recipient_party_id",
    "is_copy", "method", "sent_at", "received_at", "receipt_basis", "e_consent_id", "content" (the text as sent),
    "content_sha256", "data_snapshot" (an object), "electronic_evidence" (linked evidence), "retention_class",
    "created_at", "created_by"}`. 404 for an
    unknown communication."""
    row = _communication(call)
    return {
        "communication_id": row["communication_id"],
        "application_id": row["application_id"],
        "notice_id": row["template_id"],
        "template_version": row["template_version"],
        "recipient_party_id": row["recipient_party_id"],
        "is_copy": bool(row["is_copy"]),
        "method": row["method"],
        "sent_at": row["sent_at"],
        "received_at": row["received_at"],
        "receipt_basis": row["receipt_basis"],
        "e_consent_id": row["e_consent_id"],
        "electronic_evidence": [
            {
                "evidence_id": item["evidence_id"],
                "kind": item["kind"],
                "occurred_at": item["occurred_at"],
                "evidence": json.loads(item["evidence"]),
                "recorded_at": item["recorded_at"],
                "recorded_by": item["recorded_by"],
            }
            for item in call.rt.conn.execute(
                "SELECT e.* FROM electronic_delivery_evidence e JOIN communication_electronic_evidence l "
                "ON l.evidence_id = e.evidence_id WHERE l.communication_id = ? ORDER BY e.evidence_id",
                (row["communication_id"],),
            ).fetchall()
        ],
        "content": row["content"],
        "content_sha256": row["content_sha256"],
        "data_snapshot": json.loads(row["data_snapshot"]),
        "retention_class": row["retention_class"],
        "created_at": row["created_at"],
        "created_by": row["created_by"],
    }


@operation(
    "notices.record_receipt",
    "POST",
    "/communications/{communication_id}/receipt",
    summary="Record that the recipient received a communication",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"received_on": "Date", "evidence": "Text?", "receipt_note": "Text?"},
)
def record_receipt(call: Call) -> dict:
    """Result: `{"ok": true, "communication_id", "received_at"}`. The time is noon in the institution zone: only
    the day counts. For a receipt on the current day, the time is not later than the clock.
    `evidence` gives the basis, `actual` (default) or `presumed`. Actual receipt requires a
    `receipt_note` that describes the evidence. The receipt records
    the event of the notice (and EV-11 for the original N-01), which starts the deadlines that wait for it.
    N-01 recipient copies can have a separate receipt that does not start the review clock. Other copies give
    400 `bad_request`. 403 `control` for an already recorded receipt. 404 for an unknown communication.
    422 `invalid_fact` for another basis."""
    row = _communication(call)
    if row["is_copy"] and row["template_id"] != "N-01":
        raise BadRequest("record the receipt of the original, not of a copy")
    basis = call.body.get("evidence") or "actual"
    note = (call.body.get("receipt_note") or "").strip()
    if row["received_at"] is None and basis == "actual" and not note:
        raise FactError("Describe the evidence of actual receipt.", field="receipt_note", spec_ids=("CAL-2",))
    received_at = datetime.combine(call.body["received_on"], time(12, 0), tzinfo=ZoneInfo(INSTITUTION_ZONE))
    if call.body["received_on"] == call.rt.clock.today():
        received_at = min(received_at, call.rt.clock.now().astimezone(ZoneInfo(INSTITUTION_ZONE)))
    record_communication_receipt(
        call.rt,
        row["communication_id"],
        received_at,
        basis,
        note=note,
        by=call.user["user_id"],
    )
    return {"ok": True, "communication_id": row["communication_id"], "received_at": received_at.isoformat()}
