"""Decision screens: gate G-03, the underwriting standards, the credit decision, the notice of action, the
applicant's answer and the credit review.

Specification Part II sections 3.11, 6.1, 7.3 (G-03, G-04) and 10 (CD-1, IC-1, IC-2). Every act is one operation.
This module never calls an operation of the area `monitoring`. The page shows one line about it.
"""

from __future__ import annotations

from typing import Annotated, Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request

from los.web.deps import (
    _resolved,
    error_context,
    helpers_for,
    money,
    nominal_from_recorded,
    operate,
    redirect,
    render,
    require_role,
    stop_error_context,
)
from los.web.routes.applications import _known_names, plain, words

router = APIRouter()

# The roles that have an act or a read on this page. The operation of each act checks its own roles.
ROLES = ("underwriter", "approver", "loan_officer", "customer_service_rep", "compliance", "examiner")
RoleDep = Annotated[dict, Depends(require_role(*ROLES))]
DECISIONS = [
    ("approve", "Approve"),
    ("approve_reduced", "Approve a reduced amount"),
    ("counteroffer", "Counteroffer"),
    ("deny", "Deny"),
]
METHODS = [
    ("in_person", "In person"),
    ("us_mail", "US mail"),
    ("courier", "Courier"),
    ("electronic", "Electronic"),
]
TERM_FIELDS = [
    ("amount", "Amount"),
    ("rate", "Rate"),
    ("maturity_date", "Maturity date"),
    ("first_payment_date", "First payment date"),
    ("accrual_basis", "Accrual basis"),
    ("payment_frequency", "Payment frequency"),
    ("payment_amount", "Payment amount"),
]
RANKS = (1, 2, 3)
PAIRS = [
    ("enter_facts_vs_approve", "Enter the facts and approve"),
    ("order_valuation_vs_decide", "Order a valuation and decide"),
    ("authorize_vs_release", "Authorize and release"),
    ("change_payee_vs_release", "Change the payee and release"),
]
BEFORE_DECISION = ("inquiry", "received", "incomplete", "complete", "underwriting")
# The acts of the page. The page names the roles of an act that it does not show.
ACTS = (
    "underwriting.get",
    "underwriting.scorecard",
    "underwriting.record_narrative",
    "underwriting.record_standards",
    "underwriting.add_exception",
    "decisions.record",
    "decisions.approve_compensating_control",
    "decisions.confirm_reasons",
    "decisions.send_notice",
    "decisions.record_notice_receipt",
    "decisions.accept_counteroffer",
    "decisions.accept_commitment",
    "reviews.request",
    "reviews.schedule_committee",
    "reviews.request_evaluation",
    "reviews.reasons_requested",
    "reviews.reasons_delivered",
    "reviews.evaluator_list_received",
    "reviews.evaluation_contract_entered",
    "reviews.committee_decision",
)
# Stored wording of an operation or a code set that uses a word that the glossary does not allow.
WORDING = (
    ("a gate blocks this act", "A gate does not permit this act"),
    ("against the file", "against the application"),
    ("recent requests for", "recent inquiries about"),
    ("'not_scored'", '"Not scored"'),
)
# The recommendation of the scorecard in words, and the decision that a scored act records for it.
RECOMMENDATIONS = {
    "approve": "Approve",
    "refer": "Send to a Credit Analyst",
    "decline": "Decline",
    "not_scored": "Not scored",
}
SCORED_DECISIONS = {"approve": "approve", "decline": "deny"}
DECISION_STATES = ("underwriting", "counter_offered", "denied", "under_review", "approved")


def _fail(outcome) -> HTTPException:
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _posted(form: Any) -> dict[str, str]:
    return {key: text.strip() for key, text in form.items() if isinstance(text, str)}


def _items(outcome) -> list[dict]:
    return outcome.data.get("items", []) if outcome.ok else []


def _codes(request: Request, code_set: str) -> list[tuple[str, str]]:
    return [
        (item["code"], item["label"])
        for item in _items(operate(request, "catalog.code_set", path={"code_set": code_set}))
    ]


def _glossary(text: str) -> str:
    for found, wording in WORDING:
        text = text.replace(found, wording)
    return text


def _role_labels(request: Request) -> dict[str, str]:
    return {item["role"]: item["label"] for item in _items(operate(request, "system.roles"))}


