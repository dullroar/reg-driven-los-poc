"""Record documented request-scoped actual settlement evidence."""

from datetime import date
from decimal import Decimal, InvalidOperation

from los.calc.closing_cost_allocations import closing_cost_allocations
from los.errors import FactError
from los.operations.registry import Call, operation
from los.spec import implements
from los.workflow.events import record_event, register_event_type

EVIDENCE = "closing_disclosure_settlement_evidence_recorded"
register_event_type(EVIDENCE, "Closing Disclosure settlement evidence recorded")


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
        if {line["fee_id"] for line in allocation["lines"]} != fee_ids:
            raise ValueError("The settlement charge inventory must match this request.")
        lender_paid = sum(
            (line["paid"]["others"] for line in allocation["lines"] if line.get("others_name") == "Lender"),
            Decimal(0),
        )
        if lender_paid != specific:
            raise ValueError("Specific lender credits must match the itemized lender-paid amounts.")
        for line in allocation["lines"]:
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
        if settlement.get("table") not in ("purchase", "alternative") or set(settlement) != common | extra:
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
        evidence=(document,),
    )
    return {"event_id": event.event_id}
