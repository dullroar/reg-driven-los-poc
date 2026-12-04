"""Closing screens: gate G-05, the executed terms, consummation, disbursement (G-06) and booking (G-07).

Specification Part II sections 3.11, 7.3 and 10 (201, 202, 203). Every act is one operation. A screen shows the
blockers of a gate, each with its specification ID, before the user tries the act.
"""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request

from los.web.deps import UserDep, error_context, operate, redirect, render, require_role

router = APIRouter()

CloserDep = Annotated[dict, Depends(require_role("closer"))]
FundingDep = Annotated[dict, Depends(require_role("funding_authorizer", "funding_releaser"))]
GROUP_LABELS = [
    ("determinations", "Determinations"),
    ("waiting_periods", "Waiting periods"),
    ("disclosures", "Disclosures"),
    ("flood", "Flood"),
    ("stock", "Stock"),
    ("evidence", "Evidence"),
    ("terms", "Terms"),
    ("other", "Other"),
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
CLASS_FIELDS = [
    ("call_report_category", "Call report category"),
    ("cecl_segment", "CECL segment"),
    ("risk_weight", "Risk weight"),
]
CLOSING_STATES = ("approved", "closing_prep", "consummated", "funded", "booked")


def _fail(outcome) -> HTTPException:
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _posted(form: Any) -> dict[str, str]:
    return {key: text.strip() for key, text in form.items() if isinstance(text, str)}


def _closing_data(request: Request, application_id: str, day: str = "") -> dict:
    outcome = operate(
        request,
        "closing.get",
        path={"application_id": application_id},
        query={"consummation_date": day} if day else None,
    )
    if not outcome.ok:
        raise _fail(outcome)
    return outcome.data


# ------------------------------------------------------------------------------------------------ the overview panel


def closing_panel(request: Request, application_id: str) -> dict:
    outcome = operate(request, "applications.get", path={"application_id": application_id})
    status = outcome.data["status"] if outcome.ok else ""
    return {"show": status in CLOSING_STATES, "status": status, "application_id": application_id}


PANELS = {"50_closing.html": closing_panel}


# ------------------------------------------------------------------------------------------------ closing


def _closing_page(
    request: Request,
    application_id: str,
    *,
    error: dict | None = None,
    status_code: int = 200,
    posted: dict[str, str] | None = None,
):
    data = _closing_data(request, application_id, (posted or {}).get("consummation_date", "") if error is None else "")
    return render(
        request,
        "closing/show.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        data=data,
        group_labels=GROUP_LABELS,
        term_fields=TERM_FIELDS,
        posted=posted or {},
    )


def _closing_done(request: Request, application_id: str, outcome, flash: str, posted: dict[str, str] | None = None):
    if outcome.ok:
        return redirect(f"/applications/{application_id}/closing", flash=flash)
    if outcome.status == 404:
        raise _fail(outcome)
    return _closing_page(
        request, application_id, error=error_context(outcome), status_code=outcome.status, posted=posted
    )


@router.get("/applications/{application_id}/closing")
async def closing_page(request: Request, application_id: str, _user: CloserDep):
    return _closing_page(request, application_id)


@router.post("/applications/{application_id}/closing/executed-terms/{credit_request_id}")
async def executed_terms(request: Request, application_id: str, credit_request_id: str, _user: CloserDep):
    posted = _posted(await request.form())
    terms = {name: posted.get(name, "") for name, _ in TERM_FIELDS}
    outcome = operate(
        request, "closing.record_executed_terms", path={"credit_request_id": credit_request_id}, body={"terms": terms}
    )
    return _closing_done(request, application_id, outcome, "The executed terms were recorded.", posted)


@router.post("/applications/{application_id}/closing/consummate")
async def consummate(request: Request, application_id: str, _user: CloserDep):
    posted = _posted(await request.form())
    outcome = operate(
        request,
        "closing.consummate",
        path={"application_id": application_id},
        body={"consummation_date": posted.get("consummation_date", "")},
    )
    return _closing_done(request, application_id, outcome, "The loans were consummated.", posted)


# ------------------------------------------------------------------------------------------------ disbursement


def _disbursement_page(
    request: Request,
    application_id: str,
    *,
    error: dict | None = None,
    status_code: int = 200,
    posted: dict[str, str] | None = None,
):
    listing = operate(request, "disbursements.list", path={"application_id": application_id})
    if not listing.ok:
        raise _fail(listing)
    closing = _closing_data(request, application_id)
    return render(
        request,
        "closing/disbursements.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        items=listing.data["items"],
        loans=[row for row in closing["loans"] if row["loan_id"]],
        status=closing["status"],
        posted=posted or {},
    )


def _disbursement_done(
    request: Request, application_id: str, outcome, flash: str, posted: dict[str, str] | None = None
):
    if outcome.ok:
        return redirect(f"/applications/{application_id}/disbursements", flash=flash)
    if outcome.status == 404:
        raise _fail(outcome)
    return _disbursement_page(
        request, application_id, error=error_context(outcome), status_code=outcome.status, posted=posted
    )


@router.get("/applications/{application_id}/disbursements")
async def disbursements_page(request: Request, application_id: str, _user: FundingDep):
    return _disbursement_page(request, application_id)


@router.post("/applications/{application_id}/disbursements")
async def authorize(request: Request, application_id: str, _user: FundingDep):
    posted = _posted(await request.form())
    body = {"loan_id": posted.get("loan_id", ""), "amount": posted.get("amount", ""), "payee": posted.get("payee", "")}
    if posted.get("payee_verification"):
        body["payee_verification"] = posted["payee_verification"]
    outcome = operate(request, "disbursements.authorize", path={"application_id": application_id}, body=body)
    return _disbursement_done(request, application_id, outcome, "The disbursement was authorized.", posted)


@router.post("/applications/{application_id}/disbursements/{disbursement_id}/payee")
async def change_payee(request: Request, application_id: str, disbursement_id: str, _user: FundingDep):
    posted = _posted(await request.form())
    body = {key: posted.get(key, "") for key in ("payee", "payee_verification", "reason")}
    outcome = operate(request, "disbursements.change_payee", path={"disbursement_id": disbursement_id}, body=body)
    return _disbursement_done(request, application_id, outcome, "The payee was changed.", posted)


@router.post("/applications/{application_id}/disbursements/{disbursement_id}/release")
async def release(request: Request, application_id: str, disbursement_id: str, _user: FundingDep):
    outcome = operate(request, "disbursements.release", path={"disbursement_id": disbursement_id}, body={})
    return _disbursement_done(request, application_id, outcome, "The disbursement was released.")


# ------------------------------------------------------------------------------------------------ booking


def _booking_page(
    request: Request,
    application_id: str,
    *,
    error: dict | None = None,
    status_code: int = 200,
    posted: dict[str, dict[str, str]] | None = None,
):
    closing = _closing_data(request, application_id)
    loans = []
    for term in closing["terms"]:
        loan = next((row for row in closing["loans"] if row["credit_request_id"] == term["credit_request_id"]), None)
        loan_id = loan["loan_id"] if loan else None
        blockers: list[dict] = []
        if loan_id:
            gate = operate(
                request,
                "gates.check",
                path={"application_id": application_id, "gate_id": "G-07"},
                query={"loan_id": loan_id},
            )
            blockers = gate.data["blockers"] if gate.ok else []
        entered = (posted or {}).get(loan_id or "", {})
        shown = entered or term["booked"] or term["executed"] or {}
        executed = term["executed"] or {}
        loans.append(
            {
                "loan_id": loan_id,
                "credit_request_id": term["credit_request_id"],
                "approved": term["approved"],
                "executed": term["executed"],
                "booked": term["booked"],
                "blockers": blockers,
                "shown": shown,
                "entered": entered,
                "differs": [
                    name
                    for name, _ in TERM_FIELDS
                    if entered and str(entered.get(name, "")) != str(executed.get(name, ""))
                ],
            }
        )
    return render(
        request,
        "closing/booking.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        status=closing["status"],
        loans=loans,
        term_fields=TERM_FIELDS,
        class_fields=CLASS_FIELDS,
    )


@router.get("/applications/{application_id}/booking")
async def booking_page(request: Request, application_id: str, _user: UserDep):
    return _booking_page(request, application_id)


@router.post("/applications/{application_id}/booking/{loan_id}")
async def book(request: Request, application_id: str, loan_id: str, _user: UserDep):
    posted = _posted(await request.form())
    terms = {name: posted.get(f"term_{name}", "") for name, _ in TERM_FIELDS}
    classification: dict[str, Any] = {name: posted.get(name, "") for name, _ in CLASS_FIELDS}
    classification["gl_account_map"] = {"loan": posted.get("gl_loan", "")}
    outcome = operate(
        request, "loans.book", path={"loan_id": loan_id}, body={"booked_terms": terms, "classification": classification}
    )
    if outcome.ok:
        return redirect(f"/applications/{application_id}/booking", flash="The loan was booked.")
    if outcome.status == 404:
        raise _fail(outcome)
    return _booking_page(
        request, application_id, error=error_context(outcome), status_code=outcome.status, posted={loan_id: terms}
    )


@router.get("/applications/{application_id}/loans/{loan_id}/snapshot")
async def snapshot_page(request: Request, application_id: str, loan_id: str, _user: UserDep):
    outcome = operate(request, "loans.snapshot", path={"loan_id": loan_id})
    if not outcome.ok:
        raise _fail(outcome)
    return render(
        request,
        "closing/snapshot.html",
        application_id=application_id,
        loan_id=loan_id,
        snapshot=outcome.data,
        text=json.dumps(outcome.data["content"], indent=2, sort_keys=True, default=str),
    )
