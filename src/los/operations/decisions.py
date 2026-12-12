"""Decision operations: the credit decision, the notice of action and the applicant's answer.

Specification Part II sections 3.11, 6.1, 7.3 (G-03, G-04) and 10 (CD-1, IC-1, IC-2). An operation here reads the
call and calls one function of `los.services.decision`. A refusal comes back as data: the blockers of a gate with
the specification ID of each, or the control that the act would break (403 `control`).
"""

from __future__ import annotations

from typing import Any

from los.errors import ControlError
from los.operations.closing import require_application
from los.operations.registry import Call, GateBlocked, NotFound, operation
from los.services import decision as decision_service
from los.workflow.gates import check
from los.workflow.states import status_of

MONITORING_LINE = "held apart from the credit file"
REQUEST = "compensating_control_request"
ATTRIBUTES = (
    "decision",
    "decided_at",
    "decided_by",
    "authority_basis",
    "risk_rating",
    "underwriting_standard_results",
    "exceptions",
    "adverse_reasons",
    "counteroffer_terms",
    "counteroffer_expires_at",
    "reasons_reviewed_by",
    "credit_reports_used",
    "decision_basis",
    "credit_narrative",
)


def _state(call: Call, application_id: str) -> dict[str, Any]:
    return {"application_id": application_id, "status": status_of(call.rt, application_id)}


def _decision_row(call: Call, decision_id: str) -> Any:
    row = call.rt.conn.execute(  # read model
        "SELECT id, application_id FROM credit_decision WHERE id = ?", (decision_id,)
    ).fetchone()
    if row is None:
        raise NotFound(f"there is no decision {decision_id}")
    return row


@operation(
    "decisions.record",
    "POST",
    "/applications/{application_id}/decision",
    summary="Record the credit decision",
    roles=("underwriter", "approver"),
    body={
        "decision": "Text",
        "risk_rating": "Int",
        "reasons": "List?",
        "counteroffer_terms": "Object?",
        "counteroffer_expires_at": "Date?",
        "applicant_requested_lower_amount": "Bool?",
        "approved_terms": "Object?",
        "credit_report_ids": "List?",
        "credit_score_ids_by_report": "Object?",
        "decision_basis": "Text?",
        "credit_narrative": "Text?",
        "dti_reliance": "Object?",
    },
)
def record_decision(call: Call) -> dict:
    """Result: `{"application_id", "status", "decision_id"}`. `decision` is `approve`, `approve_reduced`,
    `counteroffer` or `deny`. `reasons` is a ranked list of codes of `DenialReason`, never free text. The standard
    results and the exceptions on file are used (`underwriting.record_standards`). `credit_report_ids` are the
    credit reports that the decision used (`credit_reports.list`). `credit_score_ids_by_report` maps each report
    to the complete list of its scores used; an empty list says no score was used. A declaration does not by
    itself say the report was used. Omitted evidence requires review. `decision_basis` is `scored` or `judgmental`
    (the default). A `scored` decision is `approve` or `deny`, equal to the recommendation of
    `underwriting.scorecard`. It uses the reports of the scorecard, and a scored denial with no `reasons` takes
    the reasons of the score. `credit_narrative` replaces the draft for this decision and records the decider as
    its author. If the decision inherits the draft, it keeps the draft author's identity.
    `dti_reliance` maps each credit request to its current calculation ID when the decision used the ratio.
    An explicit null records that the decision did not use a ratio for that request.
    404 for an unknown application.
    403 `control` when the user has no authority for the amount (IC-1), a standard has no exception (CD-1) or a
    duty pair is broken (IC-2); nothing is recorded. 409 `gate_blocked` with the blockers of G-03. 409 `workflow`
    when the state does not allow the decision. 422 `invalid_fact` for a bad value, a credit report that is not
    a report of a party of the application, or a `scored` decision that the scorecard does not support."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    body = call.body
    details: dict[str, Any] = {"risk_rating": body["risk_rating"], "adverse_reasons": body.get("reasons") or ()}
    optional = ("counteroffer_terms", "counteroffer_expires_at", "applicant_requested_lower_amount", "approved_terms")
    for key in (
        *optional,
        "credit_report_ids",
        "credit_score_ids_by_report",
        "decision_basis",
        "credit_narrative",
        "dti_reliance",
    ):
        if key in body:
            details[key] = body[key]
    try:
        decision_id = decision_service.decide(
            call.rt, application_id, body["decision"], by=call.user["user_id"], **details
        )
    except ControlError as error:
        if getattr(error, "gate_result", None) is not None:
            raise GateBlocked(error.gate_result) from error
        if "G-03" in error.spec_ids:
            from los.workflow.decision import proposed_decision_terms

            proposal = proposed_decision_terms(
                call.rt,
                application_id,
                body["decision"],
                body.get("approved_terms"),
                body.get("counteroffer_terms"),
                body.get("applicant_requested_lower_amount", False),
            )
            raise GateBlocked(
                check(call.rt, "G-03", application_id, decision=body["decision"], proposed_terms=proposal)
            ) from error
        raise
    return {**_state(call, application_id), "decision_id": decision_id}


@operation(
    "decisions.get",
    "GET",
    "/applications/{application_id}/decision",
    summary="The decision on file with its reasons, its approver and the state of the notice of action",
)
def get_decision(call: Call) -> dict:
    """Result: `{"application_id", "status", "decision_id", "decision", "decided_at", "decided_by" (a list),
    "authority_basis", "risk_rating", "standards", "exceptions", "reasons" (a ranked list of `{"rank", "code"}`),
    "counteroffer_terms", "counteroffer_expires_at", "reasons_reviewed_by" (a list), "credit_reports_used" (a list
    of `{"credit_report_id", "credit_score_ids"}`), "decision_basis", "credit_narrative", "notice",
    "dti_reliance", "monitoring_information"}`. A value that is not on
    file is null. `notice` is `{"sent", "communication_ids", "sent_at", "received_at", "receipt_basis"}` for the
    original of N-01. `monitoring_information` is the one line `held apart from the credit file`. 404 for an
    unknown application or an application with no decision."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    rt = call.rt
    row = rt.conn.execute(  # read model
        "SELECT id FROM credit_decision WHERE application_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1",
        (application_id,),
    ).fetchone()
    if row is None:
        raise NotFound(f"the application {application_id} has no credit decision")
    decision_id = row["id"]
    from los.workflow.decision import decision_dti_reliance

    facts = rt.store.current("credit_decision", decision_id)
    value = {name: (facts[name].value if name in facts else None) for name in ATTRIBUTES}
    sent = rt.conn.execute(  # read model
        "SELECT communication_id, sent_at, received_at, receipt_basis FROM communication"
        " WHERE application_id = ? AND template_id = 'N-01' AND is_copy = 0 ORDER BY sent_at, rowid",
        (application_id,),
    ).fetchall()
    notice = {
        "sent": bool(sent),
        "communication_ids": [item["communication_id"] for item in sent],
        "sent_at": sent[-1]["sent_at"] if sent else None,
        "received_at": next((item["received_at"] for item in reversed(sent) if item["received_at"]), None),
        "receipt_basis": next((item["receipt_basis"] for item in reversed(sent) if item["receipt_basis"]), None),
    }
    return {
        **_state(call, application_id),
        "decision_id": decision_id,
        "decision": value["decision"],
        "decided_at": value["decided_at"],
        "decided_by": value["decided_by"],
        "authority_basis": value["authority_basis"],
        "risk_rating": value["risk_rating"],
        "standards": value["underwriting_standard_results"] or [],
        "exceptions": value["exceptions"] or [],
        "reasons": value["adverse_reasons"] or [],
        "counteroffer_terms": value["counteroffer_terms"],
        "counteroffer_expires_at": value["counteroffer_expires_at"],
        "reasons_reviewed_by": value["reasons_reviewed_by"] or [],
        "credit_reports_used": value["credit_reports_used"] or [],
        "decision_basis": value["decision_basis"],
        "credit_narrative": value["credit_narrative"],
        "dti_reliance": decision_dti_reliance(rt, application_id, decision_id),
        "notice": notice,
        "monitoring_information": MONITORING_LINE,
    }


