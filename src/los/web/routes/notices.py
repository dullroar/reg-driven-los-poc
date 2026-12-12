"""Notice screens: the notices that apply, the preview, the send form, the stored text and the receipt."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from los.web.deps import UserDep, date_time, error_context, operate, redirect, render, stop_error_context, yes_no
from los.web.routes.applications import _known_names, plain, words

router = APIRouter()

# No code set of the catalog holds the delivery methods. These are the only labels of this area.
METHODS = [
    ("in_person", "In person"),
    ("us_mail", "US mail"),
    ("courier", "Courier"),
    ("electronic", "Electronic"),
    ("oral", "Oral"),
]

# The two disclosures are parts of the requirement N-08. The specification gives them no ID of their own.
DISCLOSURES = {"N-08-LE": "Loan Estimate", "N-08-CD": "Closing Disclosure"}


def _fail(outcome) -> HTTPException:
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _data(outcome) -> dict:
    if not outcome.ok:
        raise _fail(outcome)
    return outcome.data


def _posted(form: Any) -> dict[str, str]:
    return {key: text.strip() for key, text in form.items() if isinstance(text, str)}


def _title(request: Request, notice_id: str) -> str:
    """The name of a notice."""
    if notice_id in DISCLOSURES:
        return DISCLOSURES[notice_id]
    outcome = operate(request, "names.resolve", query={"refs": f"spec:{notice_id}"})
    found = outcome.data["items"][0] if outcome.ok else {}
    return found["text"] if found.get("found") else "Notice"


def _known(request: Request, application_id: str) -> dict[str, str]:
    outcome = operate(request, "applications.get", path={"application_id": application_id})
    return _known_names(request, outcome.data) if outcome.ok else {}


def _worded(error: dict | None, known: dict[str, str]) -> dict | None:
    """An error of an operation in the words of the screen."""
    if not error:
        return error
    blockers = [{**item, "text": plain(item.get("text"), known)} for item in error.get("blockers") or []]
    return {**error, "message": plain(error["message"], known), "blockers": blockers}


def _snapshot(value: Any, known: dict[str, str], label: str = "") -> list[tuple[str, str]]:
    """The data of a sent notice as lines of a label and a text, with no code, ID or Python value."""
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            if (key == "code" and "label" in value) or key in {"closing_group_id", "eir_fingerprint"}:
                continue
            name = plain(words(key))
            lines += _snapshot(item, known, f"{label}: {name}" if label else name)
        return lines
    if isinstance(value, list) and value:
        many = len(value) > 1
        return [
            line
            for number, item in enumerate(value, 1)
            for line in _snapshot(item, known, f"{label} {number}" if many else label)
        ]
    if value is None or value == "" or value == []:
        return [(label, "Not recorded")]
    if isinstance(value, bool):
        return [(label, yes_no(None, value))]
    text = str(value)
    if len(text) > 18 and text[4:5] == "-" and text[10:11] == "T":
        return [(label, date_time(None, text))]
    return [(label, plain(text, known))]


def _list_page(request: Request, application_id: str, *, error=None, status_code: int = 200):
    data = _data(operate(request, "notices.applicable", path={"application_id": application_id}))
    overview = _data(operate(request, "applications.get", path={"application_id": application_id}))
    deadlines = _data(operate(request, "deadlines.list", path={"application_id": application_id}))
    return render(
        request,
        "notices/list.html",
        status_code=status_code,
        error=_worded(error, _known_names(request, overview)),
        application_id=application_id,
        items=data["items"],
        parties=overview["parties"],
        credit_requests=overview["credit_requests"],
        trid_closings=[row for row in deadlines["legal"] if row["deadline_rule_id"] == "DL-07a"],
        trid_info=[row for row in deadlines["legal"] if row["deadline_rule_id"] == "DL-07b"],
        methods=METHODS,
        method_names=dict(METHODS),
        sent=[{**item, "title": DISCLOSURES.get(item["notice_id"], item["title"])} for item in data["sent"]],
    )


@router.get("/applications/{application_id}/notices")
async def notices_page(request: Request, application_id: str, _user: UserDep):
    return _list_page(request, application_id)


@router.get("/applications/{application_id}/notices/{notice_id}/preview")
async def preview_page(request: Request, application_id: str, notice_id: str, _user: UserDep):
    query = {
        key: request.query_params[key]
        for key in ("credit_request_id", "recipient_party_id")
        if request.query_params.get(key)
    }
    outcome = operate(
        request, "notices.preview", path={"application_id": application_id, "notice_id": notice_id}, query=query
    )
    if outcome.status == 404:
        raise _fail(outcome)
    error = None if outcome.ok else _worded(error_context(outcome), _known(request, application_id))
    # A control can refuse a preview whose data is not on file. That is not a refusal of the role (403).
    refused_by_control = outcome.status == 403 and error["code"] != "role"
    return render(
        request,
        "notices/preview.html",
        status_code=409 if refused_by_control else outcome.status,
        error=error,
        application_id=application_id,
        notice_id=notice_id,
        title=_title(request, notice_id),
        preview=outcome.data if outcome.ok else None,
        credit_request_id=query.get("credit_request_id"),
        snapshot=_snapshot(outcome.data.get("data_snapshot", {}), _known(request, application_id))
        if outcome.ok and notice_id in DISCLOSURES
        else [],
    )


def _disclosure_page(request: Request, application_id: str, credit_request_id: str, *, error=None, status_code=200):
    path = {"application_id": application_id, "credit_request_id": credit_request_id}
    outcome = operate(request, "trid.tolerance_preview", path=path)
    if not outcome.ok:
        raise _fail(outcome)
    listing = operate(request, "notices.applicable", path={"application_id": application_id})
    sent = []
    if listing.ok:
        for item in listing.data["sent"]:
            if item["notice_id"] not in DISCLOSURES:
                continue
            copy = operate(request, "notices.communication", path={"communication_id": item["communication_id"]})
            if copy.ok and copy.data["data_snapshot"].get("credit_request_id") == credit_request_id:
                sent.append({**item, "title": DISCLOSURES[item["notice_id"]]})
    return render(
        request,
        "notices/disclosure.html",
        application_id=application_id,
        credit_request_id=credit_request_id,
        tolerance=outcome.data,
        sent_disclosures=sent,
        methods=METHODS,
        error=error,
        status_code=status_code,
    )


@router.get("/applications/{application_id}/disclosures/{credit_request_id}")
async def disclosure_page(request: Request, application_id: str, credit_request_id: str, _user: UserDep):
    return _disclosure_page(request, application_id, credit_request_id)


@router.post("/applications/{application_id}/disclosures/{credit_request_id}/send")
async def send_closing_disclosure(request: Request, application_id: str, credit_request_id: str, _user: UserDep):
    outcome = operate(
        request,
        "trid.send_closing_disclosure",
        path={"application_id": application_id, "credit_request_id": credit_request_id},
        body={"method": _posted(await request.form()).get("method", "")},
    )
    if outcome.ok:
        return redirect(
            f"/communications/{outcome.data['communication_ids'][0]}", flash="The Closing Disclosure was sent."
        )
    return _disclosure_page(
        request,
        application_id,
        credit_request_id,
        error=stop_error_context(request, outcome),
        status_code=outcome.status,
    )


@router.post("/applications/{application_id}/notices/{notice_id}/send")
async def send(request: Request, application_id: str, notice_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {"recipient_party_id": posted.get("recipient_party_id", ""), "method": posted.get("method", "")}
    if notice_id in {"N-04", "N-08-LE", "N-12", "N-13"} and posted.get("credit_request_id"):
        body["credit_request_id"] = posted["credit_request_id"]
    if notice_id == "N-08-LE" and posted.get("revision_reason"):
        body["revision_reason"] = posted["revision_reason"]
    if posted.get("valuation_id"):
        body["valuation_id"] = posted["valuation_id"]
    outcome = operate(
        request, "notices.send", path={"application_id": application_id, "notice_id": notice_id}, body=body
    )
    if outcome.ok:
        sent = f"The notice {_title(request, notice_id)} ({notice_id}) was sent."
        return redirect(f"/communications/{outcome.data['communication_ids'][0]}", flash=sent)
    if outcome.status == 404:
        raise _fail(outcome)
    return _list_page(request, application_id, error=stop_error_context(request, outcome), status_code=outcome.status)


def _communication_page(request: Request, communication_id: str, *, error=None, status_code: int = 200):
    item = _data(operate(request, "notices.communication", path={"communication_id": communication_id}))
    known = _known(request, item["application_id"])
    return render(
        request,
        "notices/communication.html",
        status_code=status_code,
        error=_worded(error, known),
        c=item,
        title=_title(request, item["notice_id"]),
        method=dict(METHODS).get(item["method"]) or words(item["method"]),
        snapshot=_snapshot(item["data_snapshot"], known),
    )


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


@router.post("/applications/{application_id}/trid-record/{action}")
async def record_trid_completion(request: Request, application_id: str, action: str, _user: UserDep):
    """Record evidence of an act that already happened."""
    body = _posted(await request.form())
    path = {"application_id": application_id}
    if action == "corrected-disclosure":
        if not body.get("information_event_id"):
            body.pop("information_event_id", None)
        outcome = operate(request, "trid.record_corrected_disclosure", path=path, body=body)
    elif action == "tolerance-cure":
        outcome = operate(request, "trid.tolerance_cure", path=path, body=body)
    elif action == "post-consummation-info":
        body["consumer_amount_changed"] = body.get("consumer_amount_changed") == "yes"
        body["per_diem_interest_only"] = body.pop("not_per_diem", "") != "yes"
        outcome = operate(request, "trid.post_consummation_info", path=path, body=body)
    elif action == "post-consummation-correction":
        outcome = operate(request, "trid.post_consummation_correction", path=path, body=body)
    else:
        raise HTTPException(status_code=404)
    if outcome.ok:
        return redirect(f"/applications/{application_id}/notices", flash="The evidence was recorded.")
    return _list_page(request, application_id, error=error_context(outcome), status_code=outcome.status)
