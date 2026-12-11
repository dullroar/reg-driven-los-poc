"""Tolerance calculations keep charge increases and group totals separate."""

from decimal import Decimal as D

import pytest

from los.calc.tolerance import Charge, calculate_tolerance


@pytest.mark.spec("077", "078")
def test_tolerance_official_refund_components():
    charges = [Charge(str(i), "zero", D("100"), D(str(100 + excess))) for i, excess in enumerate((30, 25, 25, 15))]
    charges.append(Charge("group", "ten_percent_aggregate", D("1000"), D("1190"), obtained=True))
    result = calculate_tolerance(charges, estimated_credits=D("0"), actual_credits=D("0"))
    assert result.zero_excess == D("95")
    assert result.group_excess == D("90")
    assert result.refund == D("185")


def test_tolerance_unobtained_and_unknown_service():
    charges = [
        Charge("pest", "ten_percent_aggregate", D("100"), D("0"), obtained=False),
        Charge("other", "ten_percent_aggregate", D("900"), D("1000"), obtained=True),
    ]
    assert calculate_tolerance(charges, estimated_credits=D("0"), actual_credits=D("0")).refund == D("10")
    charges[0] = Charge("pest", "ten_percent_aggregate", D("100"), D("0"))
    assert calculate_tolerance(charges, estimated_credits=D("0"), actual_credits=D("0")) is None


def test_tolerance_credits_and_prior_refund():
    result = calculate_tolerance([], estimated_credits=D("750"), actual_credits=D("500"), prior_refund=D("50"))
    assert result.credit_excess == D("250")
    assert result.refund == D("200")


@pytest.mark.parametrize(
    ("baseline", "final", "expected"),
    [
        ("1000", "1080", "0"),
        ("1000", "1010", "0"),
        ("1000", "1100", "0"),
        ("1000", "1100.01", "0.01"),
    ],
)
def test_tolerance_group_threshold(baseline, final, expected):
    result = calculate_tolerance(
        [Charge("group", "ten_percent_aggregate", D(baseline), D(final), obtained=True)],
        estimated_credits=D("0"),
        actual_credits=D("0"),
    )
    assert result.refund == D(expected)


def test_tolerance_zero_class_decreases_do_not_offset_increases():
    result = calculate_tolerance(
        [Charge("a", "zero", D("100"), D("250")), Charge("b", "zero", D("100"), D("0"))],
        estimated_credits=D("0"),
        actual_credits=D("0"),
    )
    assert result.refund == D("150")


def test_tolerance_rejects_duplicate_charge_identifiers():
    charge = Charge("a", "zero", D("1"), D("2"))
    with pytest.raises(ValueError):
        calculate_tolerance([charge, charge], estimated_credits=D("0"), actual_credits=D("0"))
