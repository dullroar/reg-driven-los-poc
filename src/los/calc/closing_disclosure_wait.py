"""Accuracy of a disclosed APR and corrected Closing Disclosure waiting periods.

Rates are percentage points. The corresponding rate must be calculated from the
actual payment schedule and disclosed finance charge, not inferred from a fee.
"""

from decimal import Decimal

from los.calc.apr import apr_within_general_tolerance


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
    if disclosed_apr == corresponding:
        return False
    if disclosed_finance_charge < actual_finance_charge:
        return not (corresponding < disclosed_apr < actual_apr)
    if disclosed_finance_charge > actual_finance_charge:
        return not (actual_apr < disclosed_apr < corresponding)
    return True
