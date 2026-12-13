"""Typed flood determination completion and its selectable evidence."""

from los.operations.registry import Call, NotFound, operation
from los.services import flood_completion


def _application(call: Call) -> str:
    application = call.path["application_id"]
    if call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application,)).fetchone() is None:
        raise NotFound("The application does not exist.")
    return application


@operation(
    "flood.determination_completion_options",
    "GET",
    "/applications/{application_id}/flood-determination-completion-options",
    summary="List flood determination completion evidence",
    roles=("loan_officer", "customer_service_rep", "compliance", "examiner"),
)
def options(call: Call) -> dict:
    """Result: `{items: [{deadline_id, credit_request_id, physical_building_id, building_label, forms}]}`."""
    return {"items": flood_completion.options(call.rt, _application(call))}


@operation(
    "flood.record_determination_completion",
    "POST",
    "/applications/{application_id}/flood-determination-completions",
    summary="Record completion of a flood determination",
    roles=("loan_officer", "compliance"),
    body={"deadline_id": "Int", "flood_determination_id": "Id", "evidence_document_id": "Id"},
)
def complete(call: Call) -> dict:
    """Result: `{ok, event_id}` for the matching building and credit request."""
    event = flood_completion.complete(
        call.rt,
        _application(call),
        call.body["deadline_id"],
        call.body["flood_determination_id"],
        call.body["evidence_document_id"],
        by=call.user["user_id"],
    )
    return {"ok": True, "event_id": event.event_id}


@operation(
    "flood.record_seller_assurance",
    "POST",
    "/applications/{application_id}/flood-seller-assurances",
    summary="Record a retained seller or lessor flood notice assurance",
    roles=("loan_officer", "compliance"),
    body={
        "deadline_id": "Int",
        "recipient_party_id": "Id",
        "transaction_kind": "Text",
        "seller_name": "Text",
        "notice_given_on": "Date",
        "assurance_received_on": "Date",
        "transaction_on": "Date",
        "document_id": "Id",
        "satisfactory": "Bool",
    },
)
def seller_assurance(call: Call) -> dict:
    event = flood_completion.record_seller_assurance(
        call.rt,
        _application(call),
        call.body["deadline_id"],
        call.body["recipient_party_id"],
        call.body["transaction_kind"],
        call.body["seller_name"],
        call.body["notice_given_on"],
        call.body["assurance_received_on"],
        call.body["transaction_on"],
        call.body["document_id"],
        call.body["satisfactory"],
        by=call.user["user_id"],
    )
    return {"ok": True, "event_id": event.event_id}
