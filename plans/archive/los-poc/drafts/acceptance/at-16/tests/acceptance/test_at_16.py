"""Acceptance test AT-16: the window for a written request for credit review (DL-19, requirement 079).

Specification Part II section 11, AT-16:

- Given: "Denial notice received by applicant 2027-04-05"
- When: "Written review request arrives 2027-05-05"
- Then: "Timely. On 2027-05-06: out of time; logged; no committee task"

The scenario is `data/seed/s07-denied-review/`: the application `s07-app` is denied. The seed holds no event,
so each test records the receipt of the notice of action (EV-11 with `received_at`), as the README of the
scenario says. The request goes through `los.services.review.request_review`, the service that the operations call.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import deadlines_of
from los.services.review import COMMITTEE_TASK, OUT_OF_TIME, request_review
from los.workflow.events import events_of, record_event
from los.workflow.states import status_of
from los.workflow.tasks import tasks_of

pytestmark = pytest.mark.spec("AT-16")

APPLICATION = "s07-app"
OFFICER = "u-officer"
NOTICE_RECEIVED = "EV-11"
REVIEW_REQUEST = "EV-13"
ZONE = ZoneInfo(INSTITUTION_ZONE)


def _noon(day: date) -> datetime:
    """Noon of a day in the institution zone. Only the day counts for the review window."""
    return datetime(day.year, day.month, day.day, 12, 0, tzinfo=ZONE)


def _receive_denial_notice(rt) -> None:
    """Given: the applicant receives the notice of action on 2027-04-05 (EV-11 with the receipt time)."""
    received = _noon(date(2027, 4, 5))
    rt.clock.set(received)
    record_event(
        rt,
        APPLICATION,
        NOTICE_RECEIVED,
        by=OFFICER,
        occurred_at=received,
        payload={"notice_id": "N-01", "received_at": received.isoformat(), "receipt_basis": "actual"},
    )


def test_request_on_2027_05_05_is_timely(seeded_rt):
    rt = seeded_rt
    _receive_denial_notice(rt)

    # The review window (DL-19) ends 30 calendar days after the receipt.
    window = [d for d in deadlines_of(rt, APPLICATION) if d.deadline_rule_id == "DL-19" and d.cls == "M"]
    assert [d.due_at for d in window] == [date(2027, 5, 5)]

    rt.clock.set(_noon(date(2027, 5, 5)))
    result = request_review(rt, APPLICATION, date(2027, 5, 5), by=OFFICER)

    assert result.timely is True
    assert status_of(rt, APPLICATION) == "under_review"
    requests = events_of(rt, APPLICATION, REVIEW_REQUEST)
    assert [e.payload["received_on"] for e in requests] == ["2027-05-05"]
    committee = [t for t in tasks_of(rt, APPLICATION, status=None) if t.kind == COMMITTEE_TASK]
    assert len(committee) == 1
    assert committee[0].status == "open"
    assert events_of(rt, APPLICATION, OUT_OF_TIME) == []


def test_request_on_2027_05_06_is_out_of_time_logged_and_opens_no_committee_task(seeded_rt):
    rt = seeded_rt
    _receive_denial_notice(rt)

    rt.clock.set(_noon(date(2027, 5, 6)))
    result = request_review(rt, APPLICATION, date(2027, 5, 6), by=OFFICER)

    assert result.timely is False
    assert "2027-05-05" in result.reason

    # Logged: the late request is on the event log.
    logged = events_of(rt, APPLICATION, OUT_OF_TIME)
    assert [e.payload["received_on"] for e in logged] == ["2027-05-06"]
    assert logged[0].recorded_by == OFFICER

    # No review starts: no EV-13, no committee task, and the application stays denied.
    assert events_of(rt, APPLICATION, REVIEW_REQUEST) == []
    assert [t for t in tasks_of(rt, APPLICATION, status=None) if t.kind == COMMITTEE_TASK] == []
    assert status_of(rt, APPLICATION) == "denied"
