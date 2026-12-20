"""Valuation operations: order a valuation of a collateral, complete it, and mark the one that the decision relies on.

Specification Part II section 3.5 (`VALUATION`). An operation here reads the call and calls one service function.
"""

from __future__ import annotations

import json
import sqlite3

from los.errors import ControlError, FactError
from los.operations.applications import current_values, decode_values
from los.operations.registry import Call, NotFound, operation
from los.reports.worklists import _address_text as address_text
from los.services import disclosures
from los.services import valuation as valuation_service
from los.spec import implements

DATA_ENTRY_KINDS = valuation_service.DATA_ENTRY_KINDS
# The facts of the collateral that the appraiser reads. No amount, price or term of the credit is here (D-1).
DESK_COLLATERAL = ("legal_description", "acres", "construction_method", "residential_units")
# The facts of a completed result that the appraiser reads back.
DESK_RESULT = (
    "valuation_kind",
    "value",
    "value_basis",
    "effective_date",
    "report_date",
    "approaches_used",
    "approaches_excluded_reason",
    "credential",
    "credential_state",
    "credential_expiry",
    "interior_inspection",
    "independence_attestation",
    "no_target_value_certification",
)


@operation(
    "valuations.select_hpml_limit",
    "POST",
    "/credit-requests/{credit_request_id}/hpml-limit",
    summary="Select the verified FHFA county limit",
    roles=("underwriter", "compliance"),
    body={"collateral_id": "Id"},
)
@implements("AR-05")
def select_hpml_limit(call: Call) -> dict:
    """Resolve the limit for the linked property and current rate date."""
    fact_id = valuation_service.record_hpml_limit(
        call.rt, call.path["credit_request_id"], call.body["collateral_id"], by=call.user["user_id"]
    )
    return {"fact_id": fact_id}


@operation(
    "valuations.record_hpml_prior_sale_review",
    "POST",
    "/credit-requests/{credit_request_id}/hpml-prior-sale-review",
    summary="Record the written HPML prior sale review",
    roles=("underwriter", "compliance"),
    body={"evidence": "Object"},
)
@implements("AR-05")
def record_hpml_prior_sale_review(call: Call) -> dict:
    """Attest to written sale and agreement records for the current request and collateral facts."""
    fact_id = valuation_service.record_hpml_prior_sale_review(
        call.rt, call.path["credit_request_id"], call.body["evidence"], by=call.user["user_id"]
    )
    return {"fact_id": fact_id}


def _exists(call: Call, entity: str, entity_id: str) -> None:
    if call.rt.conn.execute(f'SELECT 1 FROM "{entity}" WHERE id = ?', (entity_id,)).fetchone() is None:  # read model
        raise NotFound(f"there is no {entity} {entity_id}")


@implements("IC-2")
def _check_completer(call: Call, valuation_id: str, facts: dict) -> None:
    """Refuse a user who may not complete this valuation. The stored kind and the new kind both count."""
    stored = current_values(call, "valuation", valuation_id)
    kinds = {kind for kind in (stored.get("valuation_kind"), facts.get("valuation_kind")) if kind}
    roles = set(call.user["roles"])
    if kinds and kinds <= DATA_ENTRY_KINDS:
        if roles & {"loan_officer", "customer_service_rep"}:
            return
        raise ControlError(
            "A loan officer or a customer service representative completes this kind of valuation.",
            spec_ids=("IC-2",),
        )
    evaluator = stored.get("evaluator_party_id")
    is_evaluator = evaluator is not None and call.user["party_id"] == evaluator
    if "appraiser" in roles and is_evaluator and facts.get("evaluator_party_id", evaluator) == evaluator:
        return
    raise ControlError("Only the appraiser who is the evaluator of the order completes it.", spec_ids=("IC-2",))


@operation(
    "valuations.order",
    "POST",
    "/collateral/{collateral_id}/valuations",
    summary="Order a valuation of a collateral",
    roles=("loan_officer", "customer_service_rep"),
    body={"evaluator_party_id": "Id"},
)
def order_valuation(call: Call) -> dict:
    """Result: `{"ok": true, "valuation_id"}`. 404 for an unknown collateral. 422 `invalid_fact` for a collateral
    that no application holds, or an evaluator that owns the collateral or has a role other than `evaluator` on the
    application."""
    collateral_id = call.path["collateral_id"]
    _exists(call, "collateral", collateral_id)
    valuation_id = valuation_service.order_valuation(
        call.rt, collateral_id, by=call.user["user_id"], evaluator_party_id=call.body["evaluator_party_id"]
    )
    return {"ok": True, "valuation_id": valuation_id}


