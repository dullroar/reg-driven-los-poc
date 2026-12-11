"""Administration screens: parameters with two-user changes, the demonstration clock, the daily job, delegations, users.

Every act is one operation. The operations check the role `administrator`; a page shows an act only to that role.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

from los.operations.local_time import wall_instant
from los.web.deps import UserDep, error_context, money, operate, rate, redirect, render, yes_no
from los.web.routes.applications import words
from los.web.routes.compliance import _data, _posted
from los.web.routes.facts import parameter_label, record_name, records, say

router = APIRouter()
NAV = [("Administration", "/admin", ["administrator"], "Parameters, the demonstration clock, jobs and users.")]

# The date of `demo_now` in the demonstration data (`data/seed/00-institution/settings.csv`). A test compares them.
DEMO_DATE = "2027-03-03"
MARK_WORDS = {"V": "Checked in the regulation", "P": "Choice of the project", "U": "Not settled"}


# ------------------------------------------------------------------------------------------------ home, clock, job


def _home(request: Request, *, summary=None, error=None, status_code: int = 200):
    if summary:
        summary = {
            **summary,
            **{
                key: [record_name(request, item, "application") for item in summary[key]]
                for key in ("closed_incomplete", "counteroffers_expired")
            },
            "escalations": len(summary["escalations"]),
            "missed_legal_applications": [
                {"id": item, "name": record_name(request, item, "application")}
                for item in summary["missed_legal_applications"]
            ],
        }
    return render(
        request, "admin/index.html", status_code=status_code, error=error, summary=summary, demo_date=DEMO_DATE
    )


@router.get("/admin")
async def admin_home(request: Request, _user: UserDep):
    return _home(request)


@router.post("/admin/clock")
async def clock_set(request: Request, _user: UserDep):
    posted = _posted(await request.form())
    action = posted.get("action", "")
    if action == "set":
        day = posted.get("date", "")
        try:
            moment = wall_instant(day, posted.get("time") or "09:00", posted.get("fold", ""))
        except ValueError as exc:
            return _home(request, error={"message": str(exc), "fields": {}}, status_code=400)
        body: dict = {"now": moment.isoformat()}
    elif action == "advance":
        days = posted.get("days", "")
        body = {"advance_days": int(days)} if days.lstrip("-").isdigit() else {}
    elif action == "clear":
        body = {"clear": True}
    else:
        body = {}
    outcome = operate(request, "clock.set", body=body)
    if outcome.ok:
        return redirect("/admin", flash="The clock changed.")
    error = error_context(outcome)
    if outcome.status == 400:
        error = {**error, "message": "Enter a date, or a number of days.", "fields": {}}
    return _home(request, error=error, status_code=outcome.status)


@router.post("/admin/jobs/daily")
async def run_daily(request: Request, _user: UserDep):
    outcome = operate(request, "jobs.run_daily", body={})
    if outcome.ok:
        return _home(request, summary=outcome.data)
    return _home(request, error=error_context(outcome), status_code=outcome.status)


# ------------------------------------------------------------------------------------------------ parameters


def _parameter_value(value: Any, kind: str) -> str:
    """The value of a parameter in the form of its type."""
    if value is None or value == "":
        return "Not recorded"
    if kind == "Money":
        return money(None, value)
    if kind == "Rate":
        return rate(None, value)
    if kind in ("Bool", "Tri"):
        return yes_no(None, value)
    text = str(value)
    if kind == "Code" and "_" in text:
        return say(words(text))
    return say(text)


def _person(request: Request, user_id: str | None) -> str:
    if not user_id:
        return "Not recorded"
    if user_id == "reference-load":  # the loader of the reference data is not a user
        return "Loaded from the reference data"
    return records(request)["names"].get(user_id) or say(words(user_id))


def _version(request: Request, row: dict) -> dict:
    return {
        **row,
        "shown": _parameter_value(row["value"], row["type"]),
        "unit_words": say(row.get("unit")) or "No unit",
        "mark_words": MARK_WORDS.get(row.get("mark"), "Not recorded"),
        "source_words": say(row.get("source")) or "Not recorded",
        "approver": _person(request, row.get("approved_by")),
    }


def _list_page(request: Request, *, error=None, status_code: int = 200):
    outcome = operate(request, "parameters.list")
    items = outcome.data["items"] if outcome.ok else []
    if not outcome.ok:
        error, status_code = error_context(outcome), outcome.status
    rows = [{**_version(request, item), "label": parameter_label(item["parameter"])} for item in items]
    return render(request, "admin/parameters.html", status_code=status_code, error=error, items=rows)


@router.get("/admin/parameters")
async def parameters_page(request: Request, _user: UserDep):
    return _list_page(request)


def _history_page(request: Request, name: str, *, error=None, status_code: int = 200, posted=None):
    data = _data(operate(request, "parameters.history", path={"name": name}))
    versions = [_version(request, row) for row in data["versions"]]
    kind = data["versions"][-1]["type"]
    changes = [
        {
            **row,
            "shown": _parameter_value(row["new_value"], kind),
            "proposer": _person(request, row["proposed_by"]),
            "approver": _person(request, row.get("approved_by")),
            "status_words": words(row["status"]),
        }
        for row in data["changes"]
    ]
    return render(
        request,
        "admin/parameter.html",
        status_code=status_code,
        error=error,
        name=name,
        label=parameter_label(name),
        versions=versions,
        changes=changes,
        posted=posted or {},
    )


@router.get("/admin/parameters/{name}")
async def parameter_page(request: Request, name: str, _user: UserDep):
    return _history_page(request, name)


@router.post("/admin/parameters/{name}/propose")
async def parameter_propose(request: Request, name: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {key: posted.get(key, "") for key in ("new_value", "effective_from", "source")}
    outcome = operate(request, "parameters.propose", path={"name": name}, body=body)
    if outcome.ok:
        return redirect(
            f"/admin/parameters/{name}", flash="The change was proposed. A second administrator must approve it."
        )
    error = error_context(outcome)
    if outcome.status == 422:
        message = "New value: enter a value of the same form as the current value."
        if not body["source"].strip():
            message = "Source: enter a citation or a decision of the institution."
        error = {**error, "message": message, "fields": {}}
    return _history_page(request, name, error=error, status_code=outcome.status, posted=posted)


@router.post("/admin/parameters/{name}/changes/{change_id}/approve")
async def parameter_approve(request: Request, name: str, change_id: str, _user: UserDep):
    outcome = operate(request, "parameters.approve", path={"change_id": change_id}, body={})
    if outcome.ok:
        return redirect(f"/admin/parameters/{name}", flash="The change was approved.")
    error = error_context(outcome)
    error["message"] = say(error["message"], records(request)["names"])
    return _history_page(request, name, error=error, status_code=outcome.status)


# ------------------------------------------------------------------------------------------------ delegations, users


@router.get("/admin/delegations")
async def delegations_page(request: Request, _user: UserDep):
    data = _data(operate(request, "parameters.delegations"))
    return render(request, "admin/delegations.html", items=data["items"])


@router.get("/admin/users")
async def users_page(request: Request, _user: UserDep):
    data = _data(operate(request, "users.list"))
    return render(request, "admin/users.html", items=data["items"])