def _who(request: Request) -> dict[str, str]:
    """For each act of the page, the labels of the roles that may do it."""
    labels = _role_labels(request)
    roles = {item["name"]: item["roles"] for item in _items(operate(request, "system.operations"))}
    return {name: ", ".join(labels.get(role, words(role)) for role in roles.get(name) or []) for name in ACTS}


def _sentence(request: Request, text: str, known: dict[str, str]) -> str:
    """Stored text of an operation in the words of the screen: a status label for a quoted status code."""
    for code, label in _codes(request, "AppStatus"):
        text = text.replace(f"'{code}'", f'"{label}"')
    for user in _items(operate(request, "users.list")):
        known = {**known, user["user_id"]: user["display_name"]}
    return _glossary(plain(text, known))


def _blocker_view(request: Request, blocker: dict, known: dict[str, str]) -> dict:
    """One blocker with the sentence, the name of the rule and the citation. The page shows no code."""
    spec_id = blocker.get("spec_id")
    with helpers_for(request):
        found = _resolved(f"spec:{spec_id}") if spec_id else {"found": False, "citation": ""}
    return {
        **blocker,
        "text": _sentence(request, blocker["text"], known),
        "rule_name": plain(found["text"]) if found["found"] else "Requirement",
        "citation": found["citation"],
    }


def _blockers(request: Request, application_id: str, gate_id: str, known: dict[str, str], **query: str) -> list[dict]:
    outcome = operate(
        request, "gates.check", path={"application_id": application_id, "gate_id": gate_id}, query=query or None
    )
    found = outcome.data["blockers"] if outcome.ok else []
    return [_blocker_view(request, blocker, known) for blocker in found]


def _authority(request: Request, delegation_id: str | None) -> str:
    """The delegation that authorized the decision, in words."""
    items = _items(operate(request, "parameters.delegations"))
    row = next((item for item in items if item["delegation_id"] == delegation_id), None)
    if row is None:
        return "Not recorded"
    with helpers_for(request):
        amount = money(None, row["max_exposure"])
    role = _role_labels(request).get(row["role"], words(row["role"]))
    ratings = dict(_codes(request, "credit_decision.risk_rating"))
    weakest = str(row["weakest_risk_rating"])
    text = (
        f"Delegated authority of the role {role}: exposure up to {amount}, "
        f"risk rating up to {ratings.get(weakest, 'Grade ' + weakest)}."
    )
    with helpers_for(request):
        ceiling_class = nominal_from_recorded(row["weakest_risk_rating"])
    if ceiling_class:
        text += f" Current demo nominal class at this authority ceiling: {ceiling_class}."
    if row["user_id"]:
        user = operate(request, "users.get", path={"user_id": row["user_id"]})
        if user.ok:
            text += f" This authority is for {user.data['display_name']} only."
    return text


def _clean_error(request: Request, error: dict | None, known: dict[str, str]) -> dict | None:
    """The refusal of an operation in the words of the screen. `render` words a refusal by role."""
    if not error or error.get("code") == "role":
        return error
    return {
        **error,
        "message": _sentence(request, error["message"], known),
        "fields": {key: _sentence(request, text, known) for key, text in (error.get("fields") or {}).items()},
        "blockers": [{**b, "text": _sentence(request, b["text"], known)} for b in error.get("blockers") or []],
    }


def _lowest_score(request: Request, scores: list[dict]) -> dict | None:
    """The lowest score of the borrowers with its range, or `None` when a borrower has no score."""
    if not scores or any(item["score"] is None for item in scores):
        return None
    lowest = min(scores, key=lambda item: item["score"])
    reports = _items(operate(request, "credit_reports.list", path={"party_id": lowest["party_id"]}))
    found = next(
        (
            score
            for report in reports
            if report["credit_report_id"] == lowest["credit_report_id"]
            for score in report["scores"]
            if score["score"] == lowest["score"]
        ),
        {},
    )
    return {**lowest, "range_low": found.get("range_low"), "range_high": found.get("range_high")}


def _scorecards(request: Request, overview: dict, known: dict[str, str]) -> list[dict]:
    """The scorecard of each credit request. A role that cannot read it gets an empty list."""
    cards = []
    for credit_request in overview["credit_requests"]:
        path = {"credit_request_id": credit_request["credit_request_id"]}
        outcome = operate(request, "underwriting.scorecard", path=path)
        if not outcome.ok:
            continue
        card = outcome.data
        cards.append(
            {
                **card,
                "words": RECOMMENDATIONS.get(card["recommendation"]) or words(card["recommendation"]),
                "reason": _sentence(request, card["reason"], known),
                "lowest": _lowest_score(request, card["scores"]),
            }
        )
    return cards


