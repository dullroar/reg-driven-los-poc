"""Credit review operations: the request, the committee, the independent evaluation and the committee decision.

Specification Part II sections 6.1 and 7.2 (DL-19 to DL-23) and requirement 079. An operation here reads the call and
calls one function of `los.services.review`. A request that is out of time is not an error: the result says so.
"""

from __future__ import annotations

from typing import Any

from los.operations.closing import require_application
from los.operations.registry import Call, operation
from los.services import review as review_service
from los.workflow.states import status_of


def _state(call: Call, application_id: str) -> dict[str, Any]:
    return {"application_id": application_id, "status": status_of(call.rt, application_id)}


@operation(
    "reviews.request",
    "POST",
    "/applications/{application_id}/review",
    summary="Handle the written request for credit review of a denial",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"received_on": "Date", "party_id": "Id?"},
)
def request_review(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status", "timely", "reason", "party_id"}`. A request in time moves the
    application from `denied` to `under_review`. A request out of time gives status 200 with `timely` false, and
    the state does not change (AT-16). Optional `party_id` selects a primary applicant; the designated recipient
    is the default. 404 for an unknown application. 409 `workflow` when the application is not
    `denied`."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    found = review_service.request_review(
        call.rt, application_id, call.body["received_on"], by=call.user["user_id"], party_id=call.body.get("party_id")
    )
    return {
        "ok": True,
        **_state(call, application_id),
        "timely": found.timely,
        "reason": found.reason,
        "party_id": found.party_id,
    }


