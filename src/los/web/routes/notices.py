"""Notice screens: the notices that apply, the preview, the send form, the stored text and the receipt."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from los.web.deps import UserDep, error_context, operate, redirect, render

router = APIRouter()

METHODS = [
    ("in_person", "In person"),
    ("us_mail", "US mail"),
    ("courier", "Courier"),
    ("electronic", "Electronic"),
    ("oral", "Oral"),
]


def _fail(outcome) -> HTTPException:
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _data(outcome) -> dict:
    if not outcome.ok:
        raise _fail(outcome)
    return outcome.data


def _posted(form: Any) -> dict[str, str]:
    return {key: text.strip() for key, text in form.items() if isinstance(text, str)}


def _list_page(request: Request, application_id: str, *, error=None, status_code: int = 200):
    data = _data(operate(request, "notices.applicable", path={"application_id": application_id}))
    overview = _data(operate(request, "applications.get", path={"application_id": application_id}))
    return render(
        request,
        "notices/list.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        items=data["items"],
        parties=overview["parties"],
        methods=METHODS,
    )


@router.get("/applications/{application_id}/notices")
async def notices_page(request: Request, application_id: str, _user: UserDep):
    return _list_page(request, application_id)


@router.get("/applications/{application_id}/notices/{notice_id}/preview")
async def preview_page(request: Request, application_id: str, notice_id: str, _user: UserDep):
    outcome = operate(request, "notices.preview", path={"application_id": application_id, "notice_id": notice_id})
    if outcome.status == 404:
        raise _fail(outcome)
    error = None if outcome.ok else error_context(outcome)
    return render(
        request,
        "notices/preview.html",
        status_code=outcome.status,
        error=error,
        application_id=application_id,
        notice_id=notice_id,
        preview=outcome.data if outcome.ok else None,
    )


@router.post("/applications/{application_id}/notices/{notice_id}/send")
async def send(request: Request, application_id: str, notice_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {"recipient_party_id": posted.get("recipient_party_id", ""), "method": posted.get("method", "")}
    if posted.get("valuation_id"):
        body["valuation_id"] = posted["valuation_id"]
    outcome = operate(
        request, "notices.send", path={"application_id": application_id, "notice_id": notice_id}, body=body
    )
    if outcome.ok:
        return redirect(f"/communications/{outcome.data['communication_ids'][0]}", flash=f"{notice_id} was sent.")
    if outcome.status == 404:
        raise _fail(outcome)
    return _list_page(request, application_id, error=error_context(outcome), status_code=outcome.status)


def _communication_page(request: Request, communication_id: str, *, error=None, status_code: int = 200):
    item = _data(operate(request, "notices.communication", path={"communication_id": communication_id}))
    return render(request, "notices/communication.html", status_code=status_code, error=error, c=item, methods=METHODS)


@router.get("/communications/{communication_id}")
async def communication_page(request: Request, communication_id: str, _user: UserDep):
    return _communication_page(request, communication_id)


@router.post("/communications/{communication_id}/receipt")
async def receipt(request: Request, communication_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {
        "received_on": posted.get("received_on", ""),
        "evidence": posted.get("evidence") or "actual",
        "receipt_note": posted.get("receipt_note", ""),
    }
    outcome = operate(request, "notices.record_receipt", path={"communication_id": communication_id}, body=body)
    if outcome.ok:
        return redirect(f"/communications/{communication_id}", flash="The receipt was recorded.")
    if outcome.status == 404:
        raise _fail(outcome)
    return _communication_page(request, communication_id, error=error_context(outcome), status_code=outcome.status)