@operation(
    "valuations.complete",
    "POST",
    "/valuations/{valuation_id}/complete",
    summary="Store the result of a valuation",
    roles=("appraiser", "loan_officer", "customer_service_rep"),
    body={"facts": "Object", "document_id": "Id?"},
)
def complete_valuation(call: Call) -> dict:
    """Result: `{"ok": true, "valuation_id"}`. `facts` has the attributes of `valuation` as text (for example
    `value`). `completed_at` is the clock time unless `facts` has it. 404 for an unknown valuation. 422
    `invalid_fact` for a value that the catalog refuses. 403 `control`: only the appraiser who is the evaluator of
    the order completes a valuation of the kind `appraisal` or `valuation`, or one with no kind. Only the loan officer
    and the customer service representative complete the other kinds.

    Optional `document_id` links an application-recorded appraisal report with source, hash and receipt time no later
    than completion. Its fact versions and the event evidence are preserved. An absent document keeps the prior flow.

    422 `invalid_fact` for a valuation of the kind `appraisal` or `valuation`, or with no kind, when `facts` does not
    have `independence_attestation` true, `no_target_value_certification` true and a `credential`."""
    valuation_id = call.path["valuation_id"]
    _exists(call, "valuation", valuation_id)
    facts = decode_values(call, "valuation", call.body["facts"])
    _check_completer(call, valuation_id, facts)
    valuation_service.complete_valuation(
        call.rt, valuation_id, facts, by=call.user["user_id"], document_id=call.body.get("document_id")
    )
    return {"ok": True, "valuation_id": valuation_id}


@operation(
    "valuations.revise",
    "POST",
    "/valuations/{valuation_id}/revisions",
    summary="Record a sourced successor to a completed valuation",
    roles=("appraiser",),
    body={"facts": "Object", "predecessor_event_id": "Int", "document_id": "Id", "reason": "Text"},
)
def revise_valuation(call: Call) -> dict:
    valuation_id = call.path["valuation_id"]
    _exists(call, "valuation", valuation_id)
    facts = decode_values(call, "valuation", call.body["facts"])
    _check_completer(call, valuation_id, facts)
    try:
        events = valuation_service.revise_valuation(
            call.rt,
            valuation_id,
            facts,
            by=call.user["user_id"],
            predecessor_event_id=call.body["predecessor_event_id"],
            document_id=call.body["document_id"],
            reason=call.body["reason"],
        )
    except sqlite3.IntegrityError as error:
        raise FactError("The valuation version could not be recorded; reload and review it.") from error
    except sqlite3.OperationalError as error:
        if "locked" not in str(error).lower() and "busy" not in str(error).lower():
            raise
        raise FactError("The valuation is being changed; reload and retry.") from error
    return {"ok": True, "valuation_id": valuation_id, "event_ids": events}


@operation(
    "valuations.rely_on",
    "POST",
    "/valuations/{valuation_id}/rely-on",
    summary="Mark the valuation that the decision relies on",
    roles=("underwriter", "approver"),
    body={},
)
def rely_on_valuation(call: Call) -> dict:
    """Result: `{"ok": true, "valuation_id"}`. The other valuations of the collateral are no longer relied on.
    404 for an unknown valuation."""
    valuation_id = call.path["valuation_id"]
    _exists(call, "valuation", valuation_id)
    valuation_service.mark_relied_on(call.rt, valuation_id, by=call.user["user_id"])
    return {"ok": True, "valuation_id": valuation_id}


def _desk(call: Call) -> list:
    """The valuation rows that are ordered from the evaluator party of the user."""
    party_id = call.user["party_id"]
    if not party_id:
        return []
    rows = call.rt.conn.execute(  # read model
        "SELECT id, collateral_id, created_at, created_by FROM valuation ORDER BY created_at, rowid"
    ).fetchall()
    return [row for row in rows if current_values(call, "valuation", row["id"]).get("evaluator_party_id") == party_id]


def _desk_row(call: Call, row) -> dict:
    """One order of the desk: the order, the collateral and the property address."""
    valuation = current_values(call, "valuation", row["id"])
    collateral = current_values(call, "collateral", row["collateral_id"])
    labels = {item.code: item.label for item in call.rt.catalog.codes("CollateralType")}
    user = call.rt.conn.execute(  # read model
        "SELECT display_name FROM app_user WHERE user_id = ?", (row["created_by"],)
    ).fetchone()
    complete = valuation.get("completed_at") is not None
    return {
        "valuation_id": row["id"],
        "collateral": labels.get(collateral.get("collateral_type"), "Collateral"),
        "property_address": address_text(collateral.get("address")),
        "ordered_at": row["created_at"],
        "ordered_by": user["display_name"] if user else None,
        "complete": complete,
        "completed_at": valuation.get("completed_at"),
        "valuation_kind": valuation.get("valuation_kind"),
        "value": valuation.get("value") if complete else None,
    }


