from decimal import Decimal as D

import pytest

from los.calc.mapr_draft import Charge, assess_mapr
from los.calc.mapr_wrapper_private import Fee, quote


def assess(payment, *, charges=(), proof=True):
    return assess_mapr(
        amount_advanced=D("1000000"),
        payments=[D(payment)],
        charges=charges,
        schedule_verified=proof,
        charges_complete=True,
    )


@pytest.mark.parametrize(
    ("payment", "expected"), [("1029999.60", "below"), ("1030000", "at_limit"), ("1030000.40", "above")]
)
def test_mapr_exact_boundary_not_rounded(payment, expected):
    assert assess(payment).status == expected


def test_mapr_fee_changes_result_and_unresolved_fee_requires_review():
    assert assess("1030000").status == "at_limit"
    assert assess("1030000", charges=[Charge(D("1"), "included_prepaid", "documented")]).status == "above"
    assert assess("1030000", charges=[Charge(D("1"), "unknown", "documented")]).status == "review"
    assert assess("1030000", charges=[Charge(D("1"), "included_prepaid", "")]).status == "review"
    assert assess("1030000", proof=False).status == "review"


def test_mapr_unsupported_invalid_and_multi_advance_require_review():
    assert (
        assess_mapr(
            amount_advanced=D("100"),
            payments=[D("102")],
            charges=[],
            schedule_verified=True,
            charges_complete=True,
            periods_per_year=4,
        ).status
        == "review"
    )
    assert (
        assess_mapr(
            amount_advanced=D("NaN"), payments=[D("102")], charges=[], schedule_verified=True, charges_complete=True
        ).status
        == "review"
    )
    assert (
        assess_mapr(
            amount_advanced=D("100"), payments=[D("0")], charges=[], schedule_verified=True, charges_complete=True
        ).status
        == "review"
    )


def test_mapr_unproven_charge_inventory_is_review():
    assert (
        assess_mapr(amount_advanced=D("100"), payments=[D("103")], charges=[], schedule_verified=True).status
        == "review"
    )


@pytest.mark.spec("AT-57", "242")
@pytest.mark.parametrize(
    ("principal", "payment", "display", "expected"),
    (
        ("120000.00", "123600.00", "36.000", "at_limit"),
        ("120000.00", "123600.10", "36.001", "above"),
        ("300000.00", "309000.10", "36.000", "above"),  # Exact unrounded rate is 36.0004%.
    ),
)
def test_mla_mapr_official_bound_is_compared_before_display(principal, payment, display, expected):
    result = quote("A", D(principal), [D(payment)], [], schedule_verified=True, fees_complete=True)
    assert result.status == expected
    assert result.display_percent == D(display)


@pytest.mark.parametrize(
    ("fee_amount", "expected", "display"), [("100.00", "above", "39.653"), ("75.00", "below", "33.240")]
)
def test_mla_mapr_prepaid_application_fee_example(fee_amount, expected, display):
    fee = Fee("F1", "A", "application_fee", D(fee_amount), "reviewed check", True, True, "prepaid_from_proceeds")
    result = quote(
        "A",
        D("1500.00"),
        [D("261.05")] * 6,
        [fee],
        schedule_verified=True,
        fees_complete=True,
        lender_is_federal_credit_union_or_insured_depository=False,
        lender_source_id="fictional charter",
    )
    assert result.status == expected
    assert result.display_percent == D(display)