@operation(
    "reviews.schedule_committee",
    "POST",
    "/applications/{application_id}/review/committee",
    summary="Set the date of the credit review committee",
    roles=("approver", "compliance"),
    body={"meeting_date": "Date", "applicant_waived_notice": "Bool?"},
)
def schedule_committee(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status", "meeting_date"}`. 404 for an unknown application. 403
    `control` when the date leaves less than the notice period (DL-20). 409
    `workflow` when the application is not `under_review`."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    meeting_date = call.body["meeting_date"]
    review_service.schedule_committee(
        call.rt,
        application_id,
        meeting_date,
        by=call.user["user_id"],
        applicant_waived_notice=bool(call.body.get("applicant_waived_notice", False)),
    )
    return {"ok": True, **_state(call, application_id), "meeting_date": meeting_date}


@operation(
    "reviews.record_committee_meeting",
    "POST",
    "/applications/{application_id}/review/committee/meeting",
    summary="Record the actual credit review committee meeting",
    roles=("approver", "compliance"),
    body={"meeting_date": "Date", "document_id": "Id"},
)
def record_committee_meeting(call: Call) -> dict:
    """Record a dated meeting with a retained source for this review."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    event = review_service.record_committee_meeting(
        call.rt, application_id, call.body["meeting_date"], call.body["document_id"], by=call.user["user_id"]
    )
    return {"ok": True, "application_id": application_id, "event_id": event.event_id}


@operation(
    "reviews.request_evaluation",
    "POST",
    "/applications/{application_id}/review/evaluation",
    summary="Record that the applicant asked for an independent evaluation",
    roles=("loan_officer", "customer_service_rep", "compliance"),
)
def request_evaluation(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status"}`. 404 for an unknown application. 409 `workflow` when the
    application is not `under_review`."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    review_service.request_independent_evaluation(call.rt, application_id, by=call.user["user_id"])
    return {"ok": True, **_state(call, application_id)}


@operation(
    "reviews.evaluator_list_sent",
    "POST",
    "/applications/{application_id}/review/evaluation/list-sent",
    summary="Record that the list of three evaluators went to the applicant",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"evaluators": "List"},
)
def evaluator_list_sent(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status", "evaluators"}`. 404 for an unknown application. 422
    `invalid_fact` when the list does not hold exactly three different names."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    evaluators = call.body["evaluators"]
    review_service.evaluator_list_sent(call.rt, application_id, evaluators, by=call.user["user_id"])
    return {"ok": True, **_state(call, application_id), "evaluators": evaluators}


@operation(
    "reviews.evaluator_engaged",
    "POST",
    "/applications/{application_id}/review/evaluation/engaged",
    summary="Record that the applicant engaged an evaluator from the list",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"evaluator": "Text"},
)
def evaluator_engaged(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status", "evaluator"}`. 404 for an unknown application. 409
    `workflow` when no list was sent. 422 `invalid_fact` for a name that is not on the list."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    evaluator = call.body["evaluator"]
    review_service.evaluator_engaged(call.rt, application_id, evaluator, by=call.user["user_id"])
    return {"ok": True, **_state(call, application_id), "evaluator": evaluator}


@operation(
    "reviews.committee_decision",
    "POST",
    "/applications/{application_id}/review/decision",
    summary="Record the committee decision and send the notice of it",
    roles=("approver",),
    body={"upheld": "Bool", "reasons": "List?"},
)
def committee_decision(call: Call) -> dict:
    """Result: `{"ok": true, "application_id", "status", "upheld", "communication_ids"}`. Upheld: the status is
    `denied`; reversed: the status is `underwriting`. `reasons` is a list of codes of `DenialReason`. 404 for an
    unknown application. 409 `workflow` when the application is not `under_review`. 422 `invalid_fact` for an
    upheld denial with no reason or a code that is not known."""
    application_id = call.path["application_id"]
    require_application(call, application_id)
    upheld = call.body["upheld"]
    ids = review_service.committee_decision(
        call.rt, application_id, upheld, call.body.get("reasons") or [], by=call.user["user_id"]
    )
    return {"ok": True, **_state(call, application_id), "upheld": upheld, "communication_ids": ids}


@operation(
    "reviews.reasons_requested",
    "POST",
    "/applications/{application_id}/review/reasons-requested",
    summary="Record an applicant's request for specific reasons",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"notice_event_id": "Int", "party_id": "Id", "requested_on": "Date", "evidence_reference": "Text"},
)
def reasons_requested(call: Call) -> dict:
    """Record the applicant, exact notice and request evidence. Result: `{"ok": true, "event_id": int}`.

    404 for an unknown application; 422 when the notice, applicant, date or evidence does not qualify.
    """
    aid = call.path["application_id"]
    require_application(call, aid)
    e = review_service.reasons_requested(call.rt, aid, **call.body, by=call.user["user_id"])
    return {"ok": True, "event_id": e.event_id}


@operation(
    "reviews.reasons_delivered",
    "POST",
    "/applications/{application_id}/review/reasons-delivered",
    summary="Record delivery of specific reasons for an applicant's request",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"deadline_id": "Int", "delivered_on": "Date", "evidence_reference": "Text"},
)
def reasons_delivered(call: Call) -> dict:
    """Record delivery against the exact DL-11 row. Result: `{"ok": true, "event_id": int}`.

    404 for an unknown application; 422 for invalid scope, chronology or evidence.
    """
    aid = call.path["application_id"]
    require_application(call, aid)
    e = review_service.reasons_delivered(call.rt, aid, **call.body, by=call.user["user_id"])
    return {"ok": True, "event_id": e.event_id}


@operation(
    "reviews.evaluator_list_received",
    "POST",
    "/applications/{application_id}/review/evaluation/list-received",
    summary="Record an applicant's receipt of the evaluator list",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={"list_event_id": "Int", "party_id": "Id", "received_on": "Date", "evidence_reference": "Text"},
)
def evaluator_list_received(call: Call) -> dict:
    """Record receipt linked to the sent list and applicant. Result: `{"ok": true, "event_id": int}`.

    404 for an unknown application; 422 for invalid scope, chronology or evidence.
    """
    aid = call.path["application_id"]
    require_application(call, aid)
    e = review_service.evaluator_list_received(call.rt, aid, **call.body, by=call.user["user_id"])
    return {"ok": True, "event_id": e.event_id}


@operation(
    "reviews.evaluation_contract_entered",
    "POST",
    "/applications/{application_id}/review/evaluation/contract-entered",
    summary="Record the applicant's written evaluation contract",
    roles=("loan_officer", "customer_service_rep", "compliance"),
    body={
        "deadline_id": "Int",
        "evaluator": "Text",
        "entered_on": "Date",
        "contract_reference": "Text",
        "lender_standards_attested": "Bool",
    },
)
def evaluation_contract_entered(call: Call) -> dict:
    """Record a written contract for an evaluator on the received list, with standards attested.

    Result: `{"ok": true, "event_id": int}`. 404 for an unknown application; 422 for invalid scope,
    evaluator, chronology or evidence.
    """
    aid = call.path["application_id"]
    require_application(call, aid)
    e = review_service.evaluation_contract_entered(call.rt, aid, **call.body, by=call.user["user_id"])
    return {"ok": True, "event_id": e.event_id}


@operation(
    "reviews.completion_options",
    "GET",
    "/applications/{application_id}/review/completion-options",
    summary="List the notices, evaluator lists and deadlines for review completion",
    roles=("loan_officer", "customer_service_rep", "compliance", "examiner"),
)
def completion_options(call: Call) -> dict:
    """Result: `notices`, `lists` and `deadlines` offer source IDs and dates for completion acts.

    Notices identify the actual recipient, lists identify the sent names, and deadlines identify the exact
    applicant and trigger. 404 for an unknown application.
    """
    from los.deadlines.engine import deadlines_of
    from los.deadlines.fca_notice_evidence import written_notice_sends
    from los.workflow.events import events_of

    aid = call.path["application_id"]
    require_application(call, aid)
    notices = []
    for event in events_of(call.rt, aid, "EV-11"):
        decision_id = event.payload.get("decision_id")
        if not isinstance(decision_id, str):
            continue
        for party, sent in written_notice_sends(call.rt, aid, decision_id).items():
            if sent.event_id == event.event_id:
                notices.append(
                    {"event_id": event.event_id, "party_id": party, "date": event.occurred_at.date().isoformat()}
                )
    received = {
        (event.payload.get("list_event_id"), event.payload.get("party_id"))
        for event in events_of(call.rt, aid, "evaluator_list_received")
    }
    lists = []
    for event in events_of(call.rt, aid, "evaluator_list_provided"):
        scope = review_service.evaluator_list_scope(call.rt, aid, event)
        if scope is None:
            continue
        party_id = scope[0].payload["party_id"]
        if (event.event_id, party_id) not in received:
            lists.append(
                {
                    "event_id": event.event_id,
                    "date": event.occurred_at.date().isoformat(),
                    "evaluators": event.payload.get("evaluators", []),
                    "party_id": party_id,
                }
            )
    deadlines = [
        {
            "deadline_id": row.deadline_id,
            "rule_id": row.deadline_rule_id,
            "party_id": row.subject_id,
            "due_at": row.due_at.isoformat() if row.due_at else None,
        }
        for row in deadlines_of(call.rt, aid)
        if row.deadline_rule_id in ("DL-11", "DL-23")
        and row.cls == "M"
        and row.status in ("open", "missed")
        and row.satisfied_by_event_id is None
    ]
    return {"notices": notices, "lists": lists, "deadlines": deadlines}
