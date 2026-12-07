"""Tests of the calculations: APR, EIR, APOR lookup, rate spread, LTV."""

from datetime import date
from decimal import Decimal

import pytest

from los.calc.apor import lookup_apor, rate_spread
from los.calc.apr import amount_financed, apr
from los.calc.cashflow import internal_rate, payment_schedule, present_value
from los.calc.eir import allocate, effective_interest_rate
from los.calc.ltv import combined_ltv, ltv
from los.db.loader import load_reference

from ..conftest import REFERENCE_DIR

pytestmark = pytest.mark.spec("050", "051", "052", "093")

D = Decimal


def _loan():
    return payment_schedule(D("100000.00"), D("6.000"), 360)


def test_schedule_shape():
    payments = _loan()
    assert len(payments) == 360
    assert payments[0] == D("599.55")


def test_balloon_schedule():
    payments = payment_schedule(D("100000.00"), D("6.000"), 60, amortization_months=360)
    assert len(payments) == 60
    assert payments[-1] > D("90000")


def test_apr_equals_note_rate_without_charges():
    assert apr(amount_financed(D("100000.00"), D("0")), _loan()) == D("6.000")


def test_apr_with_prepaid_charges_is_higher_and_discounts_to_amount_financed():
    financed = amount_financed(D("100000.00"), D("2000.00"))
    rate = apr(financed, _loan())
    assert rate > D("6.000")
    assert rate == D("6.189")
    assert abs(present_value(rate, _loan(), 12) - financed) < D("5")


def test_internal_rate_rejects_bad_input():
    with pytest.raises(ValueError):
        internal_rate(D("0"), [D("1")], 12)


def test_eir_without_stock_or_charges_equals_note_rate():
    assert effective_interest_rate(D("100000.00"), _loan(), D("0"), D("0")) == D("6.000")


def test_stock_returned_at_end_raises_eir():
    base = effective_interest_rate(D("100000.00"), _loan(), D("0"), D("0"))
    assert effective_interest_rate(D("100000.00"), _loan(), D("1000.00"), D("0")) > base


def test_allocate_adds_up():
    shares = allocate(D("100.00"), [D("1"), D("1"), D("1")])
    assert sum(shares) == D("100.00")
    assert shares == [D("33.34"), D("33.33"), D("33.33")]


def test_allocate_does_not_create_a_negative_share_to_balance_rounding():
    assert allocate(D("0.02"), [D("1")] * 4) == [D("0.01"), D("0.01"), D("0.00"), D("0.00")]


def test_apor_lookup_and_spread(conn):
    load_reference(conn, REFERENCE_DIR)
    found = lookup_apor(conn, "fixed", 30, date(2027, 3, 1))
    assert found == (D("6.550"), date(2027, 3, 1))
    assert rate_spread(D("8.050"), found[0]) == D("1.500")
    earlier = lookup_apor(conn, "fixed", 30, date(2027, 2, 25))
    assert earlier == (D("6.520"), date(2027, 2, 22))


def test_apor_lookup_before_first_table_is_none(conn):
    load_reference(conn, REFERENCE_DIR)
    assert lookup_apor(conn, "fixed", 30, date(2027, 1, 1)) is None


@pytest.mark.spec("AR-05")
def test_spread_just_below_hpml_threshold_does_not_round_up():
    assert rate_spread(D("8.050"), D("6.5504")) == D("1.4996")


def test_ltv():
    assert ltv(D("80000"), [D("10000")], D("120000")) == D("0.7500")
    assert combined_ltv(D("80000"), [D("10000")], [D("20000")], D("200000")) == D("0.5500")
