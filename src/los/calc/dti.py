"""General ability-to-repay payment and debt-to-income calculation."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from los.spec import implements

CENT = Decimal("0.01")


def _number(value):
    try:
        if isinstance(value, (bool, float)):
            raise ValueError
        number = Decimal(str(value))
        if not number.is_finite() or number < 0:
            raise ValueError
        return number
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Amounts and rates must be nonnegative decimal values.") from None


def _money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _payment(principal, annual_rate, months):
    if months <= 0 or months != int(months):
        raise ValueError("The amortization term must be whole positive months.")
    rate = annual_rate / 12
    if not rate:
        return principal / months
    return principal * rate / (1 - (1 + rate) ** -int(months))


def maximum_qm_rate(start_months, high_rates):
    """Use the contractual rate path through the first 60 regular monthly due dates.

    Month 1 is the first regular payment. Month 61 is its five-year anniversary.
    High rates from the pricing worksheet are percentage points.
    """
    if not start_months or any(type(month) is not int or month < 1 for month in start_months):
        raise ValueError("The contractual rate dates need positive monthly positions.")
    if start_months[0] != 1 or start_months != sorted(set(start_months)):
        raise ValueError("The rate path needs one entry per change in order, beginning at the first payment.")
    return max(_number(rate) / 100 for month, rate in zip(start_months, high_rates, strict=True) if month <= 60)


@implements("038")
def calculate(data):
    """Calculate with recorded inputs; incomplete evidence cannot yield a ratio."""
    loan = data.get("loan") or {}
    exclusions = []
    complete = data.get("income_complete") is True and data.get("debt_complete") is True
    payment = None
    try:
        if not loan.get("source") or loan.get("verification") != "verified":
            raise ValueError("The covered payment terms need verified source evidence.")
        kind = loan.get("type")
        if kind == "balloon":
            if type(loan.get("higher_priced")) is not bool or loan.get("schedule_basis") != (
                "full_schedule" if loan.get("higher_priced") else "first_five_years"
            ):
                raise ValueError("A balloon needs its price status and the applicable schedule basis.")
            payment = _number(loan["scheduled_max_payment"])
        elif kind in {"amortizing", "interest_only", "negative_amortization"}:
            principal = _number(loan["maximum_balance"] if kind == "negative_amortization" else loan["principal"])
            rate = max(_number(loan["introductory_rate"]), _number(loan["fully_indexed_rate"]))
            months = _number(loan["term_months"] if kind == "amortizing" else loan["remaining_months"])
            payment = _payment(principal, rate, months)
        else:
            raise ValueError("The covered loan type is missing or unsupported.")
    except (KeyError, ValueError) as exc:
        complete = False
        exclusions.append(f"Covered payment unresolved: {exc}")

    totals = {"income": Decimal(0), "debts": Decimal(0)}
    components = {}
    for group in ("income", "debts"):
        components[group] = []
        for item in data.get(group, []):
            reason = None
            try:
                if not item.get("description") or not item.get("source"):
                    raise ValueError("description or source missing")
                allowed = {"verified"} if group == "income" else {"verified", "application_disclosed"}
                if item.get("verification") not in allowed:
                    raise ValueError("source is not verified" if group == "income" else "debt evidence is unresolved")
                months = _number(item["months"])
                if months <= 0:
                    raise ValueError("period must be positive")
                monthly = _number(item["amount"]) / months
                totals[group] += monthly
            except (KeyError, ValueError) as exc:
                monthly = None
                reason = str(exc)
                exclusions.append(f"{group}: {item.get('description', 'unnamed')}: {reason}")
                if group == "debts":
                    complete = False
            components[group].append(
                {**item, "monthly_amount": _money(monthly) if monthly is not None else None, "exclusion_reason": reason}
            )
    if totals["income"] <= 0:
        complete = False
        exclusions.append("Verified monthly income is missing or nonpositive.")
    if data.get("income_complete") is not True or data.get("debt_complete") is not True:
        exclusions.append("The income or debt inventory is not confirmed complete.")
    income = _money(totals["income"])
    raw_debt = totals["debts"] + payment if payment is not None else None
    debt = _money(raw_debt) if raw_debt is not None else None
    return {
        "status": "complete" if complete else "incomplete",
        "covered_payment": _money(payment) if payment is not None else None,
        "monthly_income": income,
        "monthly_debt": debt,
        "dti_percent": _money(raw_debt / totals["income"] * 100) if complete and raw_debt is not None else None,
        "residual_income": _money(totals["income"] - raw_debt) if complete and raw_debt is not None else None,
        "income_components": components["income"],
        "debt_components": components["debts"],
        "exclusions": exclusions,
    }
