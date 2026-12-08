"""Acceptance test AT-12: the lending limit blocks a commitment that takes the borrower total over the limit.

Specification Part II section 11, AT-12:

- Given: "Lending limit base $200,000,000; borrower total including attributed loans $27,500,000"
- When: "New commitment of $3,000,000 requested"
- Then: "Blocked: $30,500,000 exceeds $30,000,000. A $2,500,000 commitment passes"

Scenario `s05-lending-limit-group`: borrower A (`s05-p-a`) has 20000000.00 of exposure. The loans of B
(`s05-p-b`, 7500000.00) are attributed to A through the control test. The credit request `s05-cr-line` asks
for 3000000.00. The limit is 15 percent of the lending limit base (AR-15, DL-34). The decision gate G-03
stops a decision when AR-15 is `over_limit`.
"""

from decimal import Decimal

import pytest

from los.rules import determinations
from los.rules.engine import run_rules
from los.services.facts import record_facts
from los.workflow.gates import check

pytestmark = pytest.mark.spec("AT-12")

APPLICATION = "s05-app"
CREDIT_REQUEST = "s05-cr-line"
PURPOSE = "s05-pa-1"
LIMIT_BASE = Decimal("200000000.00")
PROPOSER = "u-admin"
APPROVER = "u-comp"
UNDERWRITER = "u-uw1"
LIMIT_BLOCKER = "G03_AR15_NOT_WITHIN_LIMIT"


@pytest.fixture
def rt_with_base(seeded_rt):
    """The seeded runtime with `lending_limit_base` set to 200000000.00 by two users (IC-7)."""
    today = seeded_rt.clock.today()
    change_id = seeded_rt.params.propose_change(
        "lending_limit_base", format(LIMIT_BASE, "f"), today, PROPOSER, source="Board decision 7"
    )
    seeded_rt.params.approve_change(change_id, APPROVER)
    found = seeded_rt.params.get("lending_limit_base", today)
    assert found is not None
    assert Decimal(str(found[0])) == LIMIT_BASE
    return seeded_rt


def _borrower_total(rt) -> Decimal:
    current = determinations.current(rt.conn, "AR-15", APPLICATION)
    assert current is not None
    return Decimal(str(current.details["borrower_total"]))


def _ar15_blockers(rt) -> list:
    result = check(rt, "G-03", APPLICATION)
    return [blocker for blocker in result.blockers if blocker.spec_id == "AR-15"]


def test_commitment_of_3000000_is_blocked(rt_with_base):
    """The seed asks for 3000000.00. The total is 30500000.00, which exceeds 30000000.00."""
    run_rules(rt_with_base, APPLICATION, by=UNDERWRITER)

    assert determinations.effective_outcome(rt_with_base.conn, "AR-15", APPLICATION) == "over_limit"
    assert _borrower_total(rt_with_base) == Decimal("30500000.00")

    result = check(rt_with_base, "G-03", APPLICATION)
    assert result.passed is False
    assert LIMIT_BLOCKER in [blocker.code for blocker in result.blockers]


def test_commitment_of_2500000_passes_the_limit(rt_with_base):
    """A commitment of 2500000.00 gives a total of 30000000.00. That does not exceed the limit."""
    record_facts(
        rt_with_base,
        "credit_request",
        CREDIT_REQUEST,
        {"requested_amount": Decimal("2500000.00")},
        by="u-officer",
        source="applicant_stated",
        change_reason="The applicant asks for a smaller commitment.",
    )
    record_facts(
        rt_with_base,
        "purpose_allocation",
        PURPOSE,
        {"amount": Decimal("2500000.00")},
        by="u-officer",
        source="applicant_stated",
        change_reason="The purpose follows the smaller commitment.",
    )
    run_rules(rt_with_base, APPLICATION, by=UNDERWRITER)

    assert determinations.effective_outcome(rt_with_base.conn, "AR-15", APPLICATION) == "within_limit"
    assert _borrower_total(rt_with_base) == Decimal("30000000.00")
    assert _ar15_blockers(rt_with_base) == []
