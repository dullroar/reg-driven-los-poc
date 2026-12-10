"""After the decision: send the notice of action, record its receipt, and follow the applicant's answer.

Specification Part II sections 6.1 (WF-2, WF-3), 7.2 (DL-08 to DL-12, DL-18) and 8 (N-01), requirements 061 and 094.
`decide` is `record_decision` under a service name. The other functions send N-01 (after the gate G-04 for an
adverse action), record the receipt that starts the review window (DL-19), and move the application when the
applicant accepts or refuses a counteroffer or a commitment.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

import los.deadlines.conditions  # noqa: F401 - the imports register the deadline functions and the event types
import los.deadlines.engine  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
import los.deadlines.trid  # noqa: F401
from los.clock import INSTITUTION_ZONE
from los.controls import DUTY_PAIRS, record_compensating_control
from los.db.connection import transaction
from los.errors import ControlError, FactError, WorkflowError
from los.notices.render import ADVERSE_DECISIONS, notice_of_action_data
from los.notices.send import send_notice
from los.runtime import Runtime
from los.services import scorecard, underwriting
from los.services.disclosures import recipients_of, record_receipt_of_notice
from los.spec import implements
from los.types import money, new_id
from los.workflow import decision as workflow_decision
from los.workflow.events import Event, last_event, record_event
from los.workflow.gates import check
from los.workflow.states import status_of, transition
from los.workflow.terms import record_terms

NOTICE_OF_ACTION = "N-01"
SCORED = "scored"
JUDGMENTAL = "judgmental"
COUNTEROFFER_NOTIFIED = "counteroffer_notified"
COUNTEROFFER_ACCEPTED = "counteroffer_accepted"


@implements("023", "173")
def _follow_scorecard(rt: Runtime, application_id: str, decision: str, details: dict[str, Any]) -> None:
    """Refuse a `scored` decision that the scorecard does not support. Add its reports and its denial reasons.

    The decision is `approve` or `deny` and equal to the recommendation. A larger amount in the terms of the call
    counts against the scorecard limit. A scored denial gives only reasons of the score.
    """
    amounts: dict[str, Any] = {}
    for key in ("approved_terms", "counteroffer_terms"):
        for credit_request_id, terms in (details.get(key) or {}).items():
            if isinstance(terms, dict) and "amount" in terms:
                amount = money(terms["amount"])
                amounts[credit_request_id] = max(amount, amounts.get(credit_request_id, amount))
    found = scorecard.evaluate(rt, application_id, amounts=amounts)
    result = found.recommendation.result
    expected = {scorecard.APPROVE: "approve", scorecard.DECLINE: "deny"}.get(result)
    if decision != expected:
        raise FactError(
            f"The decision '{decision}' can not be scored. The scorecard gives '{result}': "
            f"{found.recommendation.reason} Record a judgmental decision.",
            field="decision_basis",
        )
    if decision == "deny":
        given = list(details.get("adverse_reasons") or ())
        other = [code for code in given if code not in found.denial_reasons]
        if not found.denial_reasons or other:
            raise FactError(
                "A scored denial gives the reasons of the score only. "
                f"The score gives: {', '.join(found.denial_reasons) or 'no reason'}. "
                f"The call also gives: {', '.join(map(str, other)) or 'nothing'}.",
                field="reasons",
            )
        details["adverse_reasons"] = given or list(found.denial_reasons)
    read = [borrower.credit_report_id for borrower in found.borrowers]
    named = list(details.get("credit_report_ids") or ())
    details["credit_report_ids"] = [*named, *(report_id for report_id in read if report_id not in named)]
    declared = dict(details.get("credit_score_ids_by_report") or {})
    for borrower in found.borrowers:
        report_id, score_id = borrower.credit_report_id, borrower.credit_score_id
        if report_id is not None and score_id is not None:
            declared[report_id] = list(dict.fromkeys([*declared.get(report_id, []), score_id]))
    details["credit_score_ids_by_report"] = declared


# -- the credit narrative -----------------------------------------------------------------------------

# The states that come before a credit decision.
BEFORE_DECISION = ("inquiry", "received", "incomplete", "complete", "underwriting")


def narrative(rt: Runtime, application_id: str) -> str | None:
    """The credit narrative on file before the decision, or `None`."""
    found = rt.store.get("application", application_id, "credit_narrative")
    return None if found is None else found.value


@implements("042")
def record_narrative(rt: Runtime, application_id: str, text: str, *, by: str) -> None:
    """Write or change the credit narrative before the decision. The history stays.

    The dedicated operation records the authenticated analyst as the author.
    The generic fact operation does not write this field.
    """
    if not text.strip():
        raise FactError("The credit narrative has no text.", field="credit_narrative")
    status = status_of(rt, application_id)
    if status not in BEFORE_DECISION:
        raise WorkflowError(f"The application is '{status}'. The narrative changes only before the decision.")
    rt.store.set(
        "application",
        application_id,
        "credit_narrative",
        text.strip(),
        source="staff_observed",
        collected_by=by,
        change_reason="credit narrative changed",
    )


def decide(rt: Runtime, application_id: str, decision: str, *, by: str, **details: Any) -> str:
    """Record the credit decision and return its ID. `details` are the arguments of `record_decision`.

    `credit_report_ids` in `details` are the credit reports that the decision used.

    The standard results on file (`underwriting.record_standards`) are used when the call gives no `standards`.
    For an offer of credit, the exceptions on file for a standard that is not met are added to the exceptions of
    the call. The user `by` approves them (CD-1). A denial approves no exception on file (specification 7.3).

    `decision_basis` is `scored` or `judgmental` (the default). A `scored` decision is checked against the
    scorecard. The decision keeps the `credit_narrative` of the call, or else the narrative on file.
    """
    basis = details.get("decision_basis") or JUDGMENTAL
    if basis not in (SCORED, JUDGMENTAL):
        raise FactError(f"The decision basis is '{SCORED}' or '{JUDGMENTAL}'.", field="decision_basis")
    details["decision_basis"] = basis
    if basis == SCORED:
        _follow_scorecard(rt, application_id, decision, details)
    explicit_narrative = (details.get("credit_narrative") or "").strip()
    if explicit_narrative:
        details["credit_narrative"] = explicit_narrative
        details["narrative_author"] = by
        details["narrative_source"] = "staff_observed"
    else:
        draft = rt.store.get("application", application_id, "credit_narrative")
        details["credit_narrative"] = draft.value if draft else None
        if draft:
            details["narrative_author"] = draft.collected_by
            details["narrative_source"] = draft.source
    on_file = underwriting.get(rt, application_id)
    standards = [dict(s) for s in details.get("standards") or on_file["standards"]]
    details["standards"] = standards
    not_met = {s["standard"] for s in standards if s.get("met") is False and decision != "deny"}
    filed = [{**e, "approved_by": by} for e in on_file["exceptions"] if e["standard"] in not_met]
    details["exceptions"] = [*filed, *(details.get("exceptions") or ())]
    return workflow_decision.record_decision(rt, application_id, decision, by=by, **details)


# -- the review of the reasons (G-04) and the compensating control (IC-2) ------------------------------

REQUEST = "compensating_control_request"
SOURCE = "staff_observed"


@implements("G-04", "023")
def confirm_reasons(rt: Runtime, decision_id: str, *, by: str) -> None:
    """Record that the user `by` confirmed the adverse reasons against the file. Gate G-04 reads this.

    The user who made the decision can not confirm. A decision with no ranked reasons has nothing to confirm.
    """
    if rt.conn.execute("SELECT 1 FROM credit_decision WHERE id = ?", (decision_id,)).fetchone() is None:
        raise FactError(f"The decision '{decision_id}' does not exist.")
    if not by:
        raise ControlError("Say who confirms the reasons (by).", spec_ids=("G-04",))
    deciders = rt.store.get("credit_decision", decision_id, "decided_by")
    if by in (deciders.value if deciders is not None else []):
        raise ControlError("The user who made the decision can not confirm its reasons.", spec_ids=("G-04", "023"))
    reasons = rt.store.get("credit_decision", decision_id, "adverse_reasons")
    if reasons is None or not reasons.value:
        raise ControlError("The decision has no ranked reasons to confirm.", spec_ids=("G-04", "022"))
    rt.store.set(
        "credit_decision",
        decision_id,
        "reasons_reviewed_by",
        [by],
        source=SOURCE,
        collected_by=by,
        change_reason="reasons confirmed again",
    )


@implements("IC-2", "200")
def request_compensating_control(
    rt: Runtime,
    application_id: str,
    pair: str,
    *,
    reason: str,
    first_users: Iterable[str],
    second_user: str,
    by: str,
) -> str:
    """Ask for a compensating control. Return the request ID. The status is `pending` until another user approves."""
    if pair not in DUTY_PAIRS:
        raise ControlError(f"The duty pair '{pair}' is not known. The pairs are: {', '.join(DUTY_PAIRS)}.")
    if not reason.strip():
        raise ControlError("A compensating control needs a reason.", spec_ids=("IC-2",))
    if not by or not second_user:
        raise ControlError("Say who asks and who did the second duty.", spec_ids=("IC-2",))
    if rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise ControlError(f"The application '{application_id}' does not exist.")
    request_id = new_id()
    values = {
        "duty_pair": pair,
        "reason": reason.strip(),
        "first_users": sorted(set(first_users)),
        "second_user": second_user,
        "requested_by": by,
        "status": "pending",
    }
    with transaction(rt.conn):
        rt.conn.execute(
            f"INSERT INTO {REQUEST} (id, application_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            (request_id, application_id, rt.clock.now().isoformat(), by),
        )
        for attribute, value in values.items():
            rt.store.set(REQUEST, request_id, attribute, value, source=SOURCE, collected_by=by)
    return request_id


@implements("IC-2", "200")
def approve_compensating_control(rt: Runtime, request_id: str, *, by: str) -> str:
    """Approve a request. Return the control ID.

    The approver is not the requester and not one of the two users of the pair. A request is approved once.
    """
    row = rt.conn.execute(f"SELECT application_id FROM {REQUEST} WHERE id = ?", (request_id,)).fetchone()
    if row is None:
        raise ControlError(f"The compensating control request '{request_id}' does not exist.", spec_ids=("IC-2",))
    facts = rt.store.current(REQUEST, request_id)
    if facts["status"].value != "pending":
        raise ControlError("The request is not pending.", spec_ids=("IC-2",))
    first_users = list(facts["first_users"].value)
    second_user = facts["second_user"].value
    if by == facts["requested_by"].value or by == second_user or by in first_users:
        raise ControlError(
            "The approver must be another user than the requester and the two users of the pair.",
            spec_ids=("IC-2", "200"),
        )
    with transaction(rt.conn):
        control_id = record_compensating_control(
            rt,
            row["application_id"],
            facts["duty_pair"].value,
            reason=facts["reason"].value,
            approved_by=by,
            first_users=first_users,
            second_user=second_user,
        )
        rt.store.set(
            REQUEST,
            request_id,
            "status",
            "approved",
            source=SOURCE,
            collected_by=by,
            change_reason="approved by another user",
        )
        rt.store.set(REQUEST, request_id, "control_id", control_id, source=SOURCE, collected_by=by)
    return control_id


@implements("061", "094")
def send_notice_of_action(
    rt: Runtime, application_id: str, decision_id: str, *, by: str, method: str, sent_at: datetime | None = None
) -> list[str]:
    """Send N-01 for a decision. Return the communication IDs: the original first, then the copies.

    An adverse action (reduced approval, counteroffer, denial) passes the gate G-04 first. The designated
    recipient gets the original and the other primary applicants get copies (N-R2). A counteroffer also
    records `counteroffer_notified`, which starts DL-10.
    """
    row = rt.conn.execute("SELECT application_id FROM credit_decision WHERE id = ?", (decision_id,)).fetchone()
    if row is None or row["application_id"] != application_id:
        raise FactError(f"The decision '{decision_id}' does not belong to the application '{application_id}'.")
    decision = rt.store.get("credit_decision", decision_id, "decision")
    adverse = decision is not None and decision.value in ADVERSE_DECISIONS
    if adverse:
        gate = check(rt, "G-04", application_id, decision_id=decision_id)
        if not gate.passed:
            text = "; ".join(blocker.text for blocker in gate.blockers)
            raise ControlError(f"The gate G-04 blocks the notice of action: {text}", spec_ids=("G-04", "022", "023"))
    recipients = recipients_of(rt, application_id)
    data_by_recipient = {
        recipient: notice_of_action_data(rt, application_id, decision_id, recipient_party_id=recipient)
        for recipient in recipients
    }
    with transaction(rt.conn):
        ids = send_notice(
            rt,
            application_id,
            NOTICE_OF_ACTION,
            recipient_party_ids=recipients,
            method=method,
            by=by,
            data=data_by_recipient[recipients[0]],
            data_by_recipient=data_by_recipient,
            sent_at=sent_at,
            event_details={"decision": decision.value, "decision_id": decision_id} if decision else None,
        )
        if rt.store.get("credit_decision", decision_id, "counteroffer_terms") is not None:
            record_event(
                rt,
                application_id,
                COUNTEROFFER_NOTIFIED,
                by=by,
                occurred_at=sent_at,
                payload={"decision_id": decision_id, "communication_ids": ids},
            )
    return ids


@implements("061")
def record_notice_receipt(
    rt: Runtime, application_id: str, received_on: date, *, by: str, basis: str = "actual"
) -> str:
    """Record the day that the applicant received N-01. This records EV-11 with `received_at` (DL-19 starts here).

    The time is noon in the institution zone: only the day counts. Return the communication ID.
    """
    received_at = datetime.combine(received_on, time(12, 0), tzinfo=ZoneInfo(INSTITUTION_ZONE))
    return record_receipt_of_notice(rt, application_id, NOTICE_OF_ACTION, received_at, by=by, basis=basis)


# -- the applicant's answer -------------------------------------------------------------------------


def _counteroffer(rt: Runtime, application_id: str) -> tuple[str, dict[str, Any]]:
    """The latest counteroffer decision of the application: `(decision_id, terms by credit request)`."""
    status = status_of(rt, application_id)
    if status != "counter_offered":
        raise WorkflowError(f"The application is '{status}'. It has no open counteroffer.")
    event = last_event(rt, application_id, "EV-10")
    if event is None or event.payload.get("state") != "counter_offered" or not event.payload.get("decision_id"):
        raise WorkflowError("The application has no counteroffer decision.")
    decision_id = event.payload["decision_id"]
    terms = rt.store.get("credit_decision", decision_id, "counteroffer_terms")
    return decision_id, dict(terms.value) if terms is not None else {}


@implements("063")
def accept_counteroffer(rt: Runtime, application_id: str, *, by: str, accepted_at: datetime | None = None) -> Event:
    """The applicant accepted the counteroffer. Record the approved terms, `counteroffer_accepted` (stops DL-10).

    The terms are the facts of each credit request with the counteroffer terms on top. The application then
    moves to `approved`. A state other than `counter_offered` raises `WorkflowError`.
    """
    decision_id, offered = _counteroffer(rt, application_id)
    when = accepted_at if accepted_at is not None else rt.clock.now()
    if when.tzinfo is None or when.utcoffset() is None:
        raise FactError("The counteroffer acceptance time needs a UTC offset.")
    expires = rt.store.get("credit_decision", decision_id, "counteroffer_expires_at")
    if expires is None or when.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() > expires.value:
        raise WorkflowError("The counteroffer has expired or has no expiry date.")
    request_ids = [
        row["id"]
        for row in rt.conn.execute(
            "SELECT id FROM credit_request WHERE application_id = ? ORDER BY id", (application_id,)
        ).fetchall()
    ]
    # The same helpers that `record_decision` uses, so that an accepted counteroffer and an approval agree.
    terms_of = workflow_decision._approved_terms(rt, request_ids, offered)
    with transaction(rt.conn):
        for credit_request_id, terms in terms_of.items():
            record_terms(rt, credit_request_id, "approved", terms, by=by)
            rt.store.set(
                "credit_request",
                credit_request_id,
                "approved_amount",
                terms["amount"],
                source=workflow_decision.DECISION_SOURCE,
                collected_by=by,
                change_reason=f"counteroffer of the credit decision {decision_id} accepted",
            )
        event = record_event(
            rt,
            application_id,
            COUNTEROFFER_ACCEPTED,
            by=by,
            occurred_at=when,
            payload={"decision_id": decision_id, "approved_request_ids": sorted(terms_of)},
        )
        transition(
            rt, application_id, "approved", by=by, occurred_at=event.occurred_at, reason="Counteroffer accepted."
        )
    return event


def reject_counteroffer(rt: Runtime, application_id: str, *, by: str) -> Event:
    """The applicant refused the counteroffer. The application goes to `denied`; DL-10 follows from the offer."""
    _counteroffer(rt, application_id)
    return transition(rt, application_id, "denied", by=by, reason="Counteroffer refused.")


def accept_commitment(rt: Runtime, application_id: str, *, by: str) -> Event:
    """The applicant accepted the commitment. The application goes from `approved` to `closing_prep`."""
    return transition(rt, application_id, "closing_prep", by=by, reason="Commitment accepted.")


def commitment_not_accepted(rt: Runtime, application_id: str, *, by: str) -> Event:
    """The applicant did not accept the commitment in time. The application goes to `approved_not_accepted`."""
    return transition(rt, application_id, "approved_not_accepted", by=by, reason="Commitment not accepted.")
