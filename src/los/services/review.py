"""Credit review under 12 CFR Part 617 (specification Part II sections 6.1 and 7.2, requirement 079).

The applicant asks for a review of a denial in writing (DL-19). A timely request opens a committee task and
moves the application from `denied` to `under_review`. A late request is logged and changes nothing. The
committee meets (DL-20, DL-21), the applicant may ask for an independent evaluation (DL-22, DL-23), and the
committee decision (N-09) sends the application back to `denied` or to `underwriting`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import los.deadlines.conditions  # noqa: F401 - the imports register the deadline functions and the event types
import los.deadlines.engine  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
import los.deadlines.trid  # noqa: F401
from los.clock import INSTITUTION_ZONE
from los.db.connection import transaction
from los.deadlines.engine import _fca_decision_applies
from los.deadlines.fca_notice_evidence import (
    decision_notice_recipients,
    latest_actual_receipt,
    required_notice_recipients,
)
from los.deadlines.notice_clocks import review_window_end
from los.errors import ControlError, FactError, WorkflowError
from los.notices.content import committee_notice_data
from los.notices.render import _ranked_reasons
from los.notices.send import send_notice
from los.runtime import Runtime
from los.services.disclosures import recipients_of
from los.spec import implements
from los.workflow.events import Event, last_event, record_event, register_event_type
from los.workflow.states import status_of, transition
from los.workflow.tasks import close_task, open_task, tasks_of

REVIEW_REQUEST = "EV-13"
OUT_OF_TIME = "review_request_out_of_time"
COMMITTEE_MEETING = "committee_meeting_scheduled"
COMMITTEE_TASK = "committee_review"
EVALUATORS_REQUIRED = 3

register_event_type(OUT_OF_TIME, "A request for credit review came after the review window; no review starts")


@dataclass(frozen=True)
class ReviewRequest:
    """The result of `request_review`: was the request in time, and why."""

    timely: bool
    reason: str
    party_id: str


def _noon(day: date) -> datetime:
    return datetime.combine(day, time(12, 0), tzinfo=ZoneInfo(INSTITUTION_ZONE))


def _require_status(rt: Runtime, application_id: str, wanted: str, act: str) -> None:
    status = status_of(rt, application_id)
    if status != wanted:
        raise WorkflowError(f"The application is '{status}'. {act} needs the state '{wanted}'.")


@implements("079")
def request_review(
    rt: Runtime, application_id: str, received_on: date, *, by: str, party_id: str | None = None
) -> ReviewRequest:
    """Handle a written request for credit review that arrived on `received_on` (DL-19).

    In time: record EV-13, open the committee task and move `denied` to `under_review`. Out of time: record
    `review_request_out_of_time` and change nothing else. The application must be `denied` in both cases.
    """
    _require_status(rt, application_id, "denied", "A request for credit review")
    decision = last_event(rt, application_id, "EV-10")
    if not _fca_decision_applies(rt, application_id, decision):
        raise WorkflowError("The affected credit requests are outside FCA Subpart D review.", spec_ids=("079",))
    party_id = party_id or recipients_of(rt, application_id)[0]
    eligible = (
        decision_notice_recipients(rt, application_id, decision)
        if decision
        else required_notice_recipients(rt, application_id)
    )
    if party_id not in eligible:
        raise FactError("Select a primary applicant of the application.", spec_ids=("079",))
    decision_id = decision.payload.get("decision_id") if decision else None
    notice = latest_actual_receipt(rt, application_id, decision_id=decision_id, party_id=party_id)
    identity = {
        "party_id": party_id,
        "decision_id": decision_id,
        "communication_id": notice.payload.get("communication_id") if notice else None,
    }
    if notice and notice.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() <= received_on <= review_window_end(
        rt, notice
    ):
        with transaction(rt.conn):
            event = record_event(
                rt,
                application_id,
                REVIEW_REQUEST,
                by=by,
                occurred_at=_noon(received_on),
                payload={"received_on": received_on.isoformat(), **identity},
            )
            open_task(
                rt,
                application_id,
                COMMITTEE_TASK,
                "Schedule the credit review committee",
                spec_id="079",
                ref=str(event.event_id),
            )
            transition(
                rt, application_id, "under_review", by=by, occurred_at=event.occurred_at, reason="Review requested."
            )
        return ReviewRequest(True, "The request came inside the review window.", party_id)
    if notice is None:
        reason = "No receipt of the notice of action is on file, so no review window runs."
    else:
        end = review_window_end(rt, notice)
        reason = f"The request came on {received_on.isoformat()}, outside the review window ending {end.isoformat()}."
    record_event(
        rt,
        application_id,
        OUT_OF_TIME,
        by=by,
        occurred_at=_noon(received_on),
        payload={"received_on": received_on.isoformat(), "reason": reason, **identity},
    )
    return ReviewRequest(False, reason, party_id)


@implements("079")
def schedule_committee(
    rt: Runtime, application_id: str, meeting_date: date, *, by: str, applicant_waived_notice: bool = False
) -> Event:
    """Set the committee meeting (DL-20, DL-21). The date must leave the full notice period."""
    _require_status(rt, application_id, "under_review", "Scheduling the committee")
    today = rt.clock.today()
    found = rt.params.get("committee_meeting_notice_days", today)
    if found is None:
        raise ControlError("The parameter 'committee_meeting_notice_days' is not set.", spec_ids=("DL-20",))
    notice_days = int(found[0])
    if meeting_date < today + timedelta(days=notice_days):
        raise ControlError(
            f"The meeting on {meeting_date.isoformat()} leaves less than {notice_days} days of notice.",
            spec_ids=("DL-20",),
        )
    return record_event(
        rt,
        application_id,
        COMMITTEE_MEETING,
        by=by,
        payload={"meeting_date": meeting_date.isoformat(), "applicant_waived_notice": applicant_waived_notice},
    )


def record_committee_notice_sent(rt: Runtime, application_id: str, *, by: str) -> Event:
    """Record that the applicant was told when the committee meets (meets DL-20)."""
    return record_event(rt, application_id, "committee_notice_sent", by=by)


@implements("079")
def request_independent_evaluation(rt: Runtime, application_id: str, *, by: str) -> Event:
    """Record that the applicant asked for an independent collateral evaluation (starts DL-22)."""
    _require_status(rt, application_id, "under_review", "An independent evaluation")
    return record_event(rt, application_id, "independent_evaluation_requested", by=by)


@implements("079")
def evaluator_list_sent(rt: Runtime, application_id: str, evaluators: Sequence[str], *, by: str) -> Event:
    """Record that the list of three approved evaluators went to the applicant (meets DL-22, starts DL-23)."""
    names = [name.strip() for name in evaluators if name and name.strip()]
    if len(set(names)) != EVALUATORS_REQUIRED or len(names) != EVALUATORS_REQUIRED:
        raise FactError(f"The list needs exactly {EVALUATORS_REQUIRED} different approved evaluators.")
    return record_event(rt, application_id, "evaluator_list_provided", by=by, payload={"evaluators": names})


@implements("079")
def evaluator_engaged(rt: Runtime, application_id: str, evaluator: str, *, by: str) -> Event:
    """Record that the applicant engaged an evaluator from the list (meets DL-23)."""
    if not evaluator.strip():
        raise FactError("Name the evaluator.")
    listed = last_event(rt, application_id, "evaluator_list_provided")
    if listed is None:
        raise WorkflowError("No list of evaluators was given to the applicant.")
    if evaluator not in listed.payload.get("evaluators", []):
        raise FactError(f"'{evaluator}' is not on the list that the applicant received.")
    return record_event(rt, application_id, "evaluator_engaged", by=by, payload={"evaluator": evaluator})


@implements("079")
def committee_decision(
    rt: Runtime,
    application_id: str,
    upheld: bool,
    reasons: Sequence[str],
    *,
    by: str,
    method: str = "us_mail",
    sent_at: datetime | None = None,
) -> list[str]:
    """Record the committee decision, send N-09, and move the application. Return the communication IDs.

    Upheld: the application goes back to `denied`. The decision needs one or more `DenialReason` codes. Reversed:
    the application goes to `underwriting`. In both cases the first `action_taken` stays (WF-2).
    """
    _require_status(rt, application_id, "under_review", "A committee decision")
    ranked = _ranked_reasons(rt, list(reasons)) if reasons else []
    if upheld and not ranked:
        raise FactError("An upheld denial needs one or more reasons (N-09).")
    for row in rt.conn.execute("SELECT id FROM credit_decision WHERE application_id = ?", (application_id,)):
        deciders = rt.store.get("credit_decision", row["id"], "decided_by")
        if deciders and by in deciders.value:
            raise ControlError("A decision maker of the reviewed loan cannot decide its review.", spec_ids=("079",))
    with transaction(rt.conn):
        event = record_event(
            rt,
            application_id,
            "committee_decision_made",
            by=by,
            occurred_at=sent_at,
            payload={"upheld": upheld, "reasons": ranked if upheld else [], "decided_by": [by]},
        )
        ids = send_notice(
            rt,
            application_id,
            "N-09",
            recipient_party_ids=recipients_of(rt, application_id),
            method=method,
            by=by,
            data=committee_notice_data(rt, event),
            sent_at=sent_at,
        )
        for task in tasks_of(rt, application_id):
            if task.kind == COMMITTEE_TASK:
                close_task(rt, task.task_id, by=by)
        transition(
            rt,
            application_id,
            "denied" if upheld else "underwriting",
            by=by,
            reason="Committee upheld the denial." if upheld else "Committee reversed the denial.",
        )
    return ids
