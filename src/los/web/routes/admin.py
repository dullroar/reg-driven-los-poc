"""Administration screens: parameters with two-user changes, the demonstration clock, the daily job, delegations, users.

Every act is one operation. The operations check the role `administrator`; a page shows their refusal.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from los.web.deps import UserDep, error_context, operate, redirect, render
from los.web.routes.compliance import _data, _posted

router = APIRouter()
NAV = [("Administration", "/admin", ["administrator"], "Parameters, the demonstration clock, jobs and users.")]


# ------------------------------------------------------------------------------------------------ home, clock, job


def _home(request: Request, *, summary=None, error=None, status_code: int = 200):
    return render(request, "admin/index.html", status_code=status_code, error=error, summary=summary)


@router.get("/admin")
async def admin_home(request: Request, _user: UserDep):
    return _home(request)


@router.post("/admin/clock")
async def clock_set(request: Request, _user: UserDep):
    posted = _posted(await request.form())
    action = posted.get("action", "")
    if action == "set":
        day = posted.get("date", "")
        # The operation needs a zone. Use the offset of the clock now (the institution zone).
        about = operate(request, "system.about")
        offset = about.data["now"][-6:] if about.ok and about.data["now"][-6:-5] in "+-" else "+00:00"
        body: dict = {"now": f"{day}T{posted.get('time') or '09:00'}:00{offset}"} if day else {}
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
    return _home(request, error=error_context(outcome), status_code=outcome.status)


@router.post("/admin/jobs/daily")
async def run_daily(request: Request, _user: UserDep):
    outcome = operate(request, "jobs.run_daily", body={})
    if outcome.ok:
        return _home(request, summary=outcome.data)
    return _home(request, error=error_context(outcome), status_code=outcome.status)


# ------------------------------------------------------------------------------------------------ parameters


def _list_page(request: Request, *, error=None, status_code: int = 200, posted=None):
    outcome = operate(request, "parameters.list")
    items = outcome.data["items"] if outcome.ok else []
    if not outcome.ok:
        error, status_code = error_context(outcome), outcome.status
    return render(
        request, "admin/parameters.html", status_code=status_code, error=error, items=items, posted=posted or {}
    )


@router.get("/admin/parameters")
async def parameters_page(request: Request, _user: UserDep):
    return _list_page(request)


def _history_page(request: Request, name: str, *, error=None, status_code: int = 200, posted=None):
    data = _data(operate(request, "parameters.history", path={"name": name}))
    return render(
        request,
        "admin/parameter.html",
        status_code=status_code,
        error=error,
        name=name,
        versions=data["versions"],
        changes=data["changes"],
        posted=posted or {},
    )


@router.get("/admin/parameters/{name}")
async def parameter_page(request: Request, name: str, _user: UserDep):
    return _history_page(request, name)


@router.post("/admin/parameters/{name}/propose")
async def parameter_propose(request: Request, name: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {"new_value": posted.get("new_value", ""), "effective_from": posted.get("effective_from", "")}
    outcome = operate(request, "parameters.propose", path={"name": name}, body=body)
    if outcome.ok:
        return redirect(
            f"/admin/parameters/{name}", flash="The change was proposed. A second administrator must approve it."
        )
    return _history_page(request, name, error=error_context(outcome), status_code=outcome.status, posted=posted)


@router.post("/admin/parameters/{name}/changes/{change_id}/approve")
async def parameter_approve(request: Request, name: str, change_id: str, _user: UserDep):
    outcome = operate(request, "parameters.approve", path={"change_id": change_id}, body={})
    if outcome.ok:
        return redirect(f"/admin/parameters/{name}", flash="The change was approved.")
    return _history_page(request, name, error=error_context(outcome), status_code=outcome.status)


# ------------------------------------------------------------------------------------------------ delegations, users


@router.get("/admin/delegations")
async def delegations_page(request: Request, _user: UserDep):
    data = _data(operate(request, "parameters.delegations"))
    return render(request, "admin/delegations.html", items=data["items"])


@router.get("/admin/users")
async def users_page(request: Request, _user: UserDep):
    data = _data(operate(request, "users.list"))
    return render(request, "admin/users.html", items=data["items"])
