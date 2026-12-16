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
from los.workflow.events import Event, events_of, last_event, record_event, register_event_type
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
    from los.deadlines.engine import checked_trid_clock

    legal_days = checked_trid_clock(rt, "DL-20", meeting_date, int(found[0]))
    if legal_days is None:
        raise ControlError("The dated committee notice clock needs review.", spec_ids=("DL-20",))
    notice_days = max(int(found[0]), legal_days)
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


register_event_type("committee_meeting_held", "Documented actual committee meeting")


def record_committee_meeting(
    rt: Runtime, application_id: str, meeting_date: date, document_id: str, *, by: str
) -> Event:
    """Record an actual meeting, linked to the scheduled review and its source."""
    from los.services.facts import _escrow_document

    _require_status(rt, application_id, "under_review", "Recording the committee meeting")
    with transaction(rt.conn):
        schedule = last_event(rt, application_id, COMMITTEE_MEETING)
        request = last_event(rt, application_id, REVIEW_REQUEST)
        if schedule is None or request is None or schedule.event_id <= request.event_id:
            raise WorkflowError("A scheduled committee for this review is required.")
        scheduled_day = schedule.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        request_day = request.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
        if not max(scheduled_day, request_day) <= meeting_date <= rt.clock.today():
            raise FactError(
                "The actual meeting date must follow the request and scheduling and cannot be in the future."
            )
        if any(
            e.payload.get("schedule_event_id") == schedule.event_id
            for e in events_of(rt, application_id, "committee_meeting_held")
        ):
            raise ControlError("The meeting evidence is already recorded.", spec_ids=("DL-21",))
        document = _escrow_document(rt, application_id, document_id, rt.clock.now())
        return record_event(
            rt,
            application_id,
            "committee_meeting_held",
            by=by,
            evidence=[document_id],
            payload={
                "schedule_event_id": schedule.event_id,
                "meeting_date": meeting_date.isoformat(),
                "document": document,
            },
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
    """Record the list of three evaluators sent to the applicant (meets DL-22)."""
    names = [name.strip() for name in evaluators if name and name.strip()]
    if len(set(names)) != EVALUATORS_REQUIRED or len(names) != EVALUATORS_REQUIRED:
        raise FactError(f"The list needs exactly {EVALUATORS_REQUIRED} different approved evaluators.")
    return record_event(rt, application_id, "evaluator_list_provided", by=by, payload={"evaluators": names})


@implements("079")
def evaluator_engaged(rt: Runtime, application_id: str, evaluator: str, *, by: str) -> Event:
    """Record evaluator selection; receipt and a written contract govern DL-23."""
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
        meeting = last_event(rt, application_id, COMMITTEE_MEETING)
        request = last_event(rt, application_id, REVIEW_REQUEST)
        if meeting and request and meeting.event_id > request.event_id:
            from los.deadlines.notice_clocks import actual_committee_meeting

            actual = actual_committee_meeting(rt, application_id, meeting)
            if actual is None and any(
                event.payload.get("schedule_event_id") == meeting.event_id
                for event in events_of(rt, application_id, "committee_meeting_held")
            ):
                raise ControlError("The committee meeting evidence needs review.", spec_ids=("DL-21",))
            if actual is not None or meeting.occurred_at >= request.occurred_at:
                meeting_date = actual or date.fromisoformat(meeting.payload["meeting_date"])
                decision_date = (sent_at or rt.clock.now()).astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
                if decision_date < meeting_date:
                    raise ControlError(
                        "A committee decision cannot be before the committee meeting.", spec_ids=("DL-21",)
                    )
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


# Evidence of these acts is kept separately from selection and notice dispatch.
for _event_type, _description in (
    ("statement_of_reasons_requested", "Applicant requested specific reasons"),
    ("statement_of_reasons_delivered", "Specific reasons were delivered"),
    ("evaluator_list_received", "Applicant received the evaluator list"),
    ("evaluation_contract_entered", "Applicant entered a written evaluation contract"),
):
    register_event_type(_event_type, _description)


def _review_event(rt: Runtime, application_id: str, event_id: int, event_type: str) -> Event:
    from los.workflow.events import events_of

    event = next((e for e in events_of(rt, application_id, event_type) if e.event_id == event_id), None)
    if event is None:
        raise FactError("The referenced event does not belong to this application or has the wrong type.")
    return event


def _review_day(rt: Runtime, day: date, prior: Event) -> None:
    if day > rt.clock.today() or day < prior.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date():
        raise FactError("The date must follow the referenced act and cannot be in the future.")


def _review_reference(reference: str) -> str:
    if not isinstance(reference, str) or not reference.strip():
        raise FactError("A source evidence reference is required.")
    return reference.strip()


def _review_record(rt: Runtime, application_id: str, kind: str, day: date, payload: dict, *, by: str) -> Event:
    from los.workflow.events import events_of

    with transaction(rt.conn):
        for event in events_of(rt, application_id, kind):
            if event.payload == payload and event.occurred_at.date() == day:
                return event
        return record_event(rt, application_id, kind, by=by, occurred_at=_noon(day), payload=payload)


def _review_deadline(rt: Runtime, application_id: str, deadline_id: int, rule: str) -> tuple[dict, Event]:
    row = rt.conn.execute(
        "SELECT * FROM deadline WHERE deadline_id = ? AND application_id = ? AND deadline_rule_id = ? AND class = 'M'",
        (deadline_id, application_id, rule),
    ).fetchone()
    if row is None or row["status"] not in ("open", "missed", "met"):
        raise FactError("Select the matching legal deadline for this application.")
    kind = "statement_of_reasons_requested" if rule == "DL-11" else "evaluator_list_received"
    trigger = _review_event(rt, application_id, row["trigger_event_id"], kind)
    if trigger.payload.get("party_id") != row["subject_id"]:
        raise FactError("The deadline has no matching applicant evidence.")
    return dict(row), trigger


def reasons_requested(
    rt: Runtime,
    application_id: str,
    notice_event_id: int,
    party_id: str,
    requested_on: date,
    evidence_reference: str,
    *,
    by: str,
) -> Event:
    from los.deadlines.fca_notice_evidence import written_notice_sends

    notice = _review_event(rt, application_id, notice_event_id, "EV-11")
    decision_id = notice.payload.get("decision_id")
    if (
        not isinstance(decision_id, str)
        or written_notice_sends(rt, application_id, decision_id).get(party_id) != notice
    ):
        raise FactError("Select the applicant's actual notice of action.")
    _review_day(rt, requested_on, notice)
    if requested_on > notice.occurred_at.astimezone(ZoneInfo(INSTITUTION_ZONE)).date() + timedelta(days=60):
        raise FactError("The request came more than 60 days after notification.")
    return _review_record(
        rt,
        application_id,
        "statement_of_reasons_requested",
        requested_on,
        {
            "notice_event_id": notice_event_id,
            "party_id": party_id,
            "subject_id": party_id,
            "evidence_reference": _review_reference(evidence_reference),
        },
        by=by,
    )


def reasons_delivered(
    rt: Runtime, application_id: str, deadline_id: int, delivered_on: date, evidence_reference: str, *, by: str
) -> Event:
    row, trigger = _review_deadline(rt, application_id, deadline_id, "DL-11")
    _review_day(rt, delivered_on, trigger)
    payload = {
        "deadline_id": deadline_id,
        "deadline_rule_id": "DL-11",
        "trigger_event_id": trigger.event_id,
        "subject_id": row["subject_id"],
        "party_id": row["subject_id"],
        "notice_event_id": trigger.payload["notice_event_id"],
        "evidence_reference": _review_reference(evidence_reference),
    }
    return _review_record(rt, application_id, "statement_of_reasons_delivered", delivered_on, payload, by=by)


def evaluator_list_scope(rt: Runtime, application_id: str, sent: Event) -> tuple[Event, Event] | None:
    """Find the review applicant and evaluation request that preceded this particular sent list."""
    from los.workflow.events import events_of

    if sent.application_id != application_id or sent.event_type != "evaluator_list_provided":
        return None
    reviews = [
        e
        for e in events_of(rt, application_id, REVIEW_REQUEST)
        if e.event_id < sent.event_id and e.occurred_at <= sent.occurred_at
    ]
    if not reviews or not isinstance(reviews[-1].payload.get("party_id"), str):
        return None
    review = reviews[-1]
    requests = [
        e
        for e in events_of(rt, application_id, "independent_evaluation_requested")
        if review.event_id < e.event_id < sent.event_id and review.occurred_at <= e.occurred_at <= sent.occurred_at
    ]
    if not requests:
        return None
    return review, requests[-1]


def evaluator_list_received(
    rt: Runtime,
    application_id: str,
    list_event_id: int,
    party_id: str,
    received_on: date,
    evidence_reference: str,
    *,
    by: str,
) -> Event:
    sent = _review_event(rt, application_id, list_event_id, "evaluator_list_provided")
    scope = evaluator_list_scope(rt, application_id, sent)
    if scope is None or scope[0].payload.get("party_id") != party_id:
        raise FactError("The list must belong to the applicant's independent evaluation request.")
    review, request = scope
    _review_day(rt, received_on, sent)
    return _review_record(
        rt,
        application_id,
        "evaluator_list_received",
        received_on,
        {
            "list_event_id": list_event_id,
            "evaluation_request_event_id": request.event_id,
            "review_request_event_id": review.event_id,
            "party_id": party_id,
            "subject_id": party_id,
            "evidence_reference": _review_reference(evidence_reference),
        },
        by=by,
    )


def evaluation_contract_entered(
    rt: Runtime,
    application_id: str,
    deadline_id: int,
    evaluator: str,
    entered_on: date,
    contract_reference: str,
    lender_standards_attested: bool,
    *,
    by: str,
) -> Event:
    row, receipt = _review_deadline(rt, application_id, deadline_id, "DL-23")
    sent = _review_event(rt, application_id, receipt.payload.get("list_event_id"), "evaluator_list_provided")
    if evaluator not in sent.payload.get("evaluators", []) or lender_standards_attested is not True:
        raise FactError("Select an evaluator on the received list and attest to lender standards.")
    _review_day(rt, entered_on, receipt)
    payload = {
        "deadline_id": deadline_id,
        "deadline_rule_id": "DL-23",
        "trigger_event_id": receipt.event_id,
        "subject_id": row["subject_id"],
        "party_id": row["subject_id"],
        "list_event_id": sent.event_id,
        "evaluator": evaluator,
        "contract_reference": _review_reference(contract_reference),
        "lender_standards_attested": True,
    }
    return _review_record(rt, application_id, "evaluation_contract_entered", entered_on, payload, by=by)
