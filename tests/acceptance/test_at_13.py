"""Acceptance test AT-13: attribution by control (specification Part II section 11, rule AR-15).

Given: Borrower A owns 30% of voting stock of B and A's employee is B's chief financial officer
When: AR-15 runs for A
Then: B's loans are attributed to A

Scenario `s05-lending-limit-group`: party `s05-p-a` (A) has an existing exposure of 20000000.00. Party
`s05-p-b` (B) has an existing exposure of 7500000.00. The relationship `s05-rel-1` gives A 0.30 of the voting
stock of B, and the fact `control_condition_met` is `Y` (A's employee is B's chief financial officer, a control
condition of 12 CFR 614.4359(a)(3)). A asks for a new commitment of 3000000.00 on `s05-cr-line`.

The limit is 15 percent of the lending limit base of 200000000.00, that is 30000000.00. Without B's loans, the
total of A is 20000000.00 (23000000.00 with the new commitment): within the limit. With B's loans, it is
27500000.00 (30500000.00 with the new commitment): over the limit. So the outcome `over_limit` and the total
show that AR-15 attributed B's loans to A.
"""

from decimal import Decimal

import pytest

from los.rules import determinations
from los.rules.engine import run_rules

pytestmark = pytest.mark.spec("AT-13")

APPLICATION = "s05-app"
UNDERWRITER = "u-uw1"

# The total of A alone, before and after the new commitment. A total at one of these values means no attribution.
A_ALONE = {Decimal("20000000.00"), Decimal("23000000.00")}
# The total of A with the loans of B, before and after the new commitment.
A_WITH_B = {Decimal("27500000.00"), Decimal("30500000.00")}


def test_b_loans_are_attributed_to_a(seeded_rt):
    """AR-15 runs for A. The loans of B count in the total of A, so the new commitment is over the limit."""
    run_rules(seeded_rt, APPLICATION, by=UNDERWRITER)

    determination = determinations.current(seeded_rt.conn, "AR-15", APPLICATION)
    assert determination is not None
    assert determinations.effective_outcome(seeded_rt.conn, "AR-15", APPLICATION) == "over_limit"

    # The rule can state the total before or after the new commitment. Each of the two values holds the
    # 7500000.00 of B, and neither is a total of A alone.
    total = Decimal(str(determination.details["borrower_total"]))
    assert total in A_WITH_B
    assert total not in A_ALONE
