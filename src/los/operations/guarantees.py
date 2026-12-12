"""Operations for scoped guarantee evidence."""

import json

from los.errors import FactError
from los.operations.applications import decode_values
from los.operations.registry import Call, NotFound, operation
from los.services import guarantees


@operation(
    "guarantees.list",
    "GET",
    "/applications/{application_id}/guarantees",
    summary="List the guarantees for an application",
    roles=("loan_officer", "customer_service_rep", "underwriter", "approver", "closer", "compliance", "examiner"),
)
def list_guarantees(call: Call) -> dict:
    """Result: `{"items": [{"guarantee_id", "credit_request_id", "provider_party_id",
    "protected_party_id", "covered_amount", "covered_percent", "effective_date", "end_date", "document_id",
    "conditions", "signature_basis", "status"}]}`. Status is scheduled, active or ended as of the institution
    date. A party role alone is not a guarantee. No underlying document contents are returned.
    404 when the application does not exist. 403 for an unauthorized role.
    """
    if not call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (call.path["application_id"],)).fetchone():
        raise NotFound("The application does not exist.")
    rows = call.rt.conn.execute(
        "SELECT s.* FROM credit_guarantee_scope s JOIN credit_request r ON r.id = s.credit_request_id "
        "WHERE r.application_id = ? ORDER BY s.enhancement_id",
        (call.path["application_id"],),
    )
    items = []
    for row in rows:
        facts = call.rt.store.current("credit_enhancement", row["enhancement_id"])
        item = {
            "guarantee_id": row["enhancement_id"],
            "credit_request_id": row["credit_request_id"],
            "provider_party_id": row["provider_party_id"],
            "protected_party_id": row["protected_party_id"],
        }
        for name in (
            "covered_amount",
            "covered_percent",
            "effective_date",
            "end_date",
            "document_id",
            "conditions",
            "signature_basis",
        ):
            item[name] = facts[name].value if name in facts else None
        today = call.rt.clock.today()
        item["status"] = (
            "scheduled"
            if item["effective_date"] and item["effective_date"] > today
            else "ended"
            if item["end_date"] and item["end_date"] <= today
            else "active"
        )
        items.append(item)
    return {"items": items}


@operation(
    "guarantees.record",
    "POST",
    "/applications/{application_id}/guarantees",
    summary="Record a guarantee for a credit request",
    roles=("loan_officer", "underwriter"),
    body={"credit_request_id": "Id", "provider_party_id": "Id", "protected_party_id": "Id", "values": "Object"},
)
def record(call: Call) -> dict:
    """Result: `{"guarantee_id"}`. The application, credit request, both parties and covered obligation must
    agree with the evidence. `values` includes documentary signature and coverage evidence, effective date,
    and a covered amount or percentage. An authorized underwriter may also record scoped same-terms or federal
    exclusion evidence. These are authenticated staff attestations, not independent document verification.
    422 for missing, inconsistent or impermissible terms. 403 for an unauthorized role.
    """
    if {"same_terms_evidence", "federal_exclusion_evidence"}.intersection(call.body["values"]) and (
        "underwriter" not in call.user["roles"]
    ):
        raise FactError("An underwriter records this exception assessment.")
    raw = {k: json.dumps(v) if isinstance(v, dict) else v for k, v in call.body["values"].items()}
    values = decode_values(call, "credit_enhancement", raw)
    row_id = guarantees.record(
        call.rt,
        call.path["application_id"],
        call.body["credit_request_id"],
        call.body["provider_party_id"],
        call.body["protected_party_id"],
        values,
        by=call.user["user_id"],
    )
    return {"guarantee_id": row_id}


@operation(
    "guarantees.change",
    "POST",
    "/applications/{application_id}/guarantees/{guarantee_id}/change",
    summary="Change documented guarantee terms",
    roles=("loan_officer", "underwriter"),
    body={"values": "Object", "reason": "Text"},
)
def change(call: Call) -> dict:
    """Result: `{"guarantee_id"}`. Record changed facts and the reason, preserving the previous evidence.
    The parties, application and covered request cannot change. An obligation reference must identify that
    request or its booked loan. 422 for a scope, evidence or lifecycle error.
    """
    if {"same_terms_evidence", "federal_exclusion_evidence"}.intersection(call.body["values"]) and (
        "underwriter" not in call.user["roles"]
    ):
        raise FactError("An underwriter records this exception assessment.")
    raw = {k: json.dumps(v) if isinstance(v, dict) else v for k, v in call.body["values"].items()}
    values = decode_values(call, "credit_enhancement", raw)
    guarantees.change(
        call.rt,
        call.path["application_id"],
        call.path["guarantee_id"],
        values,
        call.body["reason"],
        by=call.user["user_id"],
    )
    return {"guarantee_id": call.path["guarantee_id"]}


@operation(
    "guarantees.end",
    "POST",
    "/applications/{application_id}/guarantees/{guarantee_id}/end",
    summary="Record the end of a guarantee",
    roles=("loan_officer", "underwriter"),
    body={"end_date": "Date", "reason": "Text"},
)
def end(call: Call) -> dict:
    """Result: `{"guarantee_id"}`. Set the first date on which the guarantee is no longer active, with a
    reason. Preserve the original coverage and prior rule history. 422 for a scope or date error.
    """
    guarantees.change(
        call.rt,
        call.path["application_id"],
        call.path["guarantee_id"],
        {"end_date": call.body["end_date"]},
        call.body["reason"],
        by=call.user["user_id"],
    )
    return {"guarantee_id": call.path["guarantee_id"]}
