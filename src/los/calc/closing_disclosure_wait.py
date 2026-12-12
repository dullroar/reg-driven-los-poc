"""Accuracy of a disclosed APR and corrected Closing Disclosure waiting periods.

Rates are percentage points. The corresponding rate must be calculated from the
actual payment schedule and disclosed finance charge, not inferred from a fee.
"""

from collections.abc import Sequence
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from los.calc.apr import apr_within_general_tolerance, dated_apr


def needs_corrected_wait(
    *,
    disclosed_apr: Decimal,
    actual_apr: Decimal,
    irregular: bool,
    disclosed_finance_charge: Decimal,
    actual_finance_charge: Decimal,
    apr_from_disclosed_finance_charge: Decimal | None,
    old_product: str,
    new_product: str,
    old_penalty: bool,
    new_penalty: bool,
) -> bool:
    """Apply 12 CFR 1026.19(f)(2)(ii) and 1026.22(a)(2)-(5)."""
    if not old_product or not new_product or type(old_penalty) is not bool or type(new_penalty) is not bool:
        raise ValueError("product and prepayment penalty evidence is required")
    values = (disclosed_apr, actual_apr, disclosed_finance_charge, actual_finance_charge)
    if any(not isinstance(value, Decimal) or not value.is_finite() for value in values):
        raise ValueError("finite decimal APR and finance charge evidence is required")
    if old_product != new_product or (not old_penalty and new_penalty):
        return True
    if apr_within_general_tolerance(disclosed_apr, actual_apr, irregular=irregular):
        return False
    # Section 1026.38(o)(2): a charge is accurate if it is overstated or
    # understated by no more than $100. The corresponding APR must use the
    # disclosed charge and the same terms as the actual transaction.
    if actual_finance_charge - disclosed_finance_charge > Decimal("100"):
        return True
    corresponding = apr_from_disclosed_finance_charge
    if not isinstance(corresponding, Decimal) or not corresponding.is_finite():
        raise ValueError("the APR corresponding to the disclosed finance charge is required")
    if (
        (disclosed_finance_charge < actual_finance_charge and corresponding > actual_apr)
        or (disclosed_finance_charge > actual_finance_charge and corresponding < actual_apr)
        or (disclosed_finance_charge == actual_finance_charge and corresponding != actual_apr)
    ):
        raise ValueError("the APR corresponding to the disclosed finance charge is inconsistent")
    if disclosed_apr == corresponding.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP):
        return False
    if disclosed_finance_charge < actual_finance_charge:
        return not (corresponding < disclosed_apr < actual_apr)
    if disclosed_finance_charge > actual_finance_charge:
        return not (actual_apr < disclosed_apr < corresponding)
    return True


def aprs_for_prepaid_charges(*, principal, payments, actual_prepaid_charge, disclosed_prepaid_charge, periods_per_year):
    """Calculate both APRs on one supported, regular actual payment schedule."""
    from los.calc.apr import appendix_j_rate

    amounts = (principal, actual_prepaid_charge, disclosed_prepaid_charge, *payments)
    if any(not isinstance(value, Decimal) or not value.is_finite() or value < 0 for value in amounts):
        raise ValueError("the payment schedule and prepaid charges need nonnegative decimal amounts")
    if not payments or principal <= max(actual_prepaid_charge, disclosed_prepaid_charge):
        raise ValueError("the payment schedule and amount financed need review")
    if not isinstance(periods_per_year, int) or isinstance(periods_per_year, bool) or periods_per_year <= 0:
        raise ValueError("the payment frequency needs review")
    flows = [(amount, index, Decimal(0)) for index, amount in enumerate(payments, 1) if amount]
    if not flows:
        raise ValueError("the payment schedule needs a positive payment")
    bracket = (Decimal("-0.5"), Decimal("10"))

    def rate(charge):
        return appendix_j_rate([(principal - charge, 0, Decimal(0))], flows, Decimal(periods_per_year), bracket)

    return rate(actual_prepaid_charge), rate(disclosed_prepaid_charge)


def dated_aprs_for_prepaid_charges(
    *,
    settlement_on: date,
    principal: Decimal,
    payments: Sequence[tuple[date, Decimal]],
    actual_prepaid_charge: Decimal,
    disclosed_prepaid_charge: Decimal,
) -> tuple[Decimal, Decimal]:
    """Use the same dated payments and vary only the documented prepaid finance charge."""
    if type(settlement_on) is not date or not payments:
        raise ValueError("The settlement date and dated payments are required.")
    values = (principal, actual_prepaid_charge, disclosed_prepaid_charge, *(amount for _, amount in payments))
    if any(not isinstance(value, Decimal) or not value.is_finite() for value in values):
        raise ValueError("The dated payments and prepaid finance charges need finite exact amounts.")
    first_day = payments[0][0]
    if (
        type(first_day) is not date
        or first_day <= settlement_on
        or any(
            type(day) is not date
            or day.day != first_day.day
            or day.year * 12 + day.month != first_day.year * 12 + first_day.month + offset
            or amount <= 0
            for offset, (day, amount) in enumerate(payments)
        )
    ):
        raise ValueError("Establish consecutive monthly payments after settlement.")
    if principal <= max(Decimal(0), actual_prepaid_charge, disclosed_prepaid_charge):
        raise ValueError("The dated amount financed must be positive.")

    def rate(charge: Decimal) -> Decimal:
        return dated_apr(settlement_on, [(settlement_on, principal - charge)], payments)

    return rate(actual_prepaid_charge), rate(disclosed_prepaid_charge)
