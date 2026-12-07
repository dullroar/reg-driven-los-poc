"""Acceptance test AT-03: the Closing Disclosure wait of DL-05 (specification Part II section 11).

Given: "Closing Disclosure hand-delivered Tue 2027-03-09"
When: "Closing is scheduled"
Then: "Earliest consummation under DL-05 is Fri 2027-03-12. Mailed the same day instead: presumed received
Fri 2027-03-12, earliest consummation Tue 2027-03-16"

The scenario is `s01-rural-home`: a consumer rural home loan that TRID covers (AR-04). The test sends the
Closing Disclosure summary (N-08-CD) and records its receipt through the disclosure services. The receipt
records EV-14, which starts DL-05. The test then reads the DL-05 row, the earliest consummation date (DL-R2)
and the timing item of the consummation gate G-05.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

import los.workflow.gates.g05_g07  # noqa: F401  (the import registers the gate G-05)
from los.calendars import presumed_receipt
from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import Deadline, deadlines_of, earliest_consummation_date
from los.rules import determinations
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.services.disclosures import record_closing_disclosure_receipt, send_closing_disclosure
from los.workflow.gates import check

pytestmark = pytest.mark.spec("AT-03")

ZONE = ZoneInfo(INSTITUTION_ZONE)
APPLICATION = "s01-app-1"
CREDIT_REQUEST = "s01-cr-1"
OFFICER = "u-officer"
CLOSER = "u-closer"
SENT_AT = datetime(2027, 3, 9, 10, 0, tzinfo=ZONE)
TIMING_BLOCKER = "G05_BEFORE_EARLIEST_CONSUMMATION_DATE"


def _deliver_closing_disclosure(rt: Runtime, method: str, received_at: datetime, basis: str) -> None:
    """Run the rules, send N-08-CD on Tue 2027-03-09 and record its receipt (EV-14)."""
    run_rules(rt, APPLICATION, by=OFFICER)
    # DL-05 applies only to a TRID loan. The scenario must be one.
    assert determinations.effective_outcome(rt.conn, "AR-04", CREDIT_REQUEST) == "covered"
    rt.clock.set(SENT_AT)
    send_closing_disclosure(
        rt, APPLICATION, by=CLOSER, method=method, credit_request_id=CREDIT_REQUEST, sent_at=SENT_AT
    )
    rt.clock.set(received_at)
    record_closing_disclosure_receipt(rt, APPLICATION, received_at, by=CLOSER, basis=basis)


def _dl05_rows(rt: Runtime) -> list[Deadline]:
    """The class M rows of DL-05 of the application (the legal wait, not a warning)."""
    return [row for row in deadlines_of(rt, APPLICATION) if row.deadline_rule_id == "DL-05" and row.cls == "M"]


def _timing_blocks(rt: Runtime, consummation_date: date) -> bool:
    """True when G-05 stops a consummation on the date because the waiting period is not over."""
    result = check(rt, "G-05", APPLICATION, consummation_date=consummation_date)
    return any(blocker.code == TIMING_BLOCKER for blocker in result.blockers)


def test_hand_delivered_closing_disclosure_gives_friday(seeded_rt: Runtime) -> None:
    """Hand delivery on Tue 2027-03-09: earliest consummation under DL-05 is Fri 2027-03-12."""
    _deliver_closing_disclosure(seeded_rt, "in_person", SENT_AT, "actual")

    rows = _dl05_rows(seeded_rt)
    assert len(rows) == 1
    assert rows[0].due_at == date(2027, 3, 12)
    assert rows[0].status == "open"
    assert earliest_consummation_date(seeded_rt, APPLICATION) == date(2027, 3, 12)

    # Closing is scheduled: the day before the earliest date is too early, the earliest date is not.
    assert _timing_blocks(seeded_rt, date(2027, 3, 11))
    assert not _timing_blocks(seeded_rt, date(2027, 3, 12))


def test_mailed_closing_disclosure_gives_tuesday(seeded_rt: Runtime) -> None:
    """Mailed on Tue 2027-03-09: presumed received Fri 2027-03-12, earliest consummation Tue 2027-03-16."""
    presumed = presumed_receipt(date(2027, 3, 9), seeded_rt.calendars)
    assert presumed == date(2027, 3, 12)

    received_at = datetime(presumed.year, presumed.month, presumed.day, 12, 0, tzinfo=ZONE)
    _deliver_closing_disclosure(seeded_rt, "us_mail", received_at, "presumed")

    rows = _dl05_rows(seeded_rt)
    assert len(rows) == 1
    assert rows[0].due_at == date(2027, 3, 16)
    assert rows[0].status == "open"
    assert earliest_consummation_date(seeded_rt, APPLICATION) == date(2027, 3, 16)

    # Closing is scheduled: Monday is too early (Sunday is not a BD-P day), Tuesday is not.
    assert _timing_blocks(seeded_rt, date(2027, 3, 15))
    assert not _timing_blocks(seeded_rt, date(2027, 3, 16))
