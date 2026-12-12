"""Assemble supported Closing Disclosure settlement comparison data."""

from decimal import Decimal, InvalidOperation

from los.calc.closing_cash_comparison import (
    compare_cash_to_close,
    final_alternative_cash_to_close,
    final_purchase_cash_to_close,
)
from los.spec import implements


@implements("N-08")
def assemble_closing_disclosure(
    estimate,
    settlement,
    allocation,
    *,
    cost_references=(),
    seller_credit_references=(),
    tolerance_excess=None,
    refund_reference=None,
):
    """Compare documented settlement amounts with their exact delivered estimate."""
    alternative = estimate.get("alternative_cash_table")
    expected_table = "alternative" if alternative else "purchase"
    if type(alternative) is not bool or settlement.get("table") != expected_table:
        raise ValueError("Settlement and the delivered estimate must use the same cash-to-close table.")
    try:
        prior = {key: Decimal(value) for key, value in estimate["cash_to_close"].items()}
        visible = {key: Decimal(value) for key, value in estimate["cash_to_close_display"].items()}
        fields = (
            ("loan_amount", "payoffs")
            if alternative
            else (
                "loan_amount",
                "sale_price",
                "assumed_loans",
                "third_party_payments",
                "deposit",
                "seller_credits",
                "other_adjustments",
            )
        )
        values = {key: Decimal(settlement[key]) for key in fields}
        calculate = final_alternative_cash_to_close if alternative else final_purchase_cash_to_close
        actual = calculate(
            closing_costs=allocation["borrower_closing_costs"],
            borrower_paid_before=allocation["borrower_paid_before"],
            **values,
        )
        comparison = compare_cash_to_close(
            prior,
            visible,
            actual,
            alternative=alternative,
            cost_references=cost_references,
            seller_credit_references=seller_credit_references,
            tolerance_excess=tolerance_excess,
            refund_reference=refund_reference,
        )
    except (KeyError, TypeError, InvalidOperation) as exc:
        raise ValueError("The final settlement and exact estimate need complete evidence.") from exc
    return {"settlement": dict(settlement), "cash_to_close_comparison": comparison}


def settlement_evidence(rt, application_id, request_id, *, as_of=None):
    """Select documented settlement evidence available for this request at the as-of time."""
    from los.errors import FactError
    from los.operations.closing_disclosure_evidence import EVIDENCE
    from los.workflow.events import events_of

    when = as_of or rt.clock.now()
    if when.tzinfo is None or when.utcoffset() is None:
        raise FactError("Settlement evidence needs an as-of time with a time zone.")
    records = [
        event
        for event in events_of(rt, application_id, EVIDENCE)
        if event.payload.get("credit_request_id") == request_id
        and event.occurred_at <= when
        and event.recorded_at <= when
        and event.evidence_document_ids
        and all(
            rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (doc,)).fetchone()
            for doc in event.evidence_document_ids
        )
    ]
    if not records:
        raise FactError("Documented settlement evidence for this credit request is required.")
    return max(records, key=lambda event: (event.occurred_at, event.event_id))


def _ordered_charges(estimate, lines):
    """Keep the Loan Estimate's wording and order where the same fee appears."""
    original = {
        item["fee_id"]: (index, item["name"])
        for index, item in enumerate(
            item for section in estimate.get("costs", {}).values() for item in section["lines"]
        )
    }
    last = len(original)
    return [
        {**line, "label": original[line["fee_id"]][1]} if line["fee_id"] in original else line
        for line in sorted(lines, key=lambda item: original.get(item["fee_id"], (last, ""))[0])
    ]


def settlement_comparison(rt, application_id, request_id, *, as_of, tolerance=None):
    """Join a documented settlement to the exact delivered request-scoped estimate.

    Attribute changed costs only when their exact sections reconcile.
    """
    from los.calc.closing_cost_allocations import closing_cost_allocations, closing_cost_references
    from los.errors import FactError
    from los.notices.closing_baseline import select_closing_disclosure_baseline
    from los.notices.closing_purchase import fixed_purchase_content
    from los.operations.closing_disclosure_evidence import verified_settlement_refund
    from los.workflow.events import events_of

    evidence = settlement_evidence(rt, application_id, request_id, as_of=as_of)
    rows = rt.conn.execute(
        "SELECT * FROM communication WHERE application_id = ? AND template_id = 'N-08-LE' AND is_copy = 0",
        (application_id,),
    ).fetchall()
    sent, estimate = select_closing_disclosure_baseline(rows, events_of(rt, application_id, "EV-05"), request_id, as_of)
    data = evidence.payload
    try:
        allocation = closing_cost_allocations(data["charges"], general_lender_credits=data["general_lender_credits"])
        references = closing_cost_references(
            estimate, allocation, specific_lender_credits=Decimal(data["specific_lender_credits"])
        )
        settlement = data["settlement"]
        refund = None
        if "refund_paid" in settlement:
            refund = verified_settlement_refund(
                rt,
                application_id,
                request_id,
                settlement["refund_paid"],
                allocation["general_lender_credits"],
                as_of=as_of,
            )
            if refund["document_id"] not in evidence.evidence_document_ids or tolerance is None:
                raise ValueError("The settlement event must identify the refund evidence.")
        result = assemble_closing_disclosure(
            estimate,
            settlement,
            allocation,
            cost_references=references,
            seller_credit_references=("Seller Credits",),
            tolerance_excess=tolerance.total_excess if tolerance is not None else None,
            refund_reference="Lender Credits" if refund is not None else None,
        )
        if refund is not None:
            result["refund_amount"] = refund["amount"]
            result["refund_paid"] = refund
        if "purchase_profile" in result["settlement"]:
            result["closing_disclosure"] = fixed_purchase_content(
                rt,
                application_id,
                request_id,
                result["settlement"],
                allocation,
                result["cash_to_close_comparison"],
                as_of=as_of,
            )
        charges = _ordered_charges(estimate, allocation["lines"])
    except (KeyError, TypeError, ValueError, InvalidOperation) as exc:
        raise FactError("The settlement comparison needs complete exact evidence.") from exc
    return {
        **result,
        "loan_estimate_communication_id": sent["communication_id"],
        "settlement_evidence_event_id": evidence.event_id,
        "settlement_charges": charges,
        "specific_lender_credits": Decimal(data["specific_lender_credits"]),
        "general_lender_credits": allocation["general_lender_credits"],
    }
