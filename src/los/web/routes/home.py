"""Sign-in, sign-out, the landing page and the health check."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import JSONResponse

from los.operations.spec import installation_problem
from los.web.deps import COOKIE, SessionDep, UserDep, error_context, operate, redirect, render, sign

router = APIRouter()
NAV = [("Home", "/", [], "Your work and the list of pages.")]
# The sentence of a section with no row, by the section ID of `worklists.mine`.
EMPTY = {
    "officer": "You have no open application.",
    "representative": "No application of yours waits for data or a notice.",
    "analyst": "No application waits for your analysis.",
    "approver": "No decision waits for an approver.",
    "appraiser": "You have no valuation to complete.",
    "closer": "No application waits for closing or booking.",
    "authorizer": "No disbursement waits for authorization.",
    "releaser": "No disbursement waits for release.",
    "compliance": "No application has one of these two marks.",
}
# The screen standard does not allow some words of a text of the operation. The screen says the same with other words.
DESCRIPTIONS = {
    "approver": "These applications in underwriting have a recorded standard or an exception.",
    "analyst": "These applications need credit analysis or review of a purpose analysis.",
}
TITLE_WORDS = (("right to request", "right to ask for"), ("on request", "when the applicant asks"))


def _title(item: dict) -> dict:
    text = item["title"]
    for old, new in TITLE_WORDS:
        text = text.replace(old, new)
    return {**item, "title": text}


def _screen_words(section: dict) -> dict:
    """One section of `worklists.mine` in the words of the screen."""
    rows = []
    for row in section["rows"]:
        if row.get("next_deadline"):
            row = {**row, "next_deadline": _title(row["next_deadline"])}
        if row.get("notices_due"):
            row = {**row, "notices_due": [_title(item) for item in row["notices_due"]]}
        rows.append(row)
    description = DESCRIPTIONS.get(section["section_id"], section["description"])
    return {**section, "description": description, "rows": rows}


@router.get("/sign-in")
async def sign_in_page(request: Request, _session: SessionDep):
    users = operate(request, "users.list")
    return render(request, "home/sign_in.html", users=users.data.get("items", []) if users.ok else [])


@router.post("/sign-in")
async def sign_in(request: Request, _session: SessionDep, user_id: Annotated[str, Form()] = ""):
    outcome = operate(request, "users.get", path={"user_id": user_id})
    if not outcome.ok:
        users = operate(request, "users.list")
        return render(
            request,
            "home/sign_in.html",
            status_code=outcome.status,
            error=error_context(outcome),
            users=users.data.get("items", []) if users.ok else [],
        )
    response = redirect("/")
    response.set_cookie(COOKIE, sign(outcome.data["user_id"]), httponly=True, samesite="lax")
    return response


@router.post("/sign-out")
@router.get("/sign-out")
async def sign_out():
    response = redirect("/start")
    response.delete_cookie(COOKIE)
    return response


@router.get("/")
async def landing(request: Request, _user: UserDep):
    """The work lists of the user, then the other pages."""
    outcome = operate(request, "worklists.mine")
    return render(
        request,
        "home/index.html",
        status_code=outcome.status,
        error=None if outcome.ok else error_context(outcome),
        sections=[_screen_words(item) for item in outcome.data["sections"]] if outcome.ok else [],
        empty=EMPTY,
    )


@router.get("/healthz")
async def healthz(request: Request, _session: SessionDep):
    """200 only when the database opens and the specification files load. A container with no files is not healthy."""
    problem = installation_problem()
    if problem:
        return JSONResponse({"status": "error", "message": problem}, status_code=503)
    outcome = operate(request, "system.health")
    return JSONResponse(outcome.data, status_code=outcome.status)
