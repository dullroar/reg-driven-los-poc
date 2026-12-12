"""T06 calculations use explicit evidence and retain exact amounts."""

from decimal import Decimal as D

import pytest

from los.calc.loan_calculations import FeeEvidence, classify_finance_charge, loan_calculations


@pytest.mark.spec("050")
def test_finance_charge_requires_evidence_and_splits_retention():
    missing = classify_finance_charge(FeeEvidence(amount=D("200")))
    assert missing.included_amount is None
    assert missing.reason
    excluded = classify_finance_charge(
        FeeEvidence(amount=D("200"), borrower_paid=True, cash_comparable_amount=D("200"))
    )
    assert excluded.included_amount == D("0")
    assert excluded.reason
    partial = classify_finance_charge(
        FeeEvidence(
            amount=D("200"),
            borrower_paid=True,
            cash_comparable_amount=D("0"),
            required_for_credit=True,
            real_estate_service=True,
            real_estate_category="appraisal",
            real_estate_transaction=True,
            before_closing=True,
            bona_fide=True,
            reasonable=True,
            creditor_retained=D("25"),
            retained_exclusion_supported=False,
        )
    )
    assert partial.included_amount == D("25")
    assert partial.reason


@pytest.mark.spec("050")
def test_amount_financed_total_of_payments_and_total_interest():
    result = loan_calculations(
        principal=D("2500"),
        financed_non_finance=D("0"),
        prepaid_finance=D("40"),
        scheduled_principal=D("2500"),
        scheduled_interest=D("200"),
        mortgage_insurance=D("30"),
        borrower_loan_costs=D("50"),
        specific_credits=D("10"),
        prepaid_interest=D("-5"),
    )
    assert result.amount_financed == D("2460")
    assert result.finance_charge == D("240")
    assert result.total_of_payments == D("2765")
    assert result.total_interest_percentage == D("7.8")


@pytest.mark.spec("AT-72")
@pytest.mark.parametrize(("principal", "financed"), [("2500", "2460"), ("2540", "2500")])
def test_amount_financed_deducts_prepaid_charge_for_cash_and_financed_fees(principal, financed):
    result = loan_calculations(
        principal=D(principal),
        financed_non_finance=D("0"),
        prepaid_finance=D("40"),
        scheduled_principal=D(principal),
        scheduled_interest=D("200"),
        mortgage_insurance=D("0"),
        borrower_loan_costs=D("0"),
        specific_credits=D("0"),
        prepaid_interest=D("40"),
    )
    assert result.amount_financed == D(financed)
    assert result.finance_charge == D("240")
    assert result.total_of_payments == D(principal) + D("240")


@pytest.mark.spec("050")
def test_finance_charge_comparable_cash_and_unpaid_fee_components():
    partial = classify_finance_charge(
        FeeEvidence(
            amount=D("200"),
            borrower_paid=True,
            cash_comparable_amount=D("80"),
            required_for_credit=True,
            real_estate_service=False,
        )
    )
    assert partial.included_amount == D("120")
    result = loan_calculations(
        principal=D("2500"),
        financed_non_finance=D("0"),
        prepaid_finance=D("40"),
        scheduled_principal=D("2500"),
        scheduled_interest=D("200"),
        mortgage_insurance=D("30"),
        borrower_loan_costs=D("50"),
        specific_credits=D("10"),
        prepaid_interest=D("-5"),
        additional_finance_charges={"mortgage_insurance": D("30"), "fee-1": D("20")},
    )
    assert result.finance_charge == D("290")
    assert result.amount_financed == D("2460")


@pytest.mark.spec("050", "AT-64")
def test_projected_payment_prints_rounded_lines_without_losing_exact_evidence():
    from los.calc.loan_calculations import projected_payment

    projection = projected_payment(D("2000.49"), D("163.80"))
    assert projection.principal_and_interest == D("2000.49")
    assert projection.mortgage_insurance == D("163.80")
    assert projection.exact_total == D("2164.29")
    assert projection.display_total == D("2164")
    official = projected_payment(D("2000.49"), D("164.49"))
    assert official.mortgage_insurance == D("164.49")
    assert official.exact_total == D("2164.98")
    assert official.display_total == D("2164")


@pytest.mark.spec("050")
def test_projected_fixed_and_adjustable_rate_paths():
    from los.calc.loan_calculations import RatePeriod, payment_path

    fixed = payment_path(D("1200"), 24, [RatePeriod(1, D("0"))])
    assert fixed[0].payment == D("50")
    assert sum(row.interest for row in fixed) == D("0")
    arm = payment_path(
        D("1200"),
        24,
        [RatePeriod(1, D("0")), RatePeriod(13, D("12"), D("9"), D("3"), D("12"), "published index", True)],
    )
    assert arm[0].payment == D("50")
    assert arm[12].payment.quantize(D("0.01")) == D("53.31")
    assert sum(row.interest for row in arm).quantize(D("0.01")) == D("39.71")
    with pytest.raises(ValueError, match="index"):
        payment_path(D("1200"), 24, [RatePeriod(1, D("0")), RatePeriod(13, D("12"))])


@pytest.mark.spec("050", "AT-68")
@pytest.mark.parametrize(
    ("payments", "expected_charge", "expected_apr"),
    [
        ([D("804.62")] * 12 + [D("1025.31")] * 348, D("266463.32"), D("11.630")),
        ([D("804.62")] * 12 + [D("950.09")] * 12 + [D("1024.34")] * 336, D("265234.76"), D("11.530")),
    ],
)
def test_finance_charge_official_scheduled_payments(payments, expected_charge, expected_apr):
    from los.calc.apr import apr

    principal = D("100000")
    interest = sum(payments) - principal
    result = loan_calculations(
        principal=principal,
        financed_non_finance=D("0"),
        prepaid_finance=D("0"),
        scheduled_principal=principal,
        scheduled_interest=interest,
        mortgage_insurance=D("0"),
        borrower_loan_costs=D("0"),
        specific_credits=D("0"),
        prepaid_interest=D("0"),
    )
    assert result.finance_charge == expected_charge
    assert result.total_of_payments == principal + expected_charge
    assert apr(principal, payments).quantize(D("0.01")) == expected_apr.quantize(D("0.01"))
