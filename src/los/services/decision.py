"""After the decision: send the notice of action, record its receipt, and follow the applicant's answer.

Specification Part II sections 6.1 (WF-2, WF-3), 7.2 (DL-08 to DL-12, DL-18) and 8 (N-01), requirements 061 and 094.
`decide` is `record_decision` under a service name. The other functions send N-01 (after the gate G-04 for an
adverse action), record the receipt that starts the review window (DL-19), and move the application when the
applicant accepts or refuses a counteroffer or a commitment.
"""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

import los.deadlines.conditions  # noqa: F401 - the imports register the deadline functions and the event types
import los.deadlines.engine  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
import los.deadlines.trid  # noqa: F401
from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.errors import ControlError, FactError, WorkflowError
from los.notices.render import ADVERSE_DECISIONS, notice_of_action_data
from los.notices.send import send_notice
from los.runtime import Runtime
from los.services.disclosures import recipients_of, record_receipt_of_notice
from los.spec import implements
from los.workflow import decision as workflow_decision
from los.workflow.events import Event, record_event
from los.workflow.gates import check
from los.workflow.states import status_of, transition
from los.workflow.terms import record_terms

NOTICE_OF_ACTION = "N-01"
COUNTEROFFER = "counteroffer"
COUNTEROFFER_NOTIFIED = "counteroffer_notified"
COUNTEROFFER_ACCEPTED = "counteroffer_accepted"


def decide(rt: Runtime, application_id: str, decision: str, *, by: str, **details: Any) -> str:
    """Record the credit decision and return its ID. `details` are the arguments of `record_decision`."""
    return workflow_decision.record_decision(rt, application_id, decision, by=by, **details)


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
    data = notice_of_action_data(rt, application_id, decision_id)
    with transaction(rt.conn):
        ids = send_notice(
            rt,
            application_id,
            NOTICE_OF_ACTION,
            recipient_party_ids=recipients_of(rt, application_id),
            method=method,
            by=by,
            data=data,
            sent_at=sent_at,
        )
        if decision is not None and decision.value == COUNTEROFFER:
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
    rows = rt.conn.execute("SELECT id FROM credit_decision WHERE application_id = ? ORDER BY id", (application_id,))
    found = []
    for row in rows.fetchall():
        decision = rt.store.get("credit_decision", row["id"], "decision")
        if decision is not None and decision.value == COUNTEROFFER:
            decided = rt.store.get("credit_decision", row["id"], "decided_at")
            found.append((str(decided.value) if decided else "", row["id"]))
    if not found:
        raise WorkflowError("The application has no counteroffer decision.")
    decision_id = max(found)[1]
    terms = rt.store.get("credit_decision", decision_id, "counteroffer_terms")
    return decision_id, dict(terms.value) if terms is not None else {}


@implements("063")
def accept_counteroffer(rt: Runtime, application_id: str, *, by: str, accepted_at: datetime | None = None) -> Event:
    """The applicant accepted the counteroffer. Record the approved terms, `counteroffer_accepted` (stops DL-10).

    The terms are the facts of each credit request with the counteroffer terms on top. The application then
    moves to `approved`. A state other than `counter_offered` raises `WorkflowError`.
    """
    decision_id, offered = _counteroffer(rt, application_id)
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
            occurred_at=accepted_at,
            payload={"decision_id": decision_id},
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