@operation(
    "decisions.record_compensating_control",
    "POST",
    "/applications/{application_id}/compensating-controls",
    summary="Ask for a compensating control for a duty pair that one user did",
    roles=(
        "loan_officer",
        "customer_service_rep",
        "underwriter",
        "approver",
        "closer",
        "funding_authorizer",
        "funding_releaser",
        "compliance",
        "administrator",
    ),
    body={"pair": "Text", "reason": "Text", "first_users": "List", "second_user": "Text"},
)
def record_compensating_control(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "request_id", "status"}`. The status is `pending` until another user
    approves the request (`decisions.approve_compensating_control`). 404 for an unknown application. 403 `control`
    for a duty pair that is not known or an empty reason."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    body = call.body
    request_id = decision_service.request_compensating_control(
        call.rt,
        application_id,
        body["pair"],
        reason=body["reason"],
        first_users=body["first_users"],
        second_user=body["second_user"],
        by=call.user["user_id"],
    )
    return {"ok": True, "application_id": application_id, "request_id": request_id, "status": "pending"}


@operation(
    "decisions.approve_compensating_control",
    "POST",
    "/compensating-controls/{control_id}/approve",
    summary="Approve a request for a compensating control as another user",
    roles=("compliance",),
)
def approve_compensating_control(call: Call) -> dict:
    """Result: `{"ok": true, "request_id", "control_id", "status"}`. `{control_id}` in the path is the ID of the
    request that `decisions.record_compensating_control` returned. The approver is the user of the call. 404 for an
    unknown request. 403 `control` when the approver is the requester or one of the users of the pair, or the
    request is not pending (IC-2)."""
    request_id = call.path["control_id"]
    found = call.rt.conn.execute(  # read model
        f"SELECT id FROM {REQUEST} WHERE id = ?", (request_id,)
    ).fetchone()
    if found is None:
        raise NotFound(f"there is no compensating control request {request_id}")
    control_id = decision_service.approve_compensating_control(call.rt, request_id, by=call.user["user_id"])
    return {"ok": True, "request_id": request_id, "control_id": control_id, "status": "approved"}


@operation(
    "decisions.confirm_reasons",
    "POST",
    "/decisions/{decision_id}/confirm-reasons",
    summary="Confirm the adverse reasons of a decision against the file",
    roles=("underwriter", "approver", "compliance"),
)
def confirm_reasons(call: Call) -> dict:
    """Result: `{"ok": true, "decision_id", "application_id"}`. The reviewer is the user of the call and must not be
    the decider. 404 for an unknown decision. 403 `control` for the decider or a decision with no ranked reasons
    (G-04)."""
    decision_id = call.path["decision_id"]
    row = _decision_row(call, decision_id)
    decision_service.confirm_reasons(call.rt, decision_id, by=call.user["user_id"])
    return {"ok": True, "decision_id": decision_id, "application_id": row["application_id"]}


@operation(
    "decisions.send_notice",
    "POST",
    "/decisions/{decision_id}/notice",
    summary="Send the notice of action (N-01) for a decision",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"method": "Code"},
)
def send_notice(call: Call) -> dict:
    """Result: `{"ok": true, "decision_id", "application_id", "status", "communication_ids"}`: the original first,
    then the copies. An adverse action passes gate G-04 first. 404 for an unknown decision. 409 `gate_blocked` with
    the blockers of G-04. 403 `control` for an electronic notice with no consent (N-R3). 422 `invalid_fact` for a
    method that is not known."""
    decision_id = call.path["decision_id"]
    row = _decision_row(call, decision_id)
    application_id = row["application_id"]
    try:
        ids = decision_service.send_notice_of_action(
            call.rt, application_id, decision_id, by=call.user["user_id"], method=call.body["method"]
        )
    except ControlError as error:
        if "G-04" in error.spec_ids:
            raise GateBlocked(check(call.rt, "G-04", application_id, decision_id=decision_id)) from error
        raise
    return {"ok": True, "decision_id": decision_id, **_state(call, application_id), "communication_ids": ids}


@operation(
    "decisions.record_notice_receipt",
    "POST",
    "/applications/{application_id}/decision/notice-receipt",
    summary="Record the day that the applicant received the notice of action",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"received_on": "Date"},
)
def record_notice_receipt(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "communication_id", "received_on"}`. The receipt starts the review
    window (DL-19). 404 for an unknown application. 403 `control` when the receipt is recorded already."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    received_on = call.body["received_on"]
    communication_id = decision_service.record_notice_receipt(
        call.rt, application_id, received_on, by=call.user["user_id"]
    )
    return {
        "ok": True,
        "application_id": application_id,
        "communication_id": communication_id,
        "received_on": received_on,
    }


