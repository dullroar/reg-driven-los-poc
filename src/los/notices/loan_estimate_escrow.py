"""The Loan Estimate's itemized initial escrow payments, separate from the aggregate adjustment."""

from collections import defaultdict
from decimal import Decimal, InvalidOperation

from los.calc.escrow import Charge
from los.calc.loan_estimate import cost_subtotal
from los.errors import FactError
from los.spec import implements

_CATEGORIES = {
    "homeowners_insurance": ("insurance", "Homeowner's Insurance"),
    "property_tax": ("tax", "Property Taxes"),
    "flood_insurance": ("insurance", "Flood Insurance"),
    "assessment": ("assessment", "Assessments"),
}


@implements("N-08")
def initial_escrow_disclosure(charges: tuple[Charge, ...], periodic_total: Decimal, line_items: object) -> dict:
    """Reconcile documented initial collection terms with the sourced annual charge inventory.

    The T07 aggregate deposit is intentionally not an input or a printed line.
    Different collection months require documented inputs, even when a charge is
    funded by monthly payments only and collects zero months at closing.
    """
    if not isinstance(line_items, list) or not line_items:
        raise FactError("Initial Escrow Payment: establish the monthly amount and collection months for each charge.")
    annual = defaultdict(Decimal)
    for charge in charges:
        annual[charge.kind] += charge.amount

    values = {}
    annual_by_kind = defaultdict(Decimal)
    for item in line_items:
        if not isinstance(item, dict) or set(item) != {"category", "monthly_amount", "months_at_closing"}:
            raise FactError("Initial Escrow Payment: each line needs a category, monthly amount and collection months.")
        category = item["category"]
        if not isinstance(category, str) or category not in _CATEGORIES or category in values:
            raise FactError("Initial Escrow Payment: each line needs a unique supported category.")
        kind, name = _CATEGORIES[category]
        months = item["months_at_closing"]
        if type(months) is not int or not 0 <= months <= 12:
            raise FactError(f"Initial Escrow Payment: establish the whole collection months for {name}.")
        try:
            raw = item["monthly_amount"]
            if not isinstance(raw, (str, int, Decimal)) or isinstance(raw, bool):
                raise ValueError
            monthly = Decimal(raw)
            if not monthly.is_finite() or monthly <= 0 or monthly != monthly.quantize(Decimal("0.01")):
                raise ValueError
        except (InvalidOperation, ValueError) as error:
            raise FactError(f"Initial Escrow Payment: establish the exact monthly cents for {name}.") from error
        annual_by_kind[kind] += 12 * monthly
        values[category] = (monthly, months)

    exact_monthly = sum((item[0] for item in values.values()), Decimal(0))
    if annual != annual_by_kind or exact_monthly != periodic_total:
        raise FactError("Initial Escrow Payment: itemized amounts must reconcile to the sourced annual escrow charges.")
    lines = []
    for category, (_, name) in _CATEGORIES.items():
        if category not in values:
            continue
        monthly, months = values[category]
        if not months:
            continue
        exact = monthly * months
        lines.append(
            {
                "category": category,
                "name": name,
                "monthly": monthly,
                "months": months,
                "amount": exact,
                "display_amount": cost_subtotal([exact]),
            }
        )
    return {
        "lines": lines,
        "monthly_exact": exact_monthly,
        "monthly_by_category": {category: item[0] for category, item in values.items()},
        "exact_total": sum((line["amount"] for line in lines), Decimal(0)),
        "display_total": sum((line["display_amount"] for line in lines), Decimal(0)),
    }
