"""Reconcile Closing Disclosure costs by payer and payment time."""

from decimal import Decimal, InvalidOperation

from los.spec import implements

_CENTS = Decimal("0.01")
_COLUMNS = ("borrower_at", "borrower_before", "seller_at", "seller_before", "others")
_LOAN_SECTIONS = ("f1", "f2", "f3")
_OTHER_SECTIONS = ("g1", "g2", "g3", "g4")
_FIELDS = {"fee_id", "section", "label", "amount", "paid"}


def _money(value: object, label: str) -> Decimal:
    try:
        if not isinstance(value, (Decimal, str, int)) or isinstance(value, bool):
            raise ValueError
        amount = Decimal(value)
        if not amount.is_finite() or amount != amount.quantize(_CENTS):
            raise ValueError
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Enter {label} in exact whole cents.") from exc
    return amount.quantize(_CENTS)


@implements("N-08")
def closing_cost_allocations(charges: list[dict], *, general_lender_credits: object) -> dict:
    """Keep the actual charge totals and the five paid columns for a documented inventory."""
    if not isinstance(charges, list):
        raise ValueError("Enter the documented closing cost inventory.")
    general = _money(general_lender_credits, "general lender credits")
    if general < 0:
        raise ValueError("General lender credits must be a nonnegative amount.")
    totals = {
        group: dict.fromkeys(_COLUMNS, Decimal("0.00")) for group in ("loan_costs", "other_costs", "closing_costs")
    }
    lines = []
    seen = set()
    for row in charges:
        if not isinstance(row, dict) or not _FIELDS <= row.keys() <= _FIELDS | {"kind", "others_name"}:
            raise ValueError("Each closing cost needs an identity, section, label, amount and payer allocation.")
        fee = row["fee_id"]
        if not isinstance(fee, str) or not fee.strip() or fee in seen:
            raise ValueError("Each closing cost needs a unique fee identity.")
        seen.add(fee)
        section, label = row["section"], row["label"]
        if section not in (*_LOAN_SECTIONS, *_OTHER_SECTIONS) or not isinstance(label, str) or not label.strip():
            raise ValueError(f"Identify the disclosure section and label for closing cost {fee}.")
        kind = row.get("kind")
        if kind is not None and (kind, section) not in {("prepaid_interest", "g2"), ("initial_escrow", "g3")}:
            raise ValueError(f"Identify the supported cost kind for closing cost {fee}.")
        paid = row["paid"]
        if not isinstance(paid, dict) or set(paid) != set(_COLUMNS):
            raise ValueError(f"Establish each payer and payment time for closing cost {fee}.")
        amounts = {column: _money(paid[column], f"{fee} allocation for {column}") for column in _COLUMNS}
        if any(value < 0 for value in amounts.values()) and (
            kind != "prepaid_interest" or any(amounts[column] != 0 for column in _COLUMNS[1:])
        ):
            raise ValueError(f"Closing cost {fee} has an unsupported negative payer allocation.")
        amount = _money(row["amount"], f"the amount of {fee}")
        if amount != sum(amounts.values()):
            raise ValueError(f"Closing cost {fee} does not match its allocations.")
        others_name = row.get("others_name", "")
        if amounts["others"] and (not isinstance(others_name, str) or not others_name.strip()):
            raise ValueError(f"Identify the other paying party for closing cost {fee}.")
        group = "loan_costs" if section in _LOAN_SECTIONS else "other_costs"
        for column, value in amounts.items():
            totals[group][column] += value
            totals["closing_costs"][column] += value
        line = {"fee_id": fee, "section": section, "label": label, "amount": amount, "paid": amounts}
        if others_name:
            line["others_name"] = others_name
        if kind:
            line["kind"] = kind
        lines.append(line)
    paid_before = totals["closing_costs"]["borrower_before"]
    return {
        "lines": lines,
        "totals": totals,
        "general_lender_credits": general,
        "borrower_paid_before": paid_before,
        "borrower_closing_costs": totals["closing_costs"]["borrower_at"] + paid_before - general,
    }


@implements("N-08")
def closing_cost_references(estimate: dict, allocation: dict, *, specific_lender_credits: Decimal) -> tuple[str, ...]:
    """Identify actual cost changes using the amounts saved with the delivered estimate."""
    alternative = estimate["alternative_cash_table"]
    if type(alternative) is not bool:
        raise ValueError("The delivered Loan Estimate needs its cash-to-close table type.")
    estimated_total = _money(estimate["cash_to_close"]["closing_costs"], "estimated closing costs")
    if alternative:
        estimated_total = -estimated_total
    if estimated_total == allocation["borrower_closing_costs"]:
        return ()

    def estimate_sections(sections: tuple[str, ...]) -> Decimal:
        return sum(_money(estimate["costs"][section]["exact_total"], f"estimated {section}") for section in sections)

    loan_costs = estimate_sections(_LOAN_SECTIONS)
    other_costs = estimate_sections(_OTHER_SECTIONS)
    for key, amount in (("prepaid_interest", "amount"), ("initial_escrow", "exact_total")):
        if key in estimate:
            other_costs += _money(estimate[key][amount], f"estimated {key.replace('_', ' ')}")
    estimated_credits = sum(
        _money(estimate.get(key, 0), key.replace("_", " "))
        for key in ("specific_lender_credits", "general_lender_credits")
    )
    if loan_costs + other_costs - estimated_credits != estimated_total:
        raise ValueError("The delivered Loan Estimate cost sections do not match its exact total.")

    def borrower_costs(group: str) -> Decimal:
        totals = allocation["totals"][group]
        return totals["borrower_at"] + totals["borrower_before"]

    references = []
    if loan_costs != borrower_costs("loan_costs"):
        references.append("Total Loan Costs")
    if other_costs != borrower_costs("other_costs"):
        references.append("Total Other Costs")
    if estimated_credits != allocation["general_lender_credits"] + specific_lender_credits:
        references.append("Lender Credits")
    if not references:
        raise ValueError("The changed total closing costs need reconciled section amounts.")
    return tuple(references)