def _decision_page(
    request: Request,
    application_id: str,
    *,
    error: dict | None = None,
    status_code: int = 200,
    posted: dict[str, str] | None = None,
    first_users: list[str] | None = None,
):
    overview = operate(request, "applications.get", path={"application_id": application_id})
    if not overview.ok:
        raise _fail(overview)
    status = overview.data["status"]
    known = _known_names(request, overview.data)
    underwriting = operate(request, "underwriting.get", path={"application_id": application_id})
    dti = []
    atr = []
    for credit_request in overview.data["credit_requests"]:
        request_id = credit_request["credit_request_id"]
        preview = operate(request, "underwriting.preview_dti", path={"credit_request_id": request_id})
        if preview.ok and (status == "underwriting" or preview.data["status"] != "missing"):
            dti.append({"request_id": request_id, **preview.data})
        assessment = operate(request, "underwriting.preview_atr", path={"credit_request_id": request_id})
        if assessment.ok and assessment.data["details"].get("scope") != "not_applicable":
            atr.append({"request_id": request_id, **assessment.data})
    decision_outcome = operate(request, "decisions.get", path={"application_id": application_id})
    decision = decision_outcome.data if decision_outcome.ok else None
    notice_blockers = []
    if decision:
        notice_blockers = _blockers(request, application_id, "G-04", known, decision_id=decision["decision_id"])
    before_decision = status in BEFORE_DECISION
    scorecards = _scorecards(request, overview.data, known)
    # The scorecard reads the total of the application. Thus each credit request has the same recommendation.
    recommendation = scorecards[0]["recommendation"] if scorecards else None
    # After the decision, the narrative is the copy that the decision keeps. All roles of the page can read it.
    narrative_source = underwriting.data if underwriting.ok else None
    if decision and not before_decision:
        narrative_source = decision
    reasons = [(code, _glossary(label)) for code, label in _codes(request, "DenialReason")]
    application = operate(request, "names.resolve", query={"refs": f"application:{application_id}"})
    completion = operate(request, "reviews.completion_options", path={"application_id": application_id})
    return render(
        request,
        "decision/show.html",
        status_code=status_code,
        error=_clean_error(request, error, known),
        application_id=application_id,
        application_name=application.data["items"][0]["text"],
        app=overview.data,
        status=status,
        before_decision=before_decision,
        gate_blockers=_blockers(request, application_id, "G-03", known) if before_decision else [],
        underwriting=underwriting.data if underwriting.ok else None,
        dti=dti,
        atr=atr,
        decision=decision,
        scorecards=scorecards,
        scored_decision=SCORED_DECISIONS.get(recommendation),
        narrative_readable=narrative_source is not None,
        narrative=(narrative_source or {}).get("credit_narrative"),
        authority=_authority(request, decision["authority_basis"]) if decision else "",
        reason_options=reasons,
        reason_labels=dict(reasons),
        decisions=DECISIONS,
        ranks=RANKS,
        methods=METHODS,
        term_fields=TERM_FIELDS,
        term_choices={
            "accrual_basis": _codes(request, "pricing_terms.accrual_basis"),
            "payment_frequency": _codes(request, "credit_request.payment_frequency"),
        },
        pairs=PAIRS,
        staff=_items(operate(request, "users.list")),
        first_users=first_users or [],
        allowed_roles=_who(request),
        notice_blockers=notice_blockers,
        posted=posted or {},
        completion=completion.data if completion.ok else {"notices": [], "lists": [], "deadlines": []},
        show_control=bool(error and error.get("code") == "control" and "IC-2" in error.get("spec_ids", [])),
        control_request=request.query_params.get("control_request", ""),
    )


def _done(request: Request, application_id: str, outcome, flash: str, posted: dict[str, str] | None = None):
    if outcome.ok:
        return redirect(f"/applications/{application_id}/decision", flash=flash)
    if outcome.status == 404:
        raise _fail(outcome)
    return _decision_page(
        request, application_id, error=stop_error_context(request, outcome), status_code=outcome.status, posted=posted
    )


# ------------------------------------------------------------------------------------------------ the overview panels


