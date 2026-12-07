"""Acceptance test AT-17: the schedules of the credit review committee (specification Part II section 11).

Given: Committee meets 2027-06-01.
When: Schedules are computed.
Then: Meeting notice due by 2027-05-17; decision due by 2027-07-01.

The scenario `s07-denied-review` holds a denied application. The test records the receipt of the notice of
action (EV-11) on 2027-04-05 and a timely request for review on 2027-05-05. Then the committee meeting is set
for 2027-06-01. The deadline rows DL-20 (meeting notice) and DL-21 (committee decision) give the schedules.
"""

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import Deadline, deadlines_of
from los.runtime import Runtime
from los.services.review import request_review, schedule_committee
from los.workflow.events import record_event

pytestmark = pytest.mark.spec("AT-17")

APPLICATION = "s07-app"
OFFICER = "u-officer"
COMMITTEE_USER = "u-appr1"
ZONE = ZoneInfo(INSTITUTION_ZONE)
NOTICE_RECEIVED_ON = date(2027, 4, 5)
REVIEW_REQUESTED_ON = date(2027, 5, 5)
MEETING_DATE = date(2027, 6, 1)


def _morning(day: date) -> datetime:
    return datetime.combine(day, time(9, 0), tzinfo=ZONE)


def _schedule_meeting(rt: Runtime) -> None:
    """Bring the denied application to a scheduled committee meeting on 2027-06-01."""
    # The applicant receives the notice of action. EV-11 with `received_at` starts the review window (DL-19).
    rt.clock.set(_morning(NOTICE_RECEIVED_ON))
    received = datetime.combine(NOTICE_RECEIVED_ON, time(12, 0), tzinfo=ZONE)
    record_event(
        rt,
        APPLICATION,
        "EV-11",
        by=OFFICER,
        occurred_at=received,
        payload={"received_at": received.isoformat(), "receipt_basis": "actual"},
    )
    # The written request for review arrives inside the window. The application goes to `under_review`.
    rt.clock.set(_morning(REVIEW_REQUESTED_ON))
    request = request_review(rt, APPLICATION, REVIEW_REQUESTED_ON, by=OFFICER)
    assert request.timely
    # The committee meeting is set with enough notice before the meeting.
    rt.clock.set(_morning(date(2027, 5, 10)))
    schedule_committee(rt, APPLICATION, MEETING_DATE, by=COMMITTEE_USER)


def _legal_row(rt: Runtime, rule_id: str) -> Deadline:
    """The one class M deadline row of a rule for the application."""
    rows = [d for d in deadlines_of(rt, APPLICATION) if d.deadline_rule_id == rule_id and d.cls == "M"]
    assert len(rows) == 1
    return rows[0]


def test_meeting_notice_due_by_2027_05_17(seeded_rt: Runtime) -> None:
    _schedule_meeting(seeded_rt)

    row = _legal_row(seeded_rt, "DL-20")

    assert row.due_at == date(2027, 5, 17)
    assert row.status == "open"


def test_committee_decision_due_by_2027_07_01(seeded_rt: Runtime) -> None:
    _schedule_meeting(seeded_rt)

    row = _legal_row(seeded_rt, "DL-21")

    assert row.due_at == date(2027, 7, 1)
    assert row.status == "open"
