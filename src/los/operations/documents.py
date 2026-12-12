"""Record a document or request verification documents under G-02."""

from los.db.connection import transaction
from los.errors import FactError
from los.operations.registry import Call, GateBlocked, operation
from los.retention import set_retention_class
from los.services.facts import create_row, record_facts
from los.workflow.events import record_event, register_event_type
from los.workflow.gates import check

register_event_type("application_document_recorded", "The lender recorded a document for the application.")
register_event_type("verification_documents_requested", "The lender requested verification documents.")


@operation(
    "documents.record",
    "POST",
    "/documents",
    summary="Record a received document",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"document_type": "Code", "source": "Text", "application_id": "Id?"},
)
def record_document(call: Call) -> dict:
    by = call.user["user_id"]
    app = call.body.get("application_id")
    if app and call.rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (app,)).fetchone() is None:
        raise FactError("Select an existing application.")
    with transaction(call.rt.conn):
        document_id = create_row(call.rt, "document", by=by)
        record_facts(
            call.rt,
            "document",
            document_id,
            {
                **{key: value for key, value in call.body.items() if key != "application_id"},
                "document_id": document_id,
                "received_or_generated_at": call.rt.clock.now(),
            },
            by=by,
            source="staff_observed",
        )
        set_retention_class(call.rt, document_id, by=by)
        if app:
            record_event(call.rt, app, "application_document_recorded", by=by, payload={"document_id": document_id})
    return {"document_id": document_id}


@operation(
    "documents.request_verification",
    "POST",
    "/applications/{application_id}/verification-requests",
    summary="Request verification documents",
    roles=("loan_officer", "customer_service_rep"),
    body={"credit_request_id": "Id", "document_type": "Code"},
)
def request_verification(call: Call) -> dict:
    app = call.path["application_id"]
    if not call.rt.catalog.has_code("document.document_type", call.body["document_type"]):
        raise FactError("Select a known document type.", field="document_type")
    with transaction(call.rt.conn):
        gate = check(call.rt, "G-02", app, credit_request_id=call.body["credit_request_id"])
        if not gate.passed:
            raise GateBlocked(gate)
        event = record_event(
            call.rt, app, "verification_documents_requested", by=call.user["user_id"], payload=call.body
        )
    return {"event_id": event.event_id}
