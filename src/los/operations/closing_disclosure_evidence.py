"""Record documented request-scoped actual settlement evidence."""

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from los.calc.closing_cost_allocations import closing_cost_allocations
from los.calc.loan_estimate import prepaid_interest_line
from los.errors import FactError
from los.operations.registry import Call, operation
from los.spec import implements
from los.workflow.events import events_of, record_event, register_event_type
from los.workflow.terms import current_terms

EVIDENCE = "closing_disclosure_settlement_evidence_recorded"
PREPAID_INTEREST_ID = "prepaid-interest"
register_event_type(EVIDENCE, "Closing Disclosure settlement evidence recorded")


def verified_settlement_prepaid(rt, request: str, settlement: dict) -> dict | None:
    """Reconcile a supported signed prepaid-interest amount with dated pricing and the executed note."""
    from los.notices.content import _pricing_terms
    from los.notices.loan_estimate import terms_and_projection

    if rt.conn.execute("SELECT 1 FROM pricing_terms WHERE credit_request_id = ?", (request,)).fetchone() is None:
        return None
    terms_id = _pricing_terms(rt, request)
    evidence = rt.store.get("pricing_terms", terms_id, "calculation_evidence")
    if evidence is None:
        return None
    try:
        source = evidence.value
        prepaid = Decimal(source["prepaid_interest"])
        if not prepaid.is_finite():
            raise ValueError("Enter a finite amount.")
        if not prepaid:
            return None
        projection = terms_and_projection(rt, request)
        executed = current_terms(rt, request, "executed")
        if executed is None:
            raise ValueError("Record the executed terms.")
        if (
            Decimal(settlement["loan_amount"]) != executed["amount"]
            or projection["loan_amount"] != executed["amount"]
            or projection["interest_rate"] != executed["rate"]
            or projection["principal_and_interest"] != executed["payment_amount"]
            or executed["accrual_basis"] != "actual_365"
            or executed["payment_frequency"] != "monthly"
        ):
            raise ValueError("The dated pricing and settlement must match the executed terms.")
        details = source["prepaid_interest_details"]
        dated = rt.store.get("pricing_terms", terms_id, "apr_schedule").value
        closing = date.fromisoformat(settlement["closing_date"])
        if (
            closing != date.fromisoformat(settlement["disbursement_date"])
            or closing != date.fromisoformat(details["settlement_on"])
            or closing != date.fromisoformat(dated["finance_start"])
            or len(dated["advances"]) != 1
            or closing != date.fromisoformat(dated["advances"][0]["date"])
            or executed["first_payment_date"] != date.fromisoformat(dated["payments"][0]["date"])
            or executed["maturity_date"] != date.fromisoformat(dated["payments"][-1]["date"])
            or not isinstance(details["source"], str)
            or not details["source"].strip()
        ):
            raise ValueError("The settlement, disbursement and dated payment schedule need reconciliation.")
        return prepaid_interest_line(
            principal=executed["amount"],
            rate=executed["rate"],
            settlement=closing,
            scheduled_accrual=date.fromisoformat(details["scheduled_accrual_on"]),
            first_payment=executed["first_payment_date"],
            prepaid=prepaid,
        )
    except (ValueError, TypeError, InvalidOperation, AttributeError, IndexError, KeyError) as exc:
        raise ValueError(f"Prepaid Interest: {exc}") from exc


def verified_settlement_refund(rt, app, request, refund, general_credit, *, as_of):
    """Check a paid tolerance refund shown in the general lender credit."""
    if not isinstance(refund, dict) or set(refund) != {"amount", "occurred_at", "document_id"}:
        raise ValueError("Document the refund amount, payment time and supporting document.")
    if not isinstance(refund["amount"], str):
        raise ValueError("Document the refund in exact cents.")
    amount = Decimal(refund["amount"])
    paid = datetime.fromisoformat(refund["occurred_at"])
    document = refund["document_id"]
    if (
        not amount.is_finite()
        or amount <= 0
        or amount != amount.quantize(Decimal("0.01"))
        or amount > general_credit
        or paid.tzinfo is None
        or paid > as_of
        or rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (document,)).fetchone() is None
    ):
        raise ValueError("The paid refund needs evidence and must be part of the general lender credit.")
    decisions = [
        event.payload["tolerance_results"][request]
        for event in events_of(rt, app, "EV-16")
        if event.occurred_at <= paid
        and event.recorded_at <= as_of
        and request in event.payload.get("tolerance_results", {})
    ]
    if len(decisions) != 1 or not decisions[0] or Decimal(decisions[0]["refund"]) != amount:
        raise ValueError("The paid refund must equal the request's locked tolerance cure.")
    return {"amount": format(amount, ".2f"), "occurred_at": paid.isoformat(), "document_id": document}


