"""Typed flood determination completion and its selectable evidence."""

import sqlite3

from los.errors import FactError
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
    "flood.record_order_evidence",
    "POST",
    "/applications/{application_id}/flood-order-evidence",
    summary="Record observed flood order and determination evidence",
    roles=("loan_officer", "compliance"),
    body={
        "deadline_id": "Int",
        "completion_event_id": "Int",
        "order_document_id": "Id",
        "order_reference": "Text",
        "ordered_at": "Timestamp",
        "determined_at": "Timestamp",
    },
)
def record_order_evidence(call: Call) -> dict:
    """Record an observed order for an existing exact completed occurrence; no order is sent."""
    try:
        event = flood_completion.record_order_evidence(
            call.rt,
            _application(call),
            call.body["deadline_id"],
            call.body["completion_event_id"],
            call.body["order_document_id"],
            call.body["order_reference"],
            call.body["ordered_at"],
            call.body["determined_at"],
            by=call.user["user_id"],
        )
    except sqlite3.OperationalError as error:
        if "locked" not in str(error).lower() and "busy" not in str(error).lower():
            raise
        raise FactError("The occurrence is being updated; reload and retry.") from error
    return {"ok": True, "event_id": event.event_id}


@operation(
    "flood.order_evidence",
    "GET",
    "/applications/{application_id}/flood-order-evidence/{deadline_id}",
    summary="Read current observed flood order evidence",
    roles=("loan_officer", "compliance", "examiner"),
)
def order_evidence(call: Call) -> dict:
    """A stale or unverifiable record is returned as review, without making a legal finding."""
    try:
        deadline_id = int(call.path["deadline_id"])
    except ValueError:
        raise FactError("Select a flood determination deadline.") from None
    evidence = flood_completion.current_order_evidence(call.rt, _application(call), deadline_id)
    return {"status": "recorded" if evidence else "review", "evidence": evidence}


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


@operation(
    "flood.record_notice_timing_review",
    "POST",
    "/applications/{application_id}/flood-notice-timing-reviews",
    summary="Record an independent flood notice timing review",
    roles=("compliance",),
    body={
        "deadline_id": "Int",
        "receipt_event_id": "Int",
        "closing_date": "Date",
        "document_id": "Id",
        "reason": "Text",
        "affirmative": "Bool",
    },
)
def record_notice_timing_review(call: Call) -> dict:
    """Record a documented short-interval review for one current borrower notice duty."""
    from los.services import flood_timing_review

    event = flood_timing_review.record(
        call.rt,
        _application(call),
        call.body["deadline_id"],
        call.body["receipt_event_id"],
        call.body["closing_date"],
        call.body["document_id"],
        call.body["reason"],
        call.body["affirmative"],
        by=call.user["user_id"],
    )
    return {"ok": True, "event_id": event.event_id}


@operation(
    "flood.record_notice_policy_review",
    "POST",
    "/applications/{application_id}/flood-notice-policy-reviews",
    summary="Record flood notice servicing and content review",
    roles=("compliance",),
    body={
        "deadline_id": "Int",
        "document_id": "Id",
        "servicing": "Text",
        "servicer": "Text",
        "identified_at": "Timestamp?",
        "transmitted_at": "Timestamp?",
        "content_review": "Text",
        "comparison_review": "Text",
        "prompt_review": "Text?",
        "content_approved": "Bool",
        "comparison_complete": "Bool",
        "prompt_confirmed": "Bool?",
    },
)
def record_notice_policy_review(call: Call) -> dict:
    """Record the evidence for one current flood notice duty."""
    from los.services import flood_notice_review

    event = flood_notice_review.record(
        call.rt,
        _application(call),
        call.body["deadline_id"],
        call.body["document_id"],
        call.body["servicing"],
        call.body["servicer"],
        call.body.get("identified_at"),
        call.body.get("transmitted_at"),
        call.body["content_review"],
        call.body["comparison_review"],
        call.body.get("prompt_review"),
        call.body["content_approved"],
        call.body["comparison_complete"],
        call.body.get("prompt_confirmed"),
        by=call.user["user_id"],
    )
    return {"ok": True, "event_id": event.event_id}


@operation(
    "flood.record_policy_dispute_review",
    "POST",
    "/applications/{application_id}/flood-policy-dispute-reviews",
    summary="Record a qualified flood policy dispute review",
    roles=("compliance",),
    body={
        "credit_request_id": "Id",
        "policy_id": "Id",
        "document_id": "Id",
        "qualification": "Text",
        "dispute": "Text",
        "decision": "Text",
    },
)
def record_policy_dispute_review(call: Call) -> dict:
    """Record a documented qualified review of a private or mutual-aid policy dispute."""
    from los.services import flood_policy_review

    event = flood_policy_review.record(
        call.rt,
        _application(call),
        call.body["credit_request_id"],
        call.body["policy_id"],
        call.body["document_id"],
        call.body["qualification"],
        call.body["dispute"],
        call.body["decision"],
        by=call.user["user_id"],
    )
    return {"ok": True, "event_id": event.event_id}