def _answer(call: Call, act: Any) -> dict:
    application_id = call.path["application_id"]
    require_application(call, application_id)
    act(call.rt, application_id, by=call.user["user_id"])
    return {"ok": True, **_state(call, application_id)}


@operation(
    "decisions.accept_counteroffer",
    "POST",
    "/applications/{application_id}/counteroffer/accept",
    summary="The applicant accepted the counteroffer",
    roles=("loan_officer", "customer_service_rep"),
)
def accept_counteroffer(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}`. The status is `approved`. 404 for an unknown
    application. 409 `workflow` when the application has no open counteroffer."""
    return _answer(call, decision_service.accept_counteroffer)


@operation(
    "decisions.reject_counteroffer",
    "POST",
    "/applications/{application_id}/counteroffer/reject",
    summary="The applicant refused the counteroffer",
    roles=("loan_officer", "customer_service_rep"),
)
def reject_counteroffer(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}`. The status is `denied`. 404 for an unknown application.
    409 `workflow` when the application has no open counteroffer."""
    return _answer(call, decision_service.reject_counteroffer)


@operation(
    "decisions.accept_commitment",
    "POST",
    "/applications/{application_id}/commitment/accept",
    summary="The applicant accepted the commitment",
    roles=("loan_officer", "customer_service_rep"),
)
def accept_commitment(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}`. The status is `closing_prep`. 404 for an unknown
    application. 409 `workflow` when the application is not `approved`."""
    return _answer(call, decision_service.accept_commitment)


@operation(
    "decisions.commitment_not_accepted",
    "POST",
    "/applications/{application_id}/commitment/not-accepted",
    summary="The applicant did not accept the commitment in time",
    roles=("loan_officer", "customer_service_rep"),
)
def commitment_not_accepted(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}`. The status is `approved_not_accepted`. 404 for an
    unknown application. 409 `workflow` when the application is not `approved`."""
    return _answer(call, decision_service.commitment_not_accepted)
