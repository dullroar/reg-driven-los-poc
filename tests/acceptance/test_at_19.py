"""Acceptance test AT-19: the HMDA register row is due 30 calendar days after the end of the quarter.

Specification Part II section 11, AT-19:

- Given: "Final action on a reportable application on 2027-02-10"
- When: "Quarter closes"
- Then: "Register row due 2027-04-30"

Scenario `s09-hmda-home`. The seed holds the final action as facts (`action_taken` is `denied`,
`action_taken_date` is 2027-02-10). It holds no event, as the other scenarios do. The test records a scoped
final-action event at the time of the seeded denial, as part of the Given. The test
runs the rules first, so that AR-08 has its `reportable` determination.

The When is the close of the quarter: the clock moves to 2027-04-01 and the daily job runs. The deadline row
DL-31 must have the due date 2027-04-30 and stay open. The quarter ends on 2027-03-31; 30 CD after it is
2027-04-30.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import Deadline, deadlines_of
from los.rules import determinations
from los.rules.engine import run_rules
from los.services.daily import run_daily
from los.workflow.events import Event, record_event

pytestmark = pytest.mark.spec("AT-19")

APPLICATION = "s09-app-1"
CREDIT_REQUEST = "s09-cr-1"
UNDERWRITER = "u-uw1"
APPROVER = "u-appr1"
REGISTER_RULE = "DL-31"
ZONE = ZoneInfo(INSTITUTION_ZONE)
FINAL_ACTION_AT = datetime(2027, 2, 10, 12, 0, tzinfo=ZONE)
QUARTER_CLOSED = datetime(2027, 4, 1, 9, 0, tzinfo=ZONE)
REGISTER_ROW_DUE = date(2027, 4, 30)


def _given_final_action(rt) -> Event:
    """Run the rules and record the seeded denial and its scoped final action."""
    action_date = rt.store.get("application", APPLICATION, "action_taken_date")
    assert action_date is not None and action_date.value == date(2027, 2, 10)
    run_rules(rt, APPLICATION, by=UNDERWRITER)
    assert determinations.effective_outcome(rt.conn, "AR-08", CREDIT_REQUEST) == "reportable"
    event = record_event(
        rt,
        APPLICATION,
        "state_changed",
        by=APPROVER,
        occurred_at=FINAL_ACTION_AT,
        payload={"from": "underwriting", "to": "denied"},
    )
    return record_event(
        rt,
        APPLICATION,
        "hmda_final_action_recorded",
        by=APPROVER,
        occurred_at=FINAL_ACTION_AT,
        payload={
            "subject_id": CREDIT_REQUEST,
            "credit_request_id": CREDIT_REQUEST,
            "final_action": "denied",
            "final_action_on": "2027-02-10",
            "final_action_event_id": event.event_id,
        },
    )


def _register_row(rt) -> Deadline:
    """The one legal (class M) DL-31 row of the application. The class O warning is not the legal deadline."""
    rows = [d for d in deadlines_of(rt, APPLICATION) if d.deadline_rule_id == REGISTER_RULE and d.cls == "M"]
    assert len(rows) == 1
    return rows[0]


def test_register_row_due_30_days_after_quarter_end(seeded_rt):
    """When the quarter closes, the register row of the final action on 2027-02-10 is due 2027-04-30."""
    event = _given_final_action(seeded_rt)

    seeded_rt.clock.set(QUARTER_CLOSED)
    run_daily(seeded_rt)

    row = _register_row(seeded_rt)
    assert row.trigger_event_id == event.event_id
    assert row.due_at == REGISTER_ROW_DUE
    assert row.status == "open"


def test_register_row_is_missed_only_after_the_due_date(seeded_rt):
    """The due date is the last day: the row is open on 2027-04-30 and missed on 2027-05-01."""
    _given_final_action(seeded_rt)

    seeded_rt.clock.set(datetime(2027, 4, 30, 9, 0, tzinfo=ZONE))
    run_daily(seeded_rt)
    assert _register_row(seeded_rt).status == "open"

    seeded_rt.clock.set(datetime(2027, 5, 1, 9, 0, tzinfo=ZONE))
    run_daily(seeded_rt)
    row = _register_row(seeded_rt)
    assert row.due_at == REGISTER_ROW_DUE
    assert row.status == "missed"
