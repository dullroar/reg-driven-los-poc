"""The initial statement clock is separate from account establishment."""

from datetime import date

import pytest

from los.deadlines.escrow_timing import statement_due


@pytest.mark.spec("DL-40", "AT-52")
def test_escrow_conditional_statement_uses_actual_settlement():
    assert statement_due(condition=True, established=date(2026, 4, 10), settlement=date(2026, 4, 15)) == date(
        2026, 5, 30
    )
    assert statement_due(condition=True, established=date(2026, 4, 10), settlement=None) is None


@pytest.mark.spec("DL-40")
def test_escrow_post_settlement_statement_uses_establishment():
    assert statement_due(condition=False, established=date(2026, 6, 1), settlement=date(2026, 4, 15)) == date(
        2026, 7, 16
    )
    assert statement_due(condition=False, established=date(2026, 4, 1), settlement=date(2026, 4, 15)) == date(
        2026, 5, 16
    )
