"""Aggregate escrow analysis uses dated, sourced disbursements."""

from datetime import date
from decimal import Decimal as D

import pytest

from los.calc.escrow import Charge, estimate_escrow


@pytest.mark.spec("132", "231", "AT-52")
def test_escrow_annual_charges_and_cushion():
    charges = [
        Charge("tax", D("2400"), date(2026, 12, 10), "tax bill"),
        Charge("insurance", D("1200"), date(2026, 8, 1), "insurer quote"),
    ]
    result = estimate_escrow(date(2026, 7, 1), charges, elected_cushion=D("400"))
    assert result.monthly == D("300")
    assert result.cushion == D("400")
    assert result.base_deposit == D("1800")
    assert result.initial_deposit == D("2200")
    assert min(row.balance for row in result.trial_balance) == D("400")


@pytest.mark.spec("231", "AT-69")
def test_escrow_appendix_e_aggregate():
    charges = [
        Charge("tax", D("500"), date(2026, 7, 25), "county"),
        Charge("assessment", D("360"), date(2026, 9, 20), "school"),
        Charge("tax", D("700"), date(2026, 12, 10), "county"),
    ]
    result = estimate_escrow(date(2026, 7, 1), charges)
    assert result.monthly == D("130")
    assert result.base_deposit == D("780")
    assert result.cushion == D("260")
    assert result.initial_deposit == D("1040")
    assert estimate_escrow(date(2026, 7, 1), charges, state_limit=D("100")).initial_deposit == D("880")


def test_escrow_rejects_missing_source_or_outside_year():
    with pytest.raises(ValueError):
        estimate_escrow(date(2026, 7, 1), [Charge("tax", D("100"), date(2027, 7, 1), "bill")])
    with pytest.raises(ValueError):
        estimate_escrow(date(2026, 7, 1), [Charge("tax", D("100"), date(2026, 8, 1), "")])


def test_escrow_does_not_invent_rounding_for_repeating_monthly_payment():
    with pytest.raises(ValueError, match="rounding"):
        estimate_escrow(date(2026, 7, 1), [Charge("tax", D("100"), date(2026, 8, 1), "bill")])


def test_escrow_computation_year_uses_initial_payment_day():
    result = estimate_escrow(date(2026, 7, 15), [Charge("tax", D("120"), date(2027, 7, 14), "bill")])
    assert result.trial_balance[-1].disbursement == D("120")
