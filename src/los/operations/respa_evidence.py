"""Record scoped loan evidence for Regulation X. This act does not deliver a notice."""

from los.db.connection import transaction
from los.errors import FactError
from los.operations.registry import Call, NotFound, operation
from los.rules import respa_property, respa_transaction
from los.rules.base import RuleContext
from los.rules.sources import DatabaseSource
from los.spec import implements

FIELDS = {
    "lender": "respa_lender_basis",
    "property": "respa_property_basis",
    "transaction": "respa_transaction_basis",
}
TRANSACTION_TYPES = (
    "ordinary",
    "bridge",
    "construction",
    "vacant",
    "assumption",
    "conversion",
    "secondary_transfer",
    "funded_land_contract",
)


def _request(call):
    request_id = call.path["credit_request_id"]
    row = call.rt.conn.execute("SELECT application_id FROM credit_request WHERE id=?", (request_id,)).fetchone()
    if row is None or row["application_id"] != call.path["application_id"]:
        raise NotFound("There is no such credit request on this application.")
    return request_id


@operation(
    "respa.record_evidence",
    "POST",
    "/applications/{application_id}/credit-requests/{credit_request_id}/respa-evidence",
    summary="Record scoped RESPA evidence",
    roles=("loan_officer", "underwriter", "compliance"),
    body={"kind": "Text", "evidence": "Object", "document_id": "Id", "as_of_date": "Text", "change_reason": "Text?"},
)
@implements("226", "AR-20")
def record(call: Call) -> dict:
    """Record a staff attestation tied to a dated document and the current request evidence."""
    kind = call.body["kind"]
    if kind not in FIELDS:
        raise FactError("Choose lender, property, or transaction evidence.")
    value = dict(call.body["evidence"])
    if not isinstance(value.get("source"), str) or not value["source"].strip():
        raise FactError("Name the documentary source reviewed by staff.")
    reserved = {
        "request_id",
        "application_id",
        "document_id",
        "attested_by",
        "scope_snapshot",
        "as_of_date",
        "assistance_terms_snapshot",
    }
    if reserved.intersection(value):
        raise FactError("The service sets evidence scope, source identity and recorded date.")
    as_of = respa_transaction.iso_date(call.body["as_of_date"])
    if not as_of or as_of > call.rt.clock.today():
        raise FactError("The evidence date must be a current or past ISO date.")
    if kind == "lender" and (
        (value.get("limbs") is not None and not isinstance(value["limbs"], list))
        or (value.get("contract_funding") is not None and not isinstance(value["contract_funding"], dict))
    ):
        raise FactError("Use separately recorded lender or funding categories.")
    if kind == "transaction" and value.get("kind") not in TRANSACTION_TYPES:
        raise FactError("Identify the documented type of transaction.")
    if kind == "transaction" and value.get("settlement_date_kind") == "actual":
        settled = respa_transaction.iso_date(value.get("settlement_date"))
        if not settled or settled > as_of:
            raise FactError("The actual settlement must be documented on or before the evidence date.")
    document = call.body["document_id"]
    by = call.user["user_id"]
    rt = call.rt
    with transaction(rt.conn):
        request = _request(call)
        if rt.conn.execute("SELECT 1 FROM document WHERE id=?", (document,)).fetchone() is None:
            raise FactError("The documentary source must identify a recorded document.")
        value.update(
            request_id=request,
            application_id=call.path["application_id"],
            document_id=document,
            attested_by=by,
            as_of_date=as_of.isoformat(),
        )
        if kind == "property":
            scope = respa_property.current_scope(
                RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), as_of), request
            )
            if not respa_property.valid_shape(value, scope):
                raise FactError("The property evidence must identify each exact reviewed link once.")
            value["scope_snapshot"] = scope
        elif kind == "transaction":
            context = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), as_of)
            value["scope_snapshot"] = respa_transaction.scope_versions(context, request, value)
            if isinstance(value.get("assistance_3h"), dict):
                value["assistance_terms_snapshot"] = context.respa_executed_amount(request)
        fact = rt.store.set(
            "credit_request",
            request,
            FIELDS[kind],
            value,
            source="document",
            collected_by=by,
            as_of_date=as_of,
            supporting_document_id=document,
            verification_status="unverified",
            change_reason=call.body.get("change_reason"),
        )
    return {"fact_id": fact.fact_id, "document_id": document, "verification_status": "unverified"}
