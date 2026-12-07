"""Acceptance test AT-04 (specification Part II section 11): the corrected Closing Disclosure.

Given: Closing Disclosure received; APR later becomes inaccurate under § 1026.22
When: Corrected disclosure is received Thu 2027-03-11
Then: Earliest consummation moves to Mon 2027-03-15 (Fri, Sat, Mon)

The scenario is `s01-rural-home`, a consumer rural home loan that TRID covers (AR-04 `covered`). The Closing
Disclosure is hand-delivered and received on Tue 2027-03-09, as in AT-03, so DL-05 gives Fri 2027-03-12.
The receipt of the corrected disclosure starts DL-06: a new wait of 3 BD-P. BD-P counts Saturday and does not
count Sunday, so the days are Fri 2027-03-12, Sat 2027-03-13 and Mon 2027-03-15.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import deadlines_of, earliest_consummation_date
from los.deadlines.trid import CORRECTED_CD_RECEIVED
from los.rules import determinations
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.services.disclosures import record_closing_disclosure_receipt, send_closing_disclosure
from los.workflow.events import record_event

pytestmark = pytest.mark.spec("AT-04")

ZONE = ZoneInfo(INSTITUTION_ZONE)
APPLICATION = "s01-app-1"
CREDIT_REQUEST = "s01-cr-1"
OFFICER = "u-officer"
CLOSER = "u-closer"


def _at(day: int, hour: int) -> datetime:
    return datetime(2027, 3, day, hour, 0, tzinfo=ZONE)


def _closing_disclosure_received(rt: Runtime) -> None:
    """Make the Given: AR-04 is `covered`, and the consumer received the Closing Disclosure on 2027-03-09."""
    run_rules(rt, APPLICATION, by=OFFICER)
    assert determinations.effective_outcome(rt.conn, "AR-04", CREDIT_REQUEST) == "covered"
    rt.clock.set(_at(9, 10))  # type: ignore[attr-defined]
    send_closing_disclosure(
        rt, APPLICATION, by=CLOSER, method="in_person", credit_request_id=CREDIT_REQUEST, sent_at=_at(9, 10)
    )
    record_closing_disclosure_receipt(rt, APPLICATION, _at(9, 10), by=CLOSER, basis="actual")


def _receive_corrected_disclosure(rt: Runtime) -> None:
    """Do the When: the consumer receives the corrected Closing Disclosure on Thu 2027-03-11."""
    received = _at(11, 12)
    rt.clock.set(received)  # type: ignore[attr-defined]
    record_event(
        rt,
        APPLICATION,
        CORRECTED_CD_RECEIVED,
        by=CLOSER,
        occurred_at=received,
        payload={"received_at": received.isoformat(), "receipt_basis": "actual"},
    )


def test_earliest_consummation_moves_to_monday_2027_03_15(seeded_rt: Runtime) -> None:
    _closing_disclosure_received(seeded_rt)
    assert earliest_consummation_date(seeded_rt, APPLICATION) == date(2027, 3, 12)

    _receive_corrected_disclosure(seeded_rt)

    assert earliest_consummation_date(seeded_rt, APPLICATION) == date(2027, 3, 15)


def test_corrected_disclosure_row_counts_friday_saturday_monday(seeded_rt: Runtime) -> None:
    _closing_disclosure_received(seeded_rt)
    _receive_corrected_disclosure(seeded_rt)

    rows = [d for d in deadlines_of(seeded_rt, APPLICATION) if d.deadline_rule_id == "DL-06" and d.cls == "M"]
    assert len(rows) == 1
    assert rows[0].due_at == date(2027, 3, 15)
    assert rows[0].status == "open"

    first_wait = [d for d in deadlines_of(seeded_rt, APPLICATION) if d.deadline_rule_id == "DL-05" and d.cls == "M"]
    assert [d.due_at for d in first_wait] == [date(2027, 3, 12)]