@operation(
    "valuations.mine",
    "GET",
    "/valuations/mine",
    summary="List the valuations that are ordered from the evaluator party of the user",
    roles=("appraiser",),
)
@implements("053")
def my_valuations(call: Call) -> dict:
    """Result: `{"items": [{"valuation_id", "collateral", "property_address", "ordered_at", "ordered_by", "complete",
    "completed_at", "valuation_kind", "value"}]}`. The valuations that are not complete come first. `value` is null
    until the valuation is complete. The result has no fact of the credit request."""
    items = [_desk_row(call, row) for row in _desk(call)]
    return {"items": sorted(items, key=lambda item: item["complete"])}


@operation(
    "valuations.desk_item",
    "GET",
    "/valuations/{valuation_id}/desk",
    summary="Show one valuation order of the user, with the collateral",
    roles=("appraiser",),
)
@implements("053")
def desk_item(call: Call) -> dict:
    """Result: a row of `valuations.mine`, with `collateral_facts` and `result` (the facts of the completed
    valuation, or `{}`). 404 for a valuation that is not ordered from the party of the user."""
    valuation_id = call.path["valuation_id"]
    row = next((item for item in _desk(call) if item["id"] == valuation_id), None)
    if row is None:
        raise NotFound(f"there is no valuation {valuation_id} on your desk")
    found = _desk_row(call, row)
    collateral = current_values(call, "collateral", row["collateral_id"])
    valuation = current_values(call, "valuation", valuation_id)
    found["collateral_facts"] = {key: collateral[key] for key in DESK_COLLATERAL if collateral.get(key) is not None}
    found["result"] = {key: valuation[key] for key in DESK_RESULT if key in valuation} if found["complete"] else {}
    if found["complete"]:
        rows = call.rt.conn.execute(
            "SELECT event_id, facts_json FROM valuation_version WHERE valuation_id = ? ORDER BY event_id",
            (valuation_id,),
        ).fetchall()
        if rows:
            found["result"]["version_event_id"] = rows[-1]["event_id"]
            found["result"]["versions"] = [
                {
                    "event_id": row["event_id"],
                    "facts": {k: v for k, v in json.loads(row["facts_json"]).items() if k in DESK_RESULT},
                }
                for row in rows
            ]
    return found


@operation(
    "valuations.record_waiver",
    "POST",
    "/applications/{application_id}/valuation-waivers",
    summary="Record an applicant appraisal copy timing waiver",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={
        "applicant_party_id": "Id",
        "waived_at": "Timestamp",
        "form": "Code",
        "evidence": "Text",
        "affirmative": "Bool",
        "version_event_id": "Int?",
    },
)
def record_waiver(call: Call) -> dict:
    """Record an affirmative oral or written applicant waiver and its evidence. This does not decide validity."""
    event = disclosures.record_appraisal_waiver(
        call.rt, call.path["application_id"], by=call.user["user_id"], **call.body
    )
    return {"ok": True, "event_id": event.event_id}


@operation(
    "valuations.record_copy",
    "POST",
    "/applications/{application_id}/valuation-copies",
    summary="Record delivery evidence for a valuation version",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={
        "valuation_id": "Id",
        "version_event_id": "Int",
        "recipient_party_id": "Id",
        "method": "Code",
        "delivered_at": "Timestamp",
        "received_at": "Timestamp?",
        "receipt_evidence": "Text?",
        "prior_version_event_id": "Int?",
        "revision_description": "Text?",
        "no_value_calculation_method_impact": "Bool?",
    },
)
def record_copy(call: Call) -> dict:
    """Record delivery of the completed EV-08 version. Receipt needs separate evidence. A revision may name its
    prior EV-08 version, describe the changes and state whether value, calculation and method are unaffected.
    For mail, `delivered_at` is the dispatch time, not proof of receipt.
    This act does not decide whether a waiver or delivery is timely."""
    event = disclosures.record_valuation_copy(
        call.rt, call.path["application_id"], by=call.user["user_id"], **call.body
    )
    return {"ok": True, "event_id": event.event_id}