@operation(
    "trid.record_closing_disclosure_evidence",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/closing-disclosure-evidence",
    summary="Record documented Closing Disclosure settlement facts",
    roles=("loan_officer", "compliance"),
    body={
        "evidence_document_id": "Id",
        "charges": "List",
        "general_lender_credits": "Money",
        "specific_lender_credits": "Money",
        "settlement": "Object",
    },
)
@implements("N-08")
def record_closing_disclosure_evidence(call: Call) -> dict:
    """Record settlement facts; this evidence alone is not a complete disclosure."""
    rt, body = call.rt, call.body
    app, request = call.path["application_id"], call.path["credit_request_id"]
    if (
        rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request, app)).fetchone()
        is None
    ):
        raise FactError("The credit request does not belong to this application.")
    document = body["evidence_document_id"]
    if rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (document,)).fetchone() is None:
        raise FactError("The settlement evidence document does not exist.")
    try:
        allocation = closing_cost_allocations(body["charges"], general_lender_credits=body["general_lender_credits"])
        specific = Decimal(body["specific_lender_credits"])
        if not specific.is_finite() or specific < 0 or specific != specific.quantize(Decimal("0.01")):
            raise ValueError("Specific lender credits need a nonnegative exact amount.")
        fee_ids = {row["id"] for row in rt.conn.execute("SELECT id FROM fee WHERE credit_request_id = ?", (request,))}
        prepaid_items = [line for line in allocation["lines"] if line.get("kind") == "prepaid_interest"]
        ordinary_items = [line for line in allocation["lines"] if "kind" not in line]
        escrow_items = [line for line in allocation["lines"] if line.get("kind") == "initial_escrow"]
        if {line["fee_id"] for line in ordinary_items} != fee_ids:
            raise ValueError("The settlement charge inventory must match this request.")
        if prepaid_items and (
            len(prepaid_items) != 1
            or prepaid_items[0]["fee_id"] != PREPAID_INTEREST_ID
            or PREPAID_INTEREST_ID in fee_ids
        ):
            raise ValueError("Prepaid Interest needs its reserved settlement identity.")
        lender_paid = sum(
            (line["paid"]["others"] for line in allocation["lines"] if line.get("others_name") == "Lender"),
            Decimal(0),
        )
        if lender_paid != specific:
            raise ValueError("Specific lender credits must match the itemized lender-paid amounts.")
        for line in ordinary_items:
            section = rt.store.get("fee", line["fee_id"], "disclosure_section")
            if section is None or section.value != line["section"]:
                raise ValueError("Each charge needs the documented fee disclosure section.")
        settlement = body["settlement"]
        common = {
            "table",
            "closing_date",
            "disbursement_date",
            "settlement_agent",
            "settlement_file_number",
            "loan_amount",
        }
        extra = (
            {"sale_price", "assumed_loans", "third_party_payments", "deposit", "seller_credits", "other_adjustments"}
            if settlement.get("table") == "purchase"
            else {"payoffs"}
        )
        required = common | extra
        actual_term_fields = {"product", "prepayment_penalty"}
        supporting_fields = {
            "purchase_profile",
            "refund_paid",
            "penalty_terms",
            "discount_points_fee_id",
            "atr_subject",
        }
        supplied_terms = set(settlement) & actual_term_fields
        if (
            settlement.get("table") not in ("purchase", "alternative")
            or not required <= set(settlement) <= required | actual_term_fields | supporting_fields
            or (supplied_terms and supplied_terms != actual_term_fields)
        ):
            raise ValueError("Settlement needs one complete supported table.")
        for key in ("closing_date", "disbursement_date"):
            date.fromisoformat(settlement[key])
        for key in ("settlement_agent", "settlement_file_number"):
            if not isinstance(settlement[key], str) or not settlement[key].strip():
                raise ValueError("Settlement agent and file number are required.")
        for key in extra | {"loan_amount"}:
            value = settlement[key]
            if not isinstance(value, str):
                raise ValueError("Settlement money amounts must be exact strings.")
            amount = Decimal(value)
            if (
                not amount.is_finite()
                or amount != amount.quantize(Decimal("0.01"))
                or (amount < 0 and key != "other_adjustments")
            ):
                raise ValueError("Settlement money amounts need review.")
        executed = current_terms(rt, request, "executed")
        if executed is not None and Decimal(settlement["loan_amount"]) != executed["amount"]:
            raise ValueError("The settlement loan amount must match the executed terms.")
        if supplied_terms:
            from los.notices.content import _pricing_terms

            product = settlement["product"]
            if not isinstance(product, str) or type(settlement["prepayment_penalty"]) is not bool:
                raise ValueError("Document the actual product and whether the loan has a prepayment penalty.")
            if product == "Fixed Rate":
                required_rate_type = "fixed"
            elif re.fullmatch(r"[0-9]+/[1-9][0-9]* Adjustable Rate", product):
                required_rate_type = "adjustable"
            else:
                raise ValueError("The actual loan product needs review.")
            rate_type = rt.store.get("pricing_terms", _pricing_terms(rt, request), "rate_type")
            if rate_type is None or rate_type.value != required_rate_type:
                raise ValueError("The actual product must match the priced rate type.")
        if "purchase_profile" in settlement:
            from los.notices.closing_purchase import (
                fixed_purchase_profile,
                purchase_discount_points,
                purchase_penalty_terms,
            )
            from los.notices.closing_purchase_escrow import ESCROW_DEPOSIT_ID, purchase_escrow

            if escrow_items and ESCROW_DEPOSIT_ID in fee_ids:
                raise ValueError("The initial escrow deposit needs its reserved settlement identity.")
            if "atr_subject" in settlement and type(settlement["atr_subject"]) is not bool:
                raise ValueError("Document whether § 1026.43(c) applies to this loan for HMDA reporting.")
            profile = fixed_purchase_profile(settlement)
            purchase_escrow(rt, app, request, profile, allocation, as_of=rt.clock.now())
            term = rt.store.get("credit_request", request, "term_months")
            if term is None:
                raise ValueError("Loan Term: record the term of the executed note.")
            purchase_penalty_terms(settlement, term.value)
            purchase_discount_points(rt, settlement, allocation["lines"])
        elif set(settlement) & {"penalty_terms", "discount_points_fee_id", "atr_subject"}:
            raise ValueError(
                "The points, penalty and HMDA applicability details require the documented purchase profile."
            )
        elif escrow_items:
            raise ValueError("The initial escrow deposit needs the actual purchase and escrow evidence.")
        prepaid = verified_settlement_prepaid(rt, request, settlement)
        if bool(prepaid_items) != (prepaid is not None):
            raise ValueError("Itemize Prepaid Interest only when the dated pricing evidence establishes the amount.")
        if prepaid is not None:
            item = prepaid_items[0]
            if item["amount"] != prepaid["amount"] or item["paid"]["borrower_at"] != item["amount"]:
                raise ValueError("Prepaid Interest must match the priced amount paid by the borrower at closing.")
        evidence_documents = [document]
        if "refund_paid" in settlement:
            refund = verified_settlement_refund(
                rt, app, request, settlement["refund_paid"], allocation["general_lender_credits"], as_of=rt.clock.now()
            )
            settlement = {**settlement, "refund_paid": refund}
            if refund["document_id"] != document:
                evidence_documents.append(refund["document_id"])
    except (ValueError, TypeError, InvalidOperation, AttributeError, KeyError) as exc:
        raise FactError(str(exc)) from exc
    event = record_event(
        rt,
        app,
        EVIDENCE,
        by=call.user["user_id"],
        payload={
            "credit_request_id": request,
            "charges": body["charges"],
            "general_lender_credits": str(body["general_lender_credits"]),
            "specific_lender_credits": str(specific),
            "settlement": settlement,
        },
        evidence=evidence_documents,
    )
    return {"event_id": event.event_id}
