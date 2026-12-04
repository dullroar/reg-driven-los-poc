"""Decision screens: gate G-03, the underwriting standards, the credit decision, the notice of action, the
applicant's answer and the credit review.

Specification Part II sections 3.11, 6.1, 7.3 (G-03, G-04) and 10 (CD-1, IC-1, IC-2). Every act is one operation.
This module never calls an operation of the area `monitoring`. The page shows one line about it.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request

from los.web.deps import error_context, operate, redirect, render, require_role

router = APIRouter()

ROLES = ("underwriter", "approver")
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
DECISION_STATES = ("underwriting", "counter_offered", "denied", "under_review", "approved")


def _fail(outcome) -> HTTPException:
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _posted(form: Any) -> dict[str, str]:
    return {key: text.strip() for key, text in form.items() if isinstance(text, str)}


def _blockers(request: Request, application_id: str) -> list[dict]:
    outcome = operate(request, "gates.check", path={"application_id": application_id, "gate_id": "G-03"})
    return outcome.data["blockers"] if outcome.ok else []


def _notice_gate(request: Request, application_id: str, decision_id: str) -> list[dict]:
    outcome = operate(
        request,
        "gates.check",
        path={"application_id": application_id, "gate_id": "G-04"},
        query={"decision_id": decision_id},
    )
    return outcome.data["blockers"] if outcome.ok else []


def _decision_page(
    request: Request,
    application_id: str,
    *,
    error: dict | None = None,
    status_code: int = 200,
    posted: dict[str, str] | None = None,
):
    overview = operate(request, "applications.get", path={"application_id": application_id})
    if not overview.ok:
        raise _fail(overview)
    underwriting = operate(request, "underwriting.get", path={"application_id": application_id})
    decision_outcome = operate(request, "decisions.get", path={"application_id": application_id})
    decision = decision_outcome.data if decision_outcome.ok else None
    reasons_set = operate(request, "catalog.code_set", path={"code_set": "DenialReason"})
    codes = reasons_set.data.get("items", []) if reasons_set.ok else []
    options = [(code["code"], code["label"]) for code in codes]
    notice_blockers = _notice_gate(request, application_id, decision["decision_id"]) if decision else []
    return render(
        request,
        "decision/show.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        app=overview.data,
        status=overview.data["status"],
        gate_blockers=_blockers(request, application_id),
        underwriting=underwriting.data if underwriting.ok else {"standards": [], "exceptions": []},
        decision=decision,
        reason_options=options,
        reason_labels=dict(options),
        decisions=DECISIONS,
        ranks=RANKS,
        methods=METHODS,
        term_fields=TERM_FIELDS,
        pairs=PAIRS,
        notice_blockers=notice_blockers,
        posted=posted or {},
        show_control=bool(error and error.get("code") == "control"),
    )


def _done(request: Request, application_id: str, outcome, flash: str, posted: dict[str, str] | None = None):
    if outcome.ok:
        return redirect(f"/applications/{application_id}/decision", flash=flash)
    if outcome.status == 404:
        raise _fail(outcome)
    return _decision_page(
        request, application_id, error=error_context(outcome), status_code=outcome.status, posted=posted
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
    outcome = operate(request, "decisions.record", path={"application_id": application_id}, body=body)
    return _done(request, application_id, outcome, "The decision was recorded.", posted)


def _int(text: str | None) -> Any:
    try:
        return int(text or "")
    except ValueError:
        return text or ""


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


@router.post("/applications/{application_id}/underwriting/exceptions")
async def add_exception(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    body = {"standard": posted.get("standard", ""), "compensating_factors": posted.get("compensating_factors", "")}
    outcome = operate(request, "underwriting.add_exception", path={"application_id": application_id}, body=body)
    return _done(request, application_id, outcome, "The exception was recorded.", posted)


@router.post("/applications/{application_id}/decision/compensating-control")
async def ask_control(request: Request, application_id: str, _user: RoleDep):
    posted = _posted(await request.form())
    body = {
        "pair": posted.get("pair", ""),
        "reason": posted.get("reason", ""),
        "first_users": [item.strip() for item in posted.get("first_users", "").split(",") if item.strip()],
        "second_user": posted.get("second_user", ""),
    }
    outcome = operate(
        request, "decisions.record_compensating_control", path={"application_id": application_id}, body=body
    )
    if outcome.ok:
        flash = f"The request {outcome.data['request_id']} waits for another user to approve it."
        return redirect(f"/applications/{application_id}/decision", flash=flash)
    if outcome.status == 404:
        raise _fail(outcome)
    return _decision_page(
        request, application_id, error=error_context(outcome), status_code=outcome.status, posted=posted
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
    return _done(request, application_id, outcome, "The reasons were confirmed against the file.", posted)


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
            "The request is timely."
            if outcome.data["timely"]
            else f"The request is out of time. {outcome.data['reason'] or ''}"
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
