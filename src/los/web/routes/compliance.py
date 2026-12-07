"""Compliance screens: determinations, deadlines, events, tasks and fees.

Every act is one operation. The two panels of the application overview get their data from `PANELS`.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from los.web.deps import UserDep, error_context, operate, redirect, render

router = APIRouter()

FEE_TYPES = [
    ("origination", "Origination fee"),
    ("application", "Application fee"),
    ("appraisal", "Appraisal fee"),
    ("credit_report", "Credit report fee"),
    ("flood_determination", "Flood determination fee"),
    ("title_insurance", "Title insurance"),
    ("recording", "Recording fee"),
]


# ------------------------------------------------------------------------------------------------ helpers


def _fail(outcome) -> HTTPException:
    """A page error for an outcome that has no page. Never a trace."""
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _data(outcome) -> dict:
    if not outcome.ok:
        raise _fail(outcome)
    return outcome.data


def _posted(form: Any) -> dict[str, str]:
    return {key: text.strip() for key, text in form.items() if isinstance(text, str)}


# ------------------------------------------------------------------------------------------------ panels


def determinations_panel(request: Request, application_id: str) -> dict:
    """The data of the panel `20_determinations.html`."""
    outcome = operate(request, "determinations.list", path={"application_id": application_id})
    if not outcome.ok:
        return {"application_id": application_id, "items": [], "error": error_context(outcome)["message"]}
    return {"application_id": application_id, "items": outcome.data["items"], "error": ""}


def deadlines_panel(request: Request, application_id: str) -> dict:
    """The data of the panel `30_deadlines.html`."""
    outcome = operate(request, "deadlines.list", path={"application_id": application_id})
    if not outcome.ok:
        return {
            "application_id": application_id,
            "legal": [],
            "internal_warnings": [],
            "earliest_consummation": {"date": None, "rows": []},
            "conditions": [],
            "error": error_context(outcome)["message"],
        }
    return {"application_id": application_id, "error": "", **outcome.data}


PANELS = {"20_determinations.html": determinations_panel, "30_deadlines.html": deadlines_panel}


# ------------------------------------------------------------------------------------------------ determinations


def _list_page(request: Request, application_id: str, *, error=None, status_code: int = 200):
    data = _data(operate(request, "determinations.list", path={"application_id": application_id}))
    return render(
        request,
        "compliance/determinations.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        items=data["items"],
    )


@router.get("/applications/{application_id}/determinations")
async def determinations_page(request: Request, application_id: str, _user: UserDep):
    return _list_page(request, application_id)


@router.post("/applications/{application_id}/determinations/run")
async def determinations_run(request: Request, application_id: str, _user: UserDep):
    outcome = operate(request, "determinations.run", path={"application_id": application_id}, body={})
    if outcome.ok:
        count = len(outcome.data["changes"])
        return redirect(f"/applications/{application_id}", flash=f"The rules ran again. {count} result(s) changed.")
    return _list_page(request, application_id, error=error_context(outcome), status_code=outcome.status)


def _detail_page(request: Request, application_id: str, determination_id: str, *, error=None, status_code=200):
    item = _data(operate(request, "determinations.get", path={"determination_id": determination_id}))
    facts = []
    for key, value in item["facts_read"].items():
        entity, _, rest = key.partition(":")
        entity_id, _, attribute = rest.rpartition(":")
        facts.append({"key": key, "entity": entity, "entity_id": entity_id, "attribute": attribute, "value": value})
    return render(
        request,
        "compliance/determination.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        d=item,
        facts=facts,
    )


@router.get("/applications/{application_id}/determinations/{determination_id}")
async def determination_page(request: Request, application_id: str, determination_id: str, _user: UserDep):
    return _detail_page(request, application_id, determination_id)


@router.post("/applications/{application_id}/determinations/{determination_id}/override")
async def override_request(request: Request, application_id: str, determination_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {"outcome": posted.get("outcome", ""), "reason": posted.get("reason", "")}
    outcome = operate(
        request, "determinations.request_override", path={"determination_id": determination_id}, body=body
    )
    if outcome.ok:
        return redirect(
            f"/applications/{application_id}/determinations/{determination_id}",
            flash="The override was requested. Another user must approve it.",
        )
    return _detail_page(
        request, application_id, determination_id, error=error_context(outcome), status_code=outcome.status
    )


@router.post("/applications/{application_id}/determinations/{determination_id}/overrides/{override_id}/approve")
async def override_approve(
    request: Request, application_id: str, determination_id: str, override_id: str, _user: UserDep
):
    posted = _posted(await request.form())
    body = {"authority": posted["authority"]} if posted.get("authority") else {}
    outcome = operate(request, "determinations.approve_override", path={"override_id": override_id}, body=body)
    if outcome.ok:
        return redirect(
            f"/applications/{application_id}/determinations/{determination_id}", flash="The override was approved."
        )
    return _detail_page(
        request, application_id, determination_id, error=error_context(outcome), status_code=outcome.status
    )


# ------------------------------------------------------------------------------------------------ events and tasks


@router.get("/applications/{application_id}/events")
async def events_page(request: Request, application_id: str, _user: UserDep):
    data = _data(operate(request, "events.list", path={"application_id": application_id}))
    return render(request, "compliance/events.html", application_id=application_id, items=data["items"])


def _tasks_page(request: Request, application_id: str, status: str, *, error=None, status_code: int = 200):
    data = _data(operate(request, "tasks.list", path={"application_id": application_id}, query={"status": status}))
    return render(
        request,
        "compliance/tasks.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        items=data["items"],
        status=status,
    )


@router.get("/applications/{application_id}/tasks")
async def tasks_page(request: Request, application_id: str, _user: UserDep, status: str = "open"):
    return _tasks_page(request, application_id, status)


@router.post("/applications/{application_id}/tasks/{task_id}/close")
async def task_close(request: Request, application_id: str, task_id: str, _user: UserDep):
    outcome = operate(request, "tasks.close", path={"task_id": task_id}, body={})
    if outcome.ok:
        return redirect(f"/applications/{application_id}/tasks", flash="The task was closed.")
    return _tasks_page(request, application_id, "open", error=error_context(outcome), status_code=outcome.status)


# ------------------------------------------------------------------------------------------------ fees


def _fees_page(request: Request, application_id: str, *, posted=None, error=None, status_code: int = 200):
    overview = _data(operate(request, "applications.get", path={"application_id": application_id}))
    return render(
        request,
        "compliance/fees.html",
        status_code=status_code,
        error=error,
        application_id=application_id,
        requests=overview["credit_requests"],
        fee_types=FEE_TYPES,
        posted=posted or {},
    )


@router.get("/applications/{application_id}/fees")
async def fees_page(request: Request, application_id: str, _user: UserDep):
    return _fees_page(request, application_id)


@router.post("/applications/{application_id}/fees")
async def fee_charge(request: Request, application_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {key: posted.get(key, "") for key in ("credit_request_id", "fee_type", "amount")}
    outcome = operate(request, "fees.charge", path={"application_id": application_id}, body=body)
    if outcome.ok:
        return redirect(f"/applications/{application_id}/fees", flash="The fee was charged.")
    return _fees_page(request, application_id, posted=posted, error=error_context(outcome), status_code=outcome.status)