def _panel(states: tuple[str, ...]):
    def build(request: Request, application_id: str) -> dict:
        outcome = operate(request, "applications.get", path={"application_id": application_id})
        status = outcome.data["status"] if outcome.ok else ""
        return {"show": status in states, "status": status, "application_id": application_id}

    return build


decision_panel = _panel(DECISION_STATES)
PANELS = {"40_decision.html": decision_panel}


# ------------------------------------------------------------------------------------------------ the page


@router.get("/applications/{application_id}/decision")
async def decision_page(request: Request, application_id: str, _user: RoleDep):
    return _decision_page(request, application_id)


@router.post("/applications/{application_id}/decision/request-office")
async def request_office(request: Request, application_id: str, _user: RoleDep):
    outcome = operate(
        request,
        "tasks.request_role",
        path={"application_id": application_id},
        body={"gate_id": "G-03", "blocker_code": "G03_ORGANIZATION_MISSING"},
    )
    if outcome.ok:
        return redirect(
            f"/applications/{application_id}/decision", flash="The request was added to the Loan Officer work list."
        )
    return _decision_page(request, application_id, error=error_context(outcome), status_code=outcome.status)


@router.post("/applications/{application_id}/decision")
async def record_decision(request: Request, application_id: str, _user: RoleDep):
    form = await request.form()
    posted = _posted(form)
    body: dict[str, Any] = {"decision": posted.get("decision", ""), "risk_rating": _int(posted.get("risk_rating"))}
    reasons = [posted[f"reason_{rank}"] for rank in RANKS if posted.get(f"reason_{rank}")]
    if reasons:
        body["reasons"] = reasons
    terms = _terms_of(request, application_id, posted)
    if terms:
        body["counteroffer_terms" if posted.get("decision") == "counteroffer" else "approved_terms"] = terms
    if posted.get("counteroffer_expires_at"):
        body["counteroffer_expires_at"] = posted["counteroffer_expires_at"]
    if posted.get("decision") == "approve_reduced":
        body["applicant_requested_lower_amount"] = posted.get("applicant_requested_lower_amount") == "yes"
    if reliance := _dti_reliance(posted):
        body["dti_reliance"] = reliance
    outcome = operate(request, "decisions.record", path={"application_id": application_id}, body=body)
    return _done(request, application_id, outcome, "The decision was recorded.", posted)


def _int(text: str | None) -> Any:
    try:
        return int(text or "")
    except ValueError:
        return text or ""


def _dti_reliance(posted: dict[str, str]) -> dict[str, Any]:
    return {
        key.removeprefix("dti__"): None if value == "not_used" else _int(value)
        for key, value in posted.items()
        if key.startswith("dti__") and value
    }


def _terms_of(request: Request, application_id: str, posted: dict[str, str]) -> dict[str, dict[str, str]]:
    """The terms that the form gives, for each credit request: `{credit_request_id: {field: text}}`."""
    overview = operate(request, "applications.get", path={"application_id": application_id})
    result: dict[str, dict[str, str]] = {}
    if not overview.ok:
        return result
    for credit_request in overview.data["credit_requests"]:
        request_id = credit_request["credit_request_id"]
        given = {
            name: posted[f"{request_id}__{name}"] for name, _ in TERM_FIELDS if posted.get(f"{request_id}__{name}")
        }
        if given:
            result[request_id] = given
    return result


@router.post("/applications/{application_id}/decision/scored")
async def record_scored_decision(request: Request, application_id: str, _user: RoleDep):
    """Decide as the scorecard recommends. The operation refuses a decision that the scorecard does not support."""
    posted = _posted(await request.form())
    body: dict[str, Any] = {
        "decision": posted.get("decision", ""),
        "risk_rating": _int(posted.get("risk_rating")),
        "decision_basis": "scored",
    }
    terms = _terms_of(request, application_id, posted)
    if terms:
        body["approved_terms"] = terms
    if reliance := _dti_reliance(posted):
        body["dti_reliance"] = reliance
    outcome = operate(request, "decisions.record", path={"application_id": application_id}, body=body)
    return _done(request, application_id, outcome, "The scored decision was recorded.", posted)


