"""A one-year closing-cost example checks the direction of stock retirement."""

from decimal import Decimal

from los.calc.eir import effective_interest_rate


def test_shared_stock_redemption_is_a_borrower_inflow():
    assert effective_interest_rate(
        Decimal("100000"), [Decimal("106500")], Decimal("1000"), Decimal("500"), payments_per_year=1
    ) == Decimal("7.107")


def test_shared_stock_without_redemption_has_no_terminal_inflow():
    assert effective_interest_rate(
        Decimal("100000"),
        [Decimal("106500")],
        Decimal("1000"),
        Decimal("500"),
        stock_retired_at_end=False,
        payments_per_year=1,
    ) == Decimal("8.122")
