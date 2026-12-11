"""Evidence-based loan calculation primitives. Amounts remain unrounded."""

from dataclasses import dataclass
from decimal import Decimal

from los.spec import implements


@dataclass(frozen=True)
class FeeEvidence:
    """Facts used to classify one fee, including any creditor-retained portion."""

    amount: Decimal
    borrower_paid: bool | None = None
    cash_comparable_amount: Decimal | None = None
    required_for_credit: bool | None = None
    real_estate_service: bool | None = None
    real_estate_category: str | None = None
    real_estate_transaction: bool | None = None
    before_closing: bool | None = None
    bona_fide: bool | None = None
    reasonable: bool | None = None
    creditor_retained: Decimal | None = None
    retained_exclusion_supported: bool | None = None


@dataclass(frozen=True)
class FeeDecision:
    included_amount: Decimal | None
    reason: str
    evidence: FeeEvidence


@implements("050")
def classify_finance_charge(evidence: FeeEvidence) -> FeeDecision:
    """Return an amount only when the supplied facts support the decision."""
    zero = Decimal(0)
    if evidence.amount < zero or (
        evidence.creditor_retained is not None and not zero <= evidence.creditor_retained <= evidence.amount
    ):
        raise ValueError("Invalid fee or retained amount.")
    if evidence.borrower_paid is None:
        return FeeDecision(None, "Borrower payment evidence is missing.", evidence)
    if not evidence.borrower_paid:
        return FeeDecision(zero, "The borrower does not pay this fee.", evidence)
    if evidence.cash_comparable_amount is None:
        return FeeDecision(None, "Comparable cash transaction evidence is missing.", evidence)
    if not zero <= evidence.cash_comparable_amount <= evidence.amount:
        raise ValueError("Invalid comparable cash amount.")
    credit_amount = evidence.amount - evidence.cash_comparable_amount
    if not credit_amount:
        return FeeDecision(zero, "The fee is also imposed in a comparable cash transaction.", evidence)
    if evidence.required_for_credit is None:
        return FeeDecision(None, "Evidence that the charge is required for credit is missing.", evidence)
    if not evidence.required_for_credit:
        return FeeDecision(None, "Optional charge requires separate exclusion evidence.", evidence)
    if evidence.real_estate_service is None:
        return FeeDecision(None, "Real estate service evidence is missing.", evidence)
    if not evidence.real_estate_service:
        return FeeDecision(
            credit_amount,
            "The charge exceeds the comparable cash charge and is imposed as a condition of credit.",
            evidence,
        )
    categories = {"title", "document_preparation", "notary", "credit_report", "appraisal", "inspection", "escrow"}
    if evidence.real_estate_category not in categories or evidence.real_estate_transaction is None:
        return FeeDecision(None, "Qualifying real estate category and transaction evidence is missing.", evidence)
    if not evidence.real_estate_transaction:
        return FeeDecision(credit_amount, "The transaction does not qualify for the real estate exclusion.", evidence)
    if evidence.real_estate_category == "inspection" and evidence.before_closing is None:
        return FeeDecision(None, "Service timing evidence is missing.", evidence)
    if evidence.real_estate_category == "inspection" and not evidence.before_closing:
        return FeeDecision(credit_amount, "The service was not performed before closing.", evidence)
    if evidence.bona_fide is None or evidence.reasonable is None:
        return FeeDecision(None, "Bona fide and reasonable fee evidence is missing.", evidence)
    if not evidence.bona_fide or not evidence.reasonable:
        return FeeDecision(credit_amount, "The real estate exclusion is not established.", evidence)
    if evidence.creditor_retained is None:
        return FeeDecision(None, "Creditor retention evidence is missing.", evidence)
    if evidence.creditor_retained and evidence.retained_exclusion_supported is None:
        return FeeDecision(None, "Evidence for the retained portion is missing.", evidence)
    included = zero if evidence.retained_exclusion_supported else min(evidence.creditor_retained, credit_amount)
    return FeeDecision(
        included,
        "The qualifying real estate charge is excluded; the retained portion is assessed separately.",
        evidence,
    )


@dataclass(frozen=True)
class LoanCalculations:
    amount_financed: Decimal
    finance_charge: Decimal
    total_of_payments: Decimal
    total_interest_percentage: Decimal
    inputs: dict[str, Decimal]


