"""Acceptance test AT-02: presumed receipt of a mailed Loan Estimate and the earliest consummation (DL-02, CAL-2).

Specification Part II section 11, AT-02:

- Given: "Loan Estimate mailed Thu 2027-03-04"
- When: "Dates are computed"
- Then: "Presumed received Mon 2027-03-08 (Fri, Sat, Mon). Earliest consummation under DL-02 is Fri 2027-03-12"

The scenario is `s01-rural-home`: a consumer rural home loan with a first lien on the principal dwelling.
The test mails the Loan Estimate through the disclosure service. The send records EV-05. The deadline engine
makes the DL-02 row from EV-05. BD-P counts Saturdays, so the presumed receipt (3 BD-P, CAL-2) is the Monday and
the 7th BD-P is the Friday of the next week.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.calendars import presumed_receipt
from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import deadlines_of, earliest_consummation_date
from los.deadlines.trid import receipt_day
from los.rules import determinations
from los.rules.engine import run_rules
from los.services.disclosures import send_loan_estimate
from los.workflow.events import Event, events_of

pytestmark = pytest.mark.spec("AT-02")

APPLICATION = "s01-app-1"
CREDIT_REQUEST = "s01-cr-1"
OFFICER = "u-officer"
MAILED_ON = date(2027, 3, 4)
MAILED_AT = datetime(2027, 3, 4, 9, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


def _mail_loan_estimate(rt) -> Event:
    """Run the rules, set the clock to the mail day, mail the Loan Estimate and return the EV-05 event."""
    run_rules(rt, APPLICATION, by=OFFICER)
    # The loan is a TRID loan, so DL-02 applies.
    assert determinations.effective_outcome(rt.conn, "AR-04", CREDIT_REQUEST) == "covered"
    rt.clock.set(MAILED_AT)
    ids = send_loan_estimate(rt, APPLICATION, by=OFFICER, method="us_mail", sent_at=MAILED_AT)
    assert len(ids) == 1
    sent = events_of(rt, APPLICATION, "EV-05")
    assert len(sent) == 1
    assert sent[0].occurred_at == MAILED_AT
    return sent[0]


def test_loan_estimate_mailed_thursday_is_presumed_received_monday(seeded_rt):
    """Presumed received Mon 2027-03-08 (Fri, Sat, Mon)."""
    event = _mail_loan_estimate(seeded_rt)

    assert receipt_day(seeded_rt, event, presumed_by_default=True) == date(2027, 3, 8)
    assert presumed_receipt(MAILED_ON, seeded_rt.calendars) == date(2027, 3, 8)


def test_earliest_consummation_under_dl02_is_friday_2027_03_12(seeded_rt):
    """Earliest consummation under DL-02 is Fri 2027-03-12."""
    event = _mail_loan_estimate(seeded_rt)

    rows = [
        row for row in deadlines_of(seeded_rt, APPLICATION) if row.deadline_rule_id == "DL-02" and row.cls == "M"
    ]
    assert len(rows) == 1
    row = rows[0]
    assert row.trigger_event_id == event.event_id
    assert row.due_at == date(2027, 3, 12)
    assert row.status == "open"
    assert earliest_consummation_date(seeded_rt, APPLICATION) == date(2027, 3, 12)
