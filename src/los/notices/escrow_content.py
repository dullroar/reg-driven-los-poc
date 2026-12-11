"""Build the initial escrow statement from a recorded account."""

from datetime import date
from decimal import Decimal

from los.calc.escrow import estimate_escrow, sourced_charge


def statement_content(account):
    payload = account.payload
    charges = [sourced_charge(item) for item in payload["charges"]]
    limits = {key: Decimal(value) for key, value in payload["limits"].items()}
    estimate = estimate_escrow(date.fromisoformat(payload["first_payment_date"]), charges, **limits)
    return {
        "mortgage_payment": payload["mortgage_payment"],
        "monthly_escrow": str(estimate.monthly),
        "charges": payload["charges"],
        "cushion": str(estimate.cushion),
        "initial_deposit": str(estimate.initial_deposit),
        "trial_balance": [
            {"month": row.month.isoformat(), "disbursement": str(row.disbursement), "balance": str(row.balance)}
            for row in estimate.trial_balance
        ],
    }
