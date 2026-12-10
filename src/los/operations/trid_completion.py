"""Record evidenced TRID corrections already performed outside this application."""

from los.operations.registry import Call, operation
from los.services import trid_completion


@operation(
    "trid.tolerance_cure",
    "POST",
    "/applications/{application_id}/trid/tolerance-cure",
    summary="Record a tolerance refund and corrected disclosure",
    roles=("loan_officer", "compliance"),
    body={
        "credit_request_id": "Id",
        "consummation_event_id": "Int",
        "excess_evidence_document_id": "Id",
        "refund_amount": "Money",
        "refund_occurred_at": "Timestamp",
        "refund_evidence_document_id": "Id",
        "corrected_cd_communication_id": "Id",
    },
)
def tolerance_cure(call: Call) -> dict:
    """Result: `{ok, event_id}` for a recorded refund and corrected disclosure."""
    body = call.body
    event = trid_completion.tolerance_cure(
        call.rt,
        call.path["application_id"],
        body["credit_request_id"],
        body["consummation_event_id"],
        body["refund_amount"],
        body["refund_occurred_at"],
        body["refund_evidence_document_id"],
        body["excess_evidence_document_id"],
        body["corrected_cd_communication_id"],
        by=call.user["user_id"],
    )
    return {"ok": True, "event_id": event.event_id}


@operation(
    "trid.post_consummation_info",
    "POST",
    "/applications/{application_id}/trid/post-consummation-info",
    summary="Record information about a settlement change",
    roles=("loan_officer", "compliance"),
    body={
        "credit_request_id": "Id",
        "consummation_event_id": "Int",
        "settlement_event_on": "Date",
        "information_received_at": "Timestamp",
        "amount_change_evidence_document_id": "Id",
        "description": "Text",
        "amount_change": "Text",
        "consumer_amount_changed": "Bool",
        "per_diem_interest_only": "Bool",
    },
)
def post_info(call: Call) -> dict:
    """Result: `{ok, information_event_id}` for information about a settlement event."""
    from los.errors import FactError

    body = call.body
    if body["consumer_amount_changed"] is not True or body["per_diem_interest_only"] is not False:
        raise FactError("The information must describe a changed consumer-paid amount beyond per-diem interest.")
    event = trid_completion.post_info(
        call.rt,
        call.path["application_id"],
        body["credit_request_id"],
        body["consummation_event_id"],
        body["settlement_event_on"],
        body["information_received_at"],
        body["amount_change_evidence_document_id"],
        body["description"],
        body["amount_change"],
        by=call.user["user_id"],
    )
    return {"ok": True, "information_event_id": event.event_id}


@operation(
    "trid.post_consummation_correction",
    "POST",
    "/applications/{application_id}/trid/post-consummation-correction",
    summary="Record a corrected disclosure after settlement",
    roles=("loan_officer", "compliance"),
    body={
        "credit_request_id": "Id",
        "information_event_id": "Int",
        "corrected_cd_communication_id": "Id",
        "correction_evidence_document_id": "Id",
    },
)
def post_correction(call: Call) -> dict:
    """Result: `{ok, event_id}` for a scoped corrected disclosure."""
    body = call.body
    event = trid_completion.post_correction(
        call.rt,
        call.path["application_id"],
        body["credit_request_id"],
        body["information_event_id"],
        body["corrected_cd_communication_id"],
        body["correction_evidence_document_id"],
        by=call.user["user_id"],
    )
    return {"ok": True, "event_id": event.event_id}


@operation(
    "trid.record_corrected_disclosure",
    "POST",
    "/applications/{application_id}/trid/corrected-disclosure",
    summary="Record delivery of an external corrected Closing Disclosure",
    roles=("loan_officer", "compliance"),
    body={
        "credit_request_id": "Id",
        "recipient_party_id": "Id",
        "method": "Text",
        "delivered_at": "Timestamp",
        "evidence_document_id": "Id",
        "version_reference": "Text",
        "change_kind": "Text",
        "change_value": "Text",
        "information_event_id": "Int?",
    },
)
def record_corrected_disclosure(call: Call) -> dict:
    """Result: `{ok, communication_id}` for an already-delivered external correction."""
    body = call.body
    identifier = trid_completion.record_corrected_disclosure(
        call.rt,
        call.path["application_id"],
        body["credit_request_id"],
        body["recipient_party_id"],
        body["method"],
        body["delivered_at"],
        body["evidence_document_id"],
        body["version_reference"],
        body["change_kind"],
        body["change_value"],
        body.get("information_event_id"),
        by=call.user["user_id"],
    )
    return {"ok": True, "communication_id": identifier}