@router.post("/applications/{application_id}/underwriting/narrative")
async def record_narrative(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    body = {"credit_narrative": posted.get("credit_narrative", "")}
    outcome = operate(request, "underwriting.record_narrative", path={"application_id": application_id}, body=body)
    return _done(request, application_id, outcome, "The credit narrative was saved.", posted)


@router.post("/applications/{application_id}/underwriting/standards")
async def record_standard(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    item = {name: posted.get(name, "") for name in ("standard", "measured", "threshold")}
    item["met"] = {"yes": True, "no": False}.get(posted.get("met", ""))
    body = {"standards": [item]}
    outcome = operate(request, "underwriting.record_standards", path={"application_id": application_id}, body=body)
    return _done(request, application_id, outcome, "The standard was recorded.", posted)


@router.post("/applications/{application_id}/underwriting/exceptions")
async def add_exception(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    body = {"standard": posted.get("standard", ""), "compensating_factors": posted.get("compensating_factors", "")}
    outcome = operate(request, "underwriting.add_exception", path={"application_id": application_id}, body=body)
    return _done(request, application_id, outcome, "The exception was recorded.", posted)


@router.post("/applications/{application_id}/decision/compensating-control")
async def ask_control(request: Request, application_id: str, _user: RoleDep):
    form = await request.form()
    posted = _posted(form)
    first_users = [str(item) for item in form.getlist("first_users") if str(item).strip()]
    body = {
        "pair": posted.get("pair", ""),
        "reason": posted.get("reason", ""),
        "first_users": first_users,
        "second_user": posted.get("second_user", ""),
    }
    outcome = operate(
        request, "decisions.record_compensating_control", path={"application_id": application_id}, body=body
    )
    if outcome.ok:
        # No operation lists the requests. The address carries the request to the user who approves it.
        address = f"/applications/{application_id}/decision?control_request={quote(outcome.data['request_id'])}"
        return redirect(address, flash="The compensating control waits for the approval of another user.")
    if outcome.status == 404:
        raise _fail(outcome)
    return _decision_page(
        request,
        application_id,
        error={**error_context(outcome), "code": "control"},
        status_code=outcome.status,
        posted=posted,
        first_users=first_users,
    )


@router.post("/applications/{application_id}/decision/compensating-control/approve")
async def approve_control(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    outcome = operate(
        request, "decisions.approve_compensating_control", path={"control_id": posted.get("request_id", "")}
    )
    return _done(request, application_id, outcome, "The compensating control was approved.", posted)


# ------------------------------------------------------------------------------------------------ the notice of action


@router.post("/applications/{application_id}/decision/confirm-reasons")
async def confirm_reasons(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    outcome = operate(
        request, "decisions.confirm_reasons", path={"decision_id": posted.get("decision_id", "")}, body={}
    )
    return _done(request, application_id, outcome, "The reasons were confirmed against the application.", posted)


@router.post("/applications/{application_id}/decision/send-notice")
async def send_notice(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    outcome = operate(
        request,
        "decisions.send_notice",
        path={"decision_id": posted.get("decision_id", "")},
        body={"method": posted.get("method", "")},
    )
    return _done(request, application_id, outcome, "The notice of action was sent.", posted)


@router.post("/applications/{application_id}/decision/notice-receipt")
async def notice_receipt(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    outcome = operate(
        request,
        "decisions.record_notice_receipt",
        path={"application_id": application_id},
        body={"received_on": posted.get("received_on", "")},
    )
    return _done(request, application_id, outcome, "The receipt was recorded.", posted)


@router.post("/applications/{application_id}/decision/counteroffer/accept")
async def accept_counteroffer(request: Request, application_id: str, _user: RoleDep):
    outcome = operate(request, "decisions.accept_counteroffer", path={"application_id": application_id}, body={})
    return _done(request, application_id, outcome, "The applicant accepted the counteroffer.")


@router.post("/applications/{application_id}/decision/counteroffer/reject")
async def reject_counteroffer(request: Request, application_id: str, _user: RoleDep):
    outcome = operate(request, "decisions.reject_counteroffer", path={"application_id": application_id}, body={})
    return _done(request, application_id, outcome, "The applicant refused the counteroffer.")


@router.post("/applications/{application_id}/decision/commitment/accept")
async def accept_commitment(request: Request, application_id: str, _user: RoleDep):
    outcome = operate(request, "decisions.accept_commitment", path={"application_id": application_id}, body={})
    return _done(request, application_id, outcome, "The applicant accepted the commitment.")


@router.post("/applications/{application_id}/decision/commitment/not-accepted")
async def commitment_not_accepted(request: Request, application_id: str, _user: RoleDep):
    outcome = operate(request, "decisions.commitment_not_accepted", path={"application_id": application_id}, body={})
    return _done(request, application_id, outcome, "The commitment was not accepted in time.")


# ------------------------------------------------------------------------------------------------ the credit review


@router.post("/applications/{application_id}/review/request")
async def review_request(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    outcome = operate(
        request,
        "reviews.request",
        path={"application_id": application_id},
        body={"received_on": posted.get("received_on", "")},
    )
    if outcome.ok:
        text = (
            "The request for review is timely."
            if outcome.data["timely"]
            else f"The request for review is out of time. {plain(outcome.data['reason'])}"
        )
        return redirect(f"/applications/{application_id}/decision", flash=text.strip())
    return _done(request, application_id, outcome, "", posted)


@router.post("/applications/{application_id}/review/committee")
async def review_committee(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    body = {
        "meeting_date": posted.get("meeting_date", ""),
        "applicant_waived_notice": posted.get("applicant_waived_notice") == "yes",
    }
    outcome = operate(request, "reviews.schedule_committee", path={"application_id": application_id}, body=body)
    return _done(request, application_id, outcome, "The committee date was set.", posted)


@router.post("/applications/{application_id}/review/evaluation")
async def review_evaluation(request: Request, application_id: str, _user: RoleDep):
    outcome = operate(request, "reviews.request_evaluation", path={"application_id": application_id}, body={})
    return _done(request, application_id, outcome, "The request for an independent evaluation was recorded.")


@router.post("/applications/{application_id}/review/evaluation/list-sent")
async def review_list_sent(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    names = [line.strip() for line in posted.get("evaluators", "").splitlines() if line.strip()]
    outcome = operate(
        request, "reviews.evaluator_list_sent", path={"application_id": application_id}, body={"evaluators": names}
    )
    return _done(request, application_id, outcome, "The list of evaluators was recorded.", posted)


@router.post("/applications/{application_id}/review/evaluation/engaged")
async def review_engaged(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    outcome = operate(
        request,
        "reviews.evaluator_engaged",
        path={"application_id": application_id},
        body={"evaluator": posted.get("evaluator", "")},
    )
    return _done(request, application_id, outcome, "The evaluator was recorded.", posted)


@router.post("/applications/{application_id}/review/decision")
async def review_decision(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    reasons = [posted[f"reason_{rank}"] for rank in RANKS if posted.get(f"reason_{rank}")]
    body = {"upheld": posted.get("upheld") == "yes", "reasons": reasons}
    outcome = operate(request, "reviews.committee_decision", path={"application_id": application_id}, body=body)
    return _done(request, application_id, outcome, "The committee decision was recorded.", posted)


@router.post("/applications/{application_id}/review/{completion_act}")
async def review_completion(request: Request, application_id: str, completion_act: str, _user: RoleDep):
    posted = _posted(await request.form())
    acts = {
        "reasons-requested": (
            "reviews.reasons_requested",
            ("notice_event_id",),
            ("party_id", "requested_on", "evidence_reference"),
        ),
        "reasons-delivered": ("reviews.reasons_delivered", ("deadline_id",), ("delivered_on", "evidence_reference")),
        "list-received": (
            "reviews.evaluator_list_received",
            ("list_event_id",),
            ("party_id", "received_on", "evidence_reference"),
        ),
        "contract-entered": (
            "reviews.evaluation_contract_entered",
            ("deadline_id",),
            ("evaluator", "entered_on", "contract_reference"),
        ),
    }
    if completion_act not in acts:
        raise HTTPException(status_code=404)
    _, numbers, fields = acts[completion_act]
    body = {field: posted.get(field, "") for field in fields}
    for field in numbers:
        value = posted.get(field, "")
        body[field] = int(value) if value.isascii() and value.isdigit() and len(value) < 19 else value
    if completion_act == "contract-entered":
        body["lender_standards_attested"] = posted.get("lender_standards_attested") == "yes"
    if completion_act == "reasons-requested":
        outcome = operate(request, "reviews.reasons_requested", path={"application_id": application_id}, body=body)
    elif completion_act == "reasons-delivered":
        outcome = operate(request, "reviews.reasons_delivered", path={"application_id": application_id}, body=body)
    elif completion_act == "list-received":
        outcome = operate(
            request, "reviews.evaluator_list_received", path={"application_id": application_id}, body=body
        )
    else:
        outcome = operate(
            request, "reviews.evaluation_contract_entered", path={"application_id": application_id}, body=body
        )
    return _done(request, application_id, outcome, "The review evidence was recorded.", posted)