@implements("050")
def loan_calculations(
    *,
    principal: Decimal,
    financed_non_finance: Decimal,
    prepaid_finance: Decimal,
    scheduled_principal: Decimal,
    scheduled_interest: Decimal,
    mortgage_insurance: Decimal,
    borrower_loan_costs: Decimal,
    specific_credits: Decimal,
    prepaid_interest: Decimal,
    additional_finance_charges: dict[str, Decimal] | None = None,
) -> LoanCalculations:
    """Calculate exact values.

    Prepaid finance includes prepaid interest. Loan costs exclude financed costs already in principal.
    """
    charges = additional_finance_charges or {}
    if any(not key or value < 0 for key, value in charges.items()):
        raise ValueError("Invalid additional finance charge.")
    values = {key: value for key, value in locals().copy().items() if isinstance(value, Decimal)}
    values.update({f"additional_finance_charges.{key}": value for key, value in charges.items()})
    if principal <= 0 or any(
        value < 0 for name, value in values.items() if name not in {"prepaid_interest", "prepaid_finance"}
    ):
        raise ValueError("Amounts must be nonnegative and principal must be positive.")
    if specific_credits > scheduled_principal + scheduled_interest + mortgage_insurance + borrower_loan_costs:
        raise ValueError("Specific credits exceed eligible borrower payments.")
    return LoanCalculations(
        principal + financed_non_finance - prepaid_finance,
        scheduled_interest + prepaid_finance + sum(charges.values(), Decimal(0)),
        scheduled_principal
        + scheduled_interest
        + prepaid_interest
        + mortgage_insurance
        + borrower_loan_costs
        - specific_credits,
        (scheduled_interest + prepaid_interest) * 100 / principal,
        values,
    )


@dataclass(frozen=True)
class ProjectedPayment:
    principal_and_interest: Decimal
    mortgage_insurance: Decimal
    exact_total: Decimal
    display_total: Decimal


@implements("050")
def projected_payment(principal_and_interest: Decimal, mortgage_insurance: Decimal) -> ProjectedPayment:
    """Keep exact amounts and add the separately rounded display lines."""
    from decimal import ROUND_HALF_UP

    if principal_and_interest < 0 or mortgage_insurance < 0:
        raise ValueError("Projected payments must not be negative.")
    unit = Decimal("1")
    return ProjectedPayment(
        principal_and_interest,
        mortgage_insurance,
        principal_and_interest + mortgage_insurance,
        principal_and_interest.quantize(unit, ROUND_HALF_UP) + mortgage_insurance.quantize(unit, ROUND_HALF_UP),
    )


@dataclass(frozen=True)
class RatePeriod:
    start_month: int
    annual_rate: Decimal
    index: Decimal | None = None
    margin: Decimal | None = None
    periodic_cap: Decimal | None = None
    index_source: str | None = None
    index_verified: bool = False


@dataclass(frozen=True)
class PaymentRow:
    month: int
    rate: Decimal
    payment: Decimal
    interest: Decimal
    balance: Decimal


@implements("050")
def payment_path(principal: Decimal, term_months: int, rates: list[RatePeriod]) -> list[PaymentRow]:
    """Amortize monthly on a documented rate path. Later rates need index and cap evidence."""
    if principal <= 0 or term_months <= 0 or not rates or rates[0].start_month != 1:
        raise ValueError("A principal, term, and first rate are required.")
    if any(p.start_month < 1 or p.start_month > term_months or p.annual_rate < 0 for p in rates):
        raise ValueError("Invalid rate period.")
    if [p.start_month for p in rates] != sorted(set(p.start_month for p in rates)):
        raise ValueError("Rate periods must be ordered and distinct.")
    for previous, period in zip(rates, rates[1:], strict=False):
        if (
            period.index is None
            or period.margin is None
            or not period.index_source
            or not period.index_source.strip()
            or not period.index_verified
        ):
            raise ValueError("Each adjustment needs index and margin evidence.")
        expected = period.index + period.margin
        if period.periodic_cap is not None:
            if period.periodic_cap < 0:
                raise ValueError("Invalid rate cap.")
            expected = max(
                previous.annual_rate - period.periodic_cap, min(expected, previous.annual_rate + period.periodic_cap)
            )
        if period.annual_rate != expected:
            raise ValueError("Adjusted rate does not match index, margin and cap.")
    return amortize_rate_path(principal, term_months, rates)


def amortize_rate_path(principal: Decimal, term_months: int, rates: list[RatePeriod]) -> list[PaymentRow]:
    """Amortize an already validated rate path."""
    from decimal import localcontext

    with localcontext() as context:
        context.prec = 50
        balance = principal
        rows = []
        rate_periods = {p.start_month: p for p in rates}
        payment = Decimal(0)
        period = rates[0]
        for month in range(1, term_months + 1):
            if month in rate_periods:
                period = rate_periods[month]
                rate = period.annual_rate / Decimal(1200)
                remaining = term_months - month + 1
                payment = balance / remaining if not rate else balance * rate / (1 - (1 + rate) ** -remaining)
            interest = balance * rate
            balance = balance + interest - payment
            rows.append(PaymentRow(month, period.annual_rate, payment, interest, balance))
        return rows
