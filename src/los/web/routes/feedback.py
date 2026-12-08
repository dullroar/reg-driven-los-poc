"""Feedback from a tester: the form behind the footer link, the list and the CSV download."""

from __future__ import annotations

import csv
import io
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from los.web.deps import SessionDep, error_context, operate, redirect, render, require_role
from los.web.routes.help import signed_in_user

READERS = ("administrator", "compliance")
router = APIRouter()
NAV = [("Feedback", "/feedback/list", list(READERS), "What the testers wrote about the pages.", 850)]
THANKS = "Thank you. Your feedback is recorded."
KINDS = {"problem": "Problem", "not clear": "Not clear", "idea": "Idea"}
TEXTS = {
    "did": "What did you do?",
    "expected": "What did you expect?",
    "happened": "What did the product do?",
}
# The header line of the CSV download, and the field of each column.
COLUMNS = (
    ("Number", "feedback_id"),
    ("Time of the computer", "recorded_at"),
    ("Demonstration time", "demo_at"),
    ("User", "user_name"),
    ("Roles", "role_labels"),
    ("Page", "page"),
    ("Application", "application_number"),
    ("Kind", "kind"),
    ("What the person did", "did"),
    ("What the person expected", "expected"),
    ("What the product did", "happened"),
)
# A spreadsheet reads a cell that starts with one of these characters as a formula.
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")

ReaderDep = Annotated[dict, Depends(require_role(*READERS))]


def local_address(address: str) -> str:
    """The path and the query of an address, so that a redirect never leaves the product. `/` when not usable."""
    try:
        parts = urlsplit(address)
    except ValueError:
        return "/"
    path = parts.path
    if parts.scheme not in ("", "http", "https") or not path.startswith("/") or path.startswith("//") or "\\" in path:
        return "/"
    return f"{path}?{parts.query}" if parts.query else path


def _form(request: Request, user: dict | None, values: dict, status_code: int = 200, **context):
    return render(
        request, "feedback/form.html", status_code, signed_in=user, values=values, kinds=KINDS, texts=TEXTS, **context
    )


@router.get("/feedback")
async def feedback_form(request: Request, _session: SessionDep):
    user = signed_in_user(request)
    return _form(request, user, {"page": local_address(request.query_params.get("from", ""))})


@router.post("/feedback")
async def feedback_save(request: Request, _session: SessionDep):
    user = signed_in_user(request)
    if user is None:
        return redirect("/start")
    form = await request.form()
    values = {name: str(form.get(name, "")) for name in ("kind", *TEXTS)}
    values["page"] = local_address(str(form.get("page", "")))
    body = {name: text for name, text in values.items() if text}
    outcome = operate(request, "feedback.record", body=body)
    if outcome.ok:
        return redirect(values["page"], flash=THANKS)
    error = error_context(outcome)
    # Say what to do in the words of the form.
    if "kind" not in body:
        error = {**error, "message": "Select a kind of feedback.", "fields": {}}
    elif error["fields"]:
        error = {**error, "message": " ".join(dict.fromkeys(error["fields"].values())), "fields": {}}
    return _form(request, user, values, 422, error=error)


def _items(request: Request) -> list[dict]:
    outcome = operate(request, "feedback.list")
    if not outcome.ok:
        raise HTTPException(status_code=403, detail=error_context(outcome)["message"])
    return outcome.data["items"]


@router.get("/feedback/list")
async def feedback_list(request: Request, _session: SessionDep, _user: ReaderDep):
    items = [{**item, "link": local_address(item["page"])} for item in _items(request)]
    return render(request, "feedback/list.html", items=items, kinds=KINDS, texts=TEXTS)


def _cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        value = ", ".join(value)
    text = str(value)
    return f"'{text}" if text.startswith(FORMULA_STARTS) else text


@router.get("/feedback/download")
async def feedback_download(request: Request, _session: SessionDep, _user: ReaderDep):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([title for title, _field in COLUMNS])
    for item in _items(request):
        item = {**item, "kind": KINDS.get(item["kind"], item["kind"])}
        writer.writerow([_cell(item[field]) for _title, field in COLUMNS])
    return Response(
        output.getvalue().encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="feedback.csv"'},
    )
