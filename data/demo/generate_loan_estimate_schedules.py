"""Refresh the five fictional fixed-purchase disclosure schedules, not the executed terms."""

import argparse
import json
from datetime import date
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal, localcontext
from pathlib import Path

CASES = (
    "07-closing.json",
    "08-booked-home.json",
    "13-flood-no-insurance.json",
    "16-hpml.json",
    "20-sample-loan.json",
)
PORTFOLIO = Path(__file__).resolve().parent / "portfolio"
CENT = Decimal("0.01")


def add_months(day: date, count: int) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 + count, 12)
    return date(year, month + 1, 1)


def payload(steps: list[dict], pricing: dict) -> dict:
    (request,) = (step["body"]["facts"] for step in steps if step["op"] == "applications.add_credit_request")
    (dates,) = (
        values for step in steps if "expected_closing_date" in (values := step.get("body", {}).get("values", {}))
    )
    terms = pricing["body"]["terms"]
    principal = Decimal(request["requested_amount"])
    rate = Decimal(terms["note_rate"])
    term = int(request["term_months"])
    first = date.fromisoformat(dates["first_payment_date"])
    maturity = date.fromisoformat(dates["maturity_date"])
    settlement = date.fromisoformat(dates["expected_closing_date"])
    scheduled_accrual = add_months(first, -1)
    assert request["payment_frequency"] == "monthly" and first.day == 1
    assert terms["rate_type"] == "fixed" and terms["accrual_basis"] == "actual_365"
    assert add_months(first, term - 1) == maturity and settlement < scheduled_accrual
    assert not any(step["op"].startswith("fees.") for step in steps[: steps.index(pricing)])
    with localcontext() as ctx:
        ctx.prec = 50
        month_rate = rate / 1200
        monthly = (principal * month_rate / (1 - (1 + month_rate) ** -term)).quantize(CENT, ROUND_CEILING)
        actual_stub = (principal * rate / 36500 * (scheduled_accrual - settlement).days).quantize(CENT, ROUND_HALF_UP)
        schedule, dated = [], []
        balance = principal
        for offset in range(term):
            interest = (balance * month_rate).quantize(CENT, ROUND_HALF_UP)
            paid_principal = (monthly - interest) if offset < term - 1 else balance
            assert 0 < paid_principal <= balance
            balance -= paid_principal
            schedule.append({"principal": str(paid_principal), "interest": str(interest), "mortgage_insurance": "0"})
            dated.append({"date": add_months(first, offset).isoformat(), "amount": str(paid_principal + interest)})
        assert balance == 0
        for step in steps:
            if step["op"] == "decisions.record":
                approved = step["body"]["approved_terms"]["{request}"]
                assert Decimal(approved["payment_amount"]) == monthly
    return {
        "calculation_evidence": {
            "source": "Fictional equal-month disclosure worksheet, with documented ACT/365 stub interest",
            "regular_monthly_timing": True,
            "prepaid_interest": str(actual_stub),
            "prepaid_interest_details": {
                "source": "Fictional estimated settlement and first scheduled interest accrual worksheet",
                "settlement_on": settlement.isoformat(),
                "scheduled_accrual_on": scheduled_accrual.isoformat(),
            },
            "fee_allocations": [],
            "specific_credits": [],
            "schedule": schedule,
        },
        "apr_schedule": {
            "source": "Same fictional settlement worksheet and monthly scheduled payments",
            "note_rate": str(rate),
            "term_months": term,
            "payment_frequency": "monthly",
            "all_finance_charges_prepaid": True,
            "prepaid_finance_charges": str(actual_stub),
            "finance_start": settlement.isoformat(),
            "advances": [
                {"date": settlement.isoformat(), "gross": str(principal), "net": str(principal - actual_stub)}
            ],
            "payments": dated,
        },
    }


def refresh(path: Path) -> str:
    original = path.read_text(encoding="utf-8")
    steps = json.loads(original)
    # A file can price the loan again after the decision, with no terms.
    # The schedule goes on the step that sets the rate.
    (pricing,) = (step for step in steps if step["op"] == "applications.price" and "note_rate" in step["body"]["terms"])
    additions = payload(steps, pricing)
    pricing["body"]["terms"].update({key: json.dumps(value, separators=(",", ":")) for key, value in additions.items()})
    output = original.splitlines(keepends=True)
    (index,) = (i for i, line in enumerate(output) if '"op": "applications.price"' in line and '"note_rate"' in line)
    output[index] = "  " + json.dumps(pricing, ensure_ascii=False) + ",\n"
    return "".join(output)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check for stale inputs without rewriting them")
    args = parser.parse_args(argv)
    for name in CASES:
        path = PORTFOLIO / name
        value = refresh(path)
        if args.check:
            if value != path.read_text(encoding="utf-8"):
                raise SystemExit(f"{name}: stale Loan Estimate pricing schedule")
        else:
            path.write_text(value, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
