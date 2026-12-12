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
        old_payments = [(date.fromisoformat(day), Decimal(amount)) for day, amount in previous["payments"]]
        actual_payments = [(date.fromisoformat(day), Decimal(amount)) for day, amount in actual["payments"]]
        if (
            Decimal(previous["loan_amount"]) != Decimal(actual["loan_amount"])
            or previous["settlement_on"] != actual["settlement_on"]
            or old_payments != actual_payments
        ):
            raise ValueError("A changed payment schedule needs review.")
        old_charge, new_charge = Decimal(previous["finance_charge"]), Decimal(actual["finance_charge"])
        old_prepaid, new_prepaid = (
            Decimal(previous["prepaid_finance_charge"]),
            Decimal(actual["prepaid_finance_charge"]),
        )
        if new_charge - old_charge != new_prepaid - old_prepaid:
            raise ValueError("The finance charge change needs supported allocation evidence.")
        payments = actual_payments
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
        from los.calc.loan_estimate import percent

        finance = Decimal(calculation["finance_charge"])
        amount_financed = Decimal(calculation["amount_financed"])
        total_payments = Decimal(calculation["total_of_payments"])
        tip = Decimal(calculation["total_interest_percentage"])
        if any(not value.is_finite() for value in (finance, amount_financed, total_payments, tip)):
            raise ValueError("The loan calculations need finite values.")
        if any(value != value.quantize(Decimal("0.01")) for value in (finance, amount_financed, total_payments)):
            raise ValueError("The loan calculation amounts need exact cents.")
        loan_calculations = {
            "amount_financed": format(amount_financed, ".2f"),
            "finance_charge": format(finance, ".2f"),
            "total_of_payments": format(total_payments, ".2f"),
            "apr": percent(Decimal(disclosed_apr)),
            "total_interest_percentage": percent(tip),
        }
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
        "loan_calculations": loan_calculations,
    }


def current_dated_wait_snapshot(rt, request_id, settlement, charges, *, as_of):
    """Capture only current, dated and executed calculation facts available by send time."""
    from datetime import datetime

    from los.errors import FactError
    from los.notices.content import _pricing_terms
    from los.notices.loan_estimate import terms_and_projection
    from los.workflow.terms import current_terms

    try:
        terms_id = _pricing_terms(rt, request_id)
        projection = terms_and_projection(rt, request_id)
        executed = current_terms(rt, request_id, "executed")
        row = rt.conn.execute(
            "SELECT recorded_at FROM term_set WHERE credit_request_id = ? AND stage = 'executed' "
            "ORDER BY term_set_id DESC LIMIT 1",
            (request_id,),
        ).fetchone()
        if executed is None or row is None or datetime.fromisoformat(row["recorded_at"]) > as_of:
            raise ValueError("Current executed terms must be available at the send time.")
        facts = {
            name: rt.store.get("pricing_terms", terms_id, name)
            for name in ("loan_calculation_result", "apr_schedule", "apr", "rate_type")
        }
        if any(fact is None or datetime.fromisoformat(fact.collected_at) > as_of for fact in facts.values()):
            raise ValueError("Current dated calculation facts must be available at the send time.")
        if facts["rate_type"].value != "fixed":
            raise ValueError("Only a fixed-rate actual disclosure is supported.")
        for identifier in projection["calculation_input_fact_ids"]:
            source = rt.conn.execute("SELECT collected_at FROM fact WHERE fact_id = ?", (identifier,)).fetchone()
            if source is None or datetime.fromisoformat(source["collected_at"]) > as_of:
                raise ValueError("Calculation inputs must be available at the send time.")
        for item in charges:
            if item.get("kind") == "prepaid_interest":
                continue
            validate_dated_apr_charge_allocation(item)
            amount = rt.store.get("fee", item["fee_id"], "amount")
            if amount is None or amount.value != Decimal(item["amount"]):
                raise ValueError("Recalculate the dated APR from the final fee amounts.")
        return verified_dated_wait_snapshot(
            request_id,
            settlement,
            projection,
            executed,
            facts["apr_schedule"].value,
            facts["loan_calculation_result"].value,
            facts["apr"].value,
        )
    except (KeyError, TypeError, ValueError, AttributeError, InvalidOperation) as exc:
        raise FactError(f"The Closing Disclosure dated calculation needs review: {exc}") from exc


def previous_closing_disclosure(rows, events, request_id, as_of):
    """Find the latest verified sent original CD for this request, if one exists."""
    import hashlib
    import json
    from datetime import datetime

    candidates = []
    try:
        for row in rows:
            sent = datetime.fromisoformat(row["sent_at"])
            if sent > as_of:
                continue
            snapshot = json.loads(row["data_snapshot"])
            scope = snapshot.get("credit_request_id")
            if not scope:
                raise ValueError("Earlier Closing Disclosure scope needs review.")
            if scope != request_id:
                continue
            matches = [
                event
                for event in events
                if row["communication_id"] in event.payload.get("communication_ids", [])
                and event.occurred_at == sent
                and event.payload.get("credit_request_id") == request_id
                and event.payload.get("method") == row["method"]
            ]
            if (
                len(matches) != 1
                or row["method"] not in {"in_person", "us_mail", "courier", "electronic"}
                or hashlib.sha256(row["content"].encode()).hexdigest() != row["content_sha256"]
                or not isinstance(snapshot.get("cd_wait_evidence"), dict)
                or snapshot["cd_wait_evidence"].get("credit_request_id") != request_id
            ):
                raise ValueError("Earlier Closing Disclosure evidence needs review.")
            candidates.append((sent, matches[0].event_id, row, snapshot))
        if not candidates:
            return None
        _, _, row, snapshot = max(candidates, key=lambda item: (item[0], item[1]))
        return row, snapshot
    except (TypeError, KeyError, AttributeError) as exc:
        raise ValueError("Earlier Closing Disclosure evidence needs review.") from exc


def validate_dated_apr_charge_allocation(item):
    """Refuse payer changes not represented in the current T06 calculation."""
    try:
        paid = item["paid"]
        if paid["borrower_at"] + paid["borrower_before"] != item["amount"] or any(
            paid[key] != 0 for key in ("seller_at", "seller_before", "others")
        ):
            raise ValueError("The fee payer allocation needs a reconciled dated APR calculation.")
    except (KeyError, TypeError) as exc:
        raise ValueError("The fee payer allocation needs a reconciled dated APR calculation.") from exc
