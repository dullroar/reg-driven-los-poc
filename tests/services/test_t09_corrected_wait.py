"""The corrected CD wait uses actual APR accuracy and the mortgage tolerance."""

from decimal import Decimal as D

import pytest

from los.calc.closing_disclosure_wait import needs_corrected_wait


def decision(**updates):
    data = dict(
        disclosed_apr=D("7"),
        actual_apr=D("7.15"),
        irregular=False,
        disclosed_finance_charge=D("10000"),
        actual_finance_charge=D("10150"),
        apr_from_disclosed_finance_charge=D("7"),
        old_product="Fixed Rate",
        new_product="Fixed Rate",
        old_penalty=False,
        new_penalty=False,
    )
    data.update(updates)
    return needs_corrected_wait(**data)


def test_corrected_apr_general_boundary_and_irregular_transaction():
    assert not decision(actual_apr=D("7.125"))
    assert decision(actual_apr=D("7.125001"))
    assert not decision(actual_apr=D("7.25"), irregular=True)
    assert decision(actual_apr=D("7.250001"), irregular=True)


@pytest.mark.spec("AT-75")
def test_corrected_fee_change_can_require_wait_but_mortgage_tolerance_can_preserve_accuracy():
    assert not decision(actual_apr=D("7.125"))
    assert decision(actual_apr=D("7.15"))
    assert not decision(actual_apr=D("7.15"), actual_finance_charge=D("10075"))
    assert not decision(actual_finance_charge=D("10075"), disclosed_apr=D("7.05"))
    assert decision(actual_finance_charge=D("10075"), disclosed_apr=D("6.99"))


def test_corrected_overstated_finance_charge_and_penalty_changes():
    assert not decision(
        actual_apr=D("6.5"),
        disclosed_apr=D("7"),
        actual_finance_charge=D("9900"),
        apr_from_disclosed_finance_charge=D("7"),
    )
    assert decision(actual_apr=D("7"), new_product="Adjustable Rate")
    assert decision(actual_apr=D("7"), new_penalty=True)
    assert not decision(actual_apr=D("7"), old_penalty=True, new_penalty=False)


def test_corrected_rejects_missing_corresponding_rate():
    with pytest.raises(ValueError, match="corresponding"):
        decision(actual_finance_charge=D("10075"), apr_from_disclosed_finance_charge=None)


def test_corrected_fee_only_uses_actual_schedule_to_calculate_both_rates():
    from los.calc.closing_disclosure_wait import aprs_for_prepaid_charges

    actual, corresponding = aprs_for_prepaid_charges(
        principal=D("1000"),
        payments=[D("100")] * 12,
        actual_prepaid_charge=D("150"),
        disclosed_prepaid_charge=D("0"),
        periods_per_year=12,
    )
    assert actual > corresponding
    assert decision(
        disclosed_apr=corresponding,
        actual_apr=actual,
        disclosed_finance_charge=D("200"),
        actual_finance_charge=D("350"),
        apr_from_disclosed_finance_charge=corresponding,
    )


def test_corrected_rejects_inconsistent_corresponding_rate_evidence():
    with pytest.raises(ValueError, match="corresponding"):
        decision(actual_finance_charge=D("10075"), apr_from_disclosed_finance_charge=D("7.3"))
    with pytest.raises(ValueError, match="corresponding"):
        decision(actual_finance_charge=D("10000"), apr_from_disclosed_finance_charge=D("7"))


def test_corrected_rounding_of_corresponding_apr_remains_accurate():
    assert not decision(
        disclosed_apr=D("7.123"),
        actual_apr=D("7.4"),
        actual_finance_charge=D("10075"),
        apr_from_disclosed_finance_charge=D("7.1234"),
    )
