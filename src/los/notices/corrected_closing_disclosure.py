"""Make a corrected-CD waiting decision from supported exact evidence."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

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


def verified_dated_wait_snapshot(request_id, settlement, projection, executed, schedule, calculation, disclosed_apr):
    """Reconcile a narrow fixed-rate actual CD with the executed note and T06.

    The caller must establish the source and current fact versions and the
    settlement evidence's request scope and as-of time.
    """
    try:
        principal = Decimal(settlement["loan_amount"])
        closing = date.fromisoformat(settlement["closing_date"])
        if (
            settlement["product"] != "Fixed Rate"
            or type(settlement["prepayment_penalty"]) is not bool
            or settlement["disbursement_date"] != settlement["closing_date"]
        ):
            raise ValueError("The actual fixed product and dates need review.")
        if (
            executed["amount"] != principal
            or projection["loan_amount"] != principal
            or executed["rate"] != projection["interest_rate"]
            or executed["payment_amount"] != projection["principal_and_interest"]
            or executed["payment_frequency"] != "monthly"
        ):
            raise ValueError("The T06 terms must match the executed note.")
        advances = schedule["advances"]
        prepaid = Decimal(schedule["prepaid_finance_charges"])
        if (
            schedule["finance_start"] != settlement["closing_date"]
            or len(advances) != 1
            or advances[0]["date"] != settlement["closing_date"]
            or Decimal(advances[0]["gross"]) != principal
            or Decimal(advances[0]["net"]) != principal - prepaid
            or Decimal(calculation["amount_financed"]) != principal - prepaid
        ):
            raise ValueError("The dated advance and financed amount need review.")
        payments = [(date.fromisoformat(row["date"]), Decimal(row["amount"])) for row in schedule["payments"]]
        projected = projection["scheduled_payments"]
        if (
            not payments
            or len(payments) != len(projected)
            or executed["first_payment_date"] != payments[0][0]
            or executed["maturity_date"] != payments[-1][0]
            or any(
                amount != row["principal_and_interest"] or row["mortgage_insurance"] != 0
                for (_, amount), row in zip(payments, projected, strict=True)
            )
        ):
            raise ValueError("The payment schedule must match the executed note and T06.")
        exact_apr, _ = dated_aprs_for_prepaid_charges(
            settlement_on=closing,
            principal=principal,
            payments=payments,
            actual_prepaid_charge=prepaid,
            disclosed_prepaid_charge=prepaid,
        )
        if Decimal(disclosed_apr) != exact_apr.quantize(Decimal(".001"), rounding=ROUND_HALF_UP):
            raise ValueError("The APR must match the dated T06 calculation.")
        finance = Decimal(calculation["finance_charge"])
        if not finance.is_finite():
            raise ValueError("The finance charge needs review.")
    except (KeyError, TypeError, InvalidOperation) as exc:
        raise ValueError("The actual CD needs complete dated calculation evidence.") from exc
    return {
        "credit_request_id": request_id,
        "product": settlement["product"],
        "prepayment_penalty": settlement["prepayment_penalty"],
        "loan_amount": str(principal),
        "settlement_on": closing.isoformat(),
        "payments": [(day.isoformat(), str(amount)) for day, amount in payments],
        "prepaid_finance_charge": str(prepaid),
        "finance_charge": str(finance),
        "apr": str(disclosed_apr),
        "irregular": len({amount for _, amount in payments[1:-1]}) > 1,
    }
