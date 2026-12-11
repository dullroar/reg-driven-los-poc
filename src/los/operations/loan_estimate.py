"""Record documented supplemental facts for a Loan Estimate."""

from los.errors import FactError
from los.operations.registry import Call, operation
from los.spec import implements
from los.workflow.events import record_event, register_event_type

EVIDENCE = "loan_estimate_supplemental_evidence_recorded"
register_event_type(EVIDENCE, "Supplemental Loan Estimate evidence recorded")


@operation(
    "trid.record_loan_estimate_evidence",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/loan-estimate-evidence",
    summary="Record documented supplemental Loan Estimate facts",
    roles=("loan_officer", "compliance"),
    body={
        "evidence_document_id": "Id",
        "cost_offer_expires_at": "Timestamp?",
        "rate_locked": "Bool?",
        "rate_lock_expires_at": "Timestamp?",
        "transaction": "Object?",
        "contract": "Object?",
        "contact": "Object?",
        "purchase": "Object?",
        "refinance": "Object?",
        "fee_details": "List?",
        "escrow_analysis": "Object?",
        "escrow_required": "Bool?",
    },
)
@implements("N-08")
def record_loan_estimate_evidence(call: Call) -> dict:
    """Record lock and offer facts; this record alone is not a complete disclosure."""
    rt = call.rt
    app, request = call.path["application_id"], call.path["credit_request_id"]
    body = call.body
    if (
        rt.conn.execute("SELECT 1 FROM credit_request WHERE id = ? AND application_id = ?", (request, app)).fetchone()
        is None
    ):
        raise FactError("The request does not belong to this application.")
    document = body["evidence_document_id"]
    if rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (document,)).fetchone() is None:
        raise FactError("The evidence document does not exist.")
    expiry = body.get("cost_offer_expires_at")
    if expiry is not None and (expiry.tzinfo is None or expiry.utcoffset() is None):
        raise FactError("The closing cost offer expiry needs a time zone.")
    locked = body.get("rate_locked")
    lock_expiry = body.get("rate_lock_expires_at")
    if locked is True and (lock_expiry is None or lock_expiry.tzinfo is None or lock_expiry.utcoffset() is None):
        raise FactError("A locked rate needs its expiry time and time zone.")
    if locked is not True and lock_expiry is not None:
        raise FactError("A rate lock expiry needs an established rate lock.")
    transaction = body.get("transaction")
    if transaction is not None:
        from los.notices.loan_estimate import transaction_information

        if not isinstance(transaction, dict):
            raise FactError("Transaction evidence must be an object.")
        transaction_information(rt, request, transaction)
    contract = body.get("contract")
    if contract is not None:
        from los.notices.loan_estimate import contract_information

        contract_information(contract)
    contact = body.get("contact")
    if contact is not None:
        from los.notices.loan_estimate import contact_information

        contact_information(rt, request, contact)
    purchase = body.get("purchase")
    if purchase is not None:
        from los.notices.loan_estimate import purchase_facts

        purchase_facts(purchase)
    refinance = body.get("refinance")
    if refinance is not None:
        from los.notices.loan_estimate import refinance_facts

        refinance_facts(refinance)
    if purchase is not None and refinance is not None:
        raise FactError("Select one cash-to-close table.")
    fee_details = body.get("fee_details")
    if fee_details is not None:
        if not isinstance(fee_details, list) or not fee_details:
            raise FactError("Origination Charges: supply the points classification for each fee.")
        seen = set()
        for item in fee_details:
            if (
                not isinstance(item, dict)
                or set(item) != {"fee_id", "is_points"}
                or type(item["is_points"]) is not bool
                or not isinstance(item["fee_id"], str)
                or item["fee_id"] in seen
                or rt.conn.execute(
                    "SELECT 1 FROM fee WHERE id = ? AND credit_request_id = ?", (item["fee_id"], request)
                ).fetchone()
                is None
            ):
                raise FactError(
                    "Origination Charges: each points classification needs a unique request fee and yes/no."
                )
            section = rt.store.get("fee", item["fee_id"], "disclosure_section")
            if section is None or section.value != "f1":
                raise FactError("Origination Charges: points evidence must identify an origination charge.")
            seen.add(item["fee_id"])
        if sum(item["is_points"] for item in fee_details) > 1:
            raise FactError("Origination Charges: multiple points lines need review.")
    escrow = body.get("escrow_analysis")
    escrow_required = body.get("escrow_required")
    if escrow_required is True and escrow is None:
        raise FactError("Escrow: a required account needs sourced analysis.")
    if escrow is not None and escrow_required is not True:
        raise FactError("Escrow: establish that an account is required for this analysis.")
    documents = [document]
    if escrow is not None:
        from los.notices.loan_estimate import escrow_values

        if not isinstance(escrow, dict):
            raise FactError("Escrow analysis must be an object.")
        escrow_values(escrow)
        for charge in escrow["charges"]:
            source = charge["source"]
            if rt.conn.execute("SELECT 1 FROM document WHERE id = ?", (source,)).fetchone() is None:
                raise FactError("Each escrow charge needs a source document.")
            if source not in documents:
                documents.append(source)
    if (
        locked is None
        and expiry is None
        and transaction is None
        and contract is None
        and contact is None
        and purchase is None
        and refinance is None
        and fee_details is None
        and escrow_required is None
    ):
        raise FactError("Enter supplemental Loan Estimate evidence.")
    event = record_event(
        rt,
        app,
        EVIDENCE,
        by=call.user["user_id"],
        payload={
            "credit_request_id": request,
            **({"transaction": transaction} if transaction is not None else {}),
            **({"contract": contract} if contract is not None else {}),
            **({"contact": contact} if contact is not None else {}),
            **({"purchase": purchase} if purchase is not None else {}),
            **({"refinance": refinance} if refinance is not None else {}),
            **({"fee_details": fee_details} if fee_details is not None else {}),
            **({"escrow_analysis": escrow} if escrow is not None else {}),
            **({"escrow_required": escrow_required} if escrow_required is not None else {}),
            **({"rate_locked": locked} if locked is not None else {}),
            **({"rate_lock_expires_at": lock_expiry.isoformat()} if lock_expiry is not None else {}),
            **({"cost_offer_expires_at": expiry.isoformat()} if expiry is not None else {}),
        },
        evidence=documents,
    )
    return {"event_id": event.event_id}
