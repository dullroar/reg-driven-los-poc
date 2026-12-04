"""IC-6: overrides and exceptions go to the board.

Requirement: "Overrides and exceptions are reported to the board at the frequency policy sets
(§ 614.4150(e))."
Test: "Report reproduces from records."
"""

from datetime import date

import pytest

from los.controls import ENTER_FACTS_VS_APPROVE, record_compensating_control
from los.reports import board
from los.rules import determinations
from los.workflow.decision import record_decision
from tests.controls.conftest import OPERATING_APP, OPERATING_REQUEST, OPERATING_TERMS

pytestmark = pytest.mark.spec("IC-6")

QUARTER = (date(2027, 1, 1), date(2027, 3, 31))
NEXT_QUARTER = (date(2027, 4, 1), date(2027, 6, 30))
UNMET = [{"standard": "dscr", "measured": "1.05", "threshold": "1.25", "met": False}]
EXCEPTION = [{"standard": "dscr", "compensating_factors": "Large equity in the land", "approved_by": "u-appr1"}]


@pytest.fixture
def reported(crt):
    """One override, one exception and one compensating control, all on the operating application."""
    current = determinations.current(crt.conn, "AR-10", OPERATING_APP)
    override_id = determinations.request_override(
        crt.conn, current.determination_id, "farmer_rancher_aquatic", "Documented by the credit officer.", "u-uw1"
    )
    determinations.approve_override(crt.conn, override_id, "u-appr2", "credit committee", crt.clock)
    record_decision(
        crt,
        OPERATING_APP,
        "approve",
        by="u-appr1",
        risk_rating=5,
        standards=UNMET,
        exceptions=EXCEPTION,
        approved_terms={OPERATING_REQUEST: OPERATING_TERMS},
    )
    record_compensating_control(
        crt,
        OPERATING_APP,
        ENTER_FACTS_VS_APPROVE,
        reason="The office is small. A second officer reviewed the file.",
        approved_by="u-appr2",
        first_users={"u-appr1"},
        second_user="u-appr1",
    )
    return crt


def test_the_board_report_lists_each_override_exception_and_control(reported):
    items = board.overrides_and_exceptions(reported, *QUARTER)
    assert sorted(item["kind"] for item in items) == [
        board.COMPENSATING_CONTROL,
        board.EXCEPTION,
        board.OVERRIDE,
    ]
    assert {item["subject"] for item in items} == {OPERATING_APP}
    by_kind = {item["kind"]: item["details"] for item in items}
    assert by_kind[board.OVERRIDE]["approved_by"] == "u-appr2"
    assert by_kind[board.EXCEPTION]["exception"]["standard"] == "dscr"
    assert by_kind[board.COMPENSATING_CONTROL]["duty_pair"] == ENTER_FACTS_VS_APPROVE


def test_the_board_report_reproduces_from_the_records(reported):
    first = board.overrides_and_exceptions(reported, *QUARTER)
    second = board.overrides_and_exceptions(reported, *QUARTER)
    assert first == second
    # the count of the report equals the count of the records
    records = (
        reported.conn.execute("SELECT count(*) FROM determination_override").fetchone()[0]
        + reported.conn.execute("SELECT count(*) FROM compensating_control").fetchone()[0]
        + len(EXCEPTION)
    )
    assert len(first) == records
    # a period with no record gives an empty report
    assert board.overrides_and_exceptions(reported, *NEXT_QUARTER) == []
