"""Acceptance test AT-01: the Loan Estimate clock starts at the sixth TRID element.

Specification Part II section 11, AT-01:

- Given: "Consumer rural home loan; five TRID elements on file"
- When: "The sixth is received Mon 2027-03-01"
- Then: "DL-01 due Thu 2027-03-04"

The scenario is `s01-rural-home`. The seed holds the facts of five elements (name, income, SSN, estimated value,
loan amount) but no event, because the seed loader writes facts and not events. The test records EV-02 for the
five elements on the day of the application (the Given). The property address is not in the seed. The When
records it through `record_facts`, which records the sixth EV-02 and so derives EV-03. DL-01 counts 3 BD-G from
the day after EV-03 (CAL-1): Tuesday, Wednesday, Thursday.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

import los.deadlines.conditions  # noqa: F401 - the imports register the deadline functions and the event types
import los.deadlines.engine  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
import los.deadlines.trid  # noqa: F401
from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import Deadline, deadlines_of
from los.rules import determinations
from los.rules.engine import run_rules
from los.runtime import Runtime
from los.services.facts import record_facts
from los.workflow.events import first_event, record_trid_element

pytestmark = pytest.mark.spec("AT-01")

APPLICATION = "s01-app-1"
CREDIT_REQUEST = "s01-cr-1"
COLLATERAL = "s01-col-1"
OFFICER = "u-officer"
ZONE = ZoneInfo(INSTITUTION_ZONE)

# The five elements that the seed facts carry. The property address is the sixth.
FIVE_ELEMENTS = ("name", "income", "ssn", "estimated_value", "loan_amount")
FIVE_RECEIVED_AT = datetime(2027, 2, 26, 10, 0, tzinfo=ZONE)
SIXTH_RECEIVED_AT = datetime(2027, 3, 1, 9, 0, tzinfo=ZONE)
PROPERTY_ADDRESS = {
    "line1": "100 Example Lane",
    "city": "Exampleton",
    "state": "IA",
    "postal_code": "50000",
}


def _given_five_elements(rt: Runtime) -> None:
    """Run the rules on the seed facts and record EV-02 for the five elements that are on file."""
    run_rules(rt, APPLICATION, by=OFFICER)
    for element in FIVE_ELEMENTS:
        record_trid_element(rt, APPLICATION, element, by=OFFICER, occurred_at=FIVE_RECEIVED_AT)


def _dl01_rows(rt: Runtime) -> list[Deadline]:
    """The legal (class M) DL-01 rows of the application."""
    return [row for row in deadlines_of(rt, APPLICATION) if row.deadline_rule_id == "DL-01" and row.cls == "M"]


def test_five_elements_start_no_clock(seeded_rt: Runtime) -> None:
    """With five elements on file there is no TRID application (EV-03) and no DL-01 row."""
    _given_five_elements(seeded_rt)

    assert first_event(seeded_rt, APPLICATION, "EV-03") is None
    assert seeded_rt.store.get("application", APPLICATION, "trid_application_at") is None
    assert _dl01_rows(seeded_rt) == []


def test_sixth_element_on_monday_gives_dl01_due_thursday(seeded_rt: Runtime) -> None:
    """The sixth element received on Monday 2027-03-01 gives DL-01 due on Thursday 2027-03-04."""
    _given_five_elements(seeded_rt)
    # The Given: a consumer loan that TRID covers.
    assert determinations.effective_outcome(seeded_rt.conn, "AR-01", CREDIT_REQUEST) == "consumer"
    assert determinations.effective_outcome(seeded_rt.conn, "AR-04", CREDIT_REQUEST) == "covered"

    # The When: the property address arrives on Monday 2027-03-01.
    seeded_rt.clock.set(SIXTH_RECEIVED_AT)
    record_facts(
        seeded_rt,
        "collateral",
        COLLATERAL,
        {"address": PROPERTY_ADDRESS},
        by=OFFICER,
        source="applicant_stated",
    )

    # The sixth element derives EV-03 on Monday 2027-03-01.
    trid_application = first_event(seeded_rt, APPLICATION, "EV-03")
    assert trid_application is not None
    assert trid_application.occurred_at.astimezone(ZONE).date() == date(2027, 3, 1)
    assert trid_application.payload["last_element"] == "property_address"
    derived = seeded_rt.store.get("application", APPLICATION, "trid_application_at")
    assert derived is not None
    assert derived.value == trid_application.occurred_at

    # The Then: DL-01 is due on Thursday 2027-03-04.
    rows = _dl01_rows(seeded_rt)
    assert len(rows) == 1
    row = rows[0]
    assert row.trigger_event_id == trid_application.event_id
    assert row.due_at == date(2027, 3, 4)
    assert row.due_at.weekday() == 3  # Thursday
    assert row.status == "open"
