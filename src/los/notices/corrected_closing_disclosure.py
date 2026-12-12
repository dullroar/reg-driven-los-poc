"""Make a corrected-CD waiting decision from supported exact evidence."""

from datetime import date
from decimal import Decimal, InvalidOperation

from los.calc.closing_disclosure_wait import dated_aprs_for_prepaid_charges, needs_corrected_wait


def corrected_wait_decision(previous, actual):
    """Compare one disclosed CD with one actual same-schedule fee change.

    Evidence authority and chronology are checked by the caller. Changes to
    the payment schedule require a separate calculation and are not inferred.
    """
    if not previous.get("credit_request_id") or previous.get("credit_request_id") != actual.get("credit_request_id"):
        raise ValueError("The disclosures must belong to the same request.")
    try:
        old_product, new_product = previous["product"], actual["product"]
        old_penalty, new_penalty = previous["prepayment_penalty"], actual["prepayment_penalty"]
        if not isinstance(old_product, str) or not old_product or not isinstance(new_product, str) or not new_product:
            raise ValueError("The products need documented evidence.")
        if type(old_penalty) is not bool or type(new_penalty) is not bool:
            raise ValueError("The prepayment penalty needs documented evidence.")
        if old_product != new_product or (not old_penalty and new_penalty):
            return {"new_wait_required": True, "actual_apr": None, "corresponding_apr": None}
        if any(previous[key] != actual[key] for key in ("loan_amount", "settlement_on", "payments")):
            raise ValueError("A changed payment schedule needs review.")
        old_charge, new_charge = Decimal(previous["finance_charge"]), Decimal(actual["finance_charge"])
        old_prepaid, new_prepaid = (
            Decimal(previous["prepaid_finance_charge"]),
            Decimal(actual["prepaid_finance_charge"]),
        )
        if new_charge - old_charge != new_prepaid - old_prepaid:
            raise ValueError("The finance charge change needs supported allocation evidence.")
        payments = [(date.fromisoformat(day), Decimal(amount)) for day, amount in actual["payments"]]
        actual_apr, corresponding = dated_aprs_for_prepaid_charges(
            settlement_on=date.fromisoformat(actual["settlement_on"]),
            principal=Decimal(actual["loan_amount"]),
            payments=payments,
            actual_prepaid_charge=new_prepaid,
            disclosed_prepaid_charge=old_prepaid,
        )
        wait = needs_corrected_wait(
            disclosed_apr=Decimal(previous["apr"]),
            actual_apr=actual_apr,
            irregular=actual["irregular"],
            disclosed_finance_charge=old_charge,
            actual_finance_charge=new_charge,
            apr_from_disclosed_finance_charge=corresponding,
            old_product=previous["product"],
            new_product=actual["product"],
            old_penalty=previous["prepayment_penalty"],
            new_penalty=actual["prepayment_penalty"],
        )
    except (KeyError, TypeError, InvalidOperation) as exc:
        raise ValueError("The corrected disclosure needs complete exact evidence.") from exc
    return {"new_wait_required": wait, "actual_apr": actual_apr, "corresponding_apr": corresponding}
