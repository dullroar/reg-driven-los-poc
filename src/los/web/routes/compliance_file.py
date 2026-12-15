"""The compliance file of one application on one page that a person can print.

The page calls one operation, `compliance_file.get`. It changes nothing. The texts that the rules make can hold
codes and amounts with no format. `_plain` puts them in the words of the screen (screen standard, part 3).
"""

from __future__ import annotations

import re
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from los.operations.compliance_review import review_role
from los.web.deps import UserDep, can_open_independent_review, date_time, error_context, operate, render
from los.web.missing import facts_in_words
from los.web.reason_context import enrich_reasons
from los.web.routes.applications import words

router = APIRouter()

_ID = re.compile(r"\b[0-9a-f]{32}\b")
_CODE = re.compile(r"\b[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+\b")
_AMOUNT = re.compile(r"(?<![\d.,-])\d{4,}\.\d{2}(?![\d(])")
_TIME = re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?")
# A reason of a regime gives the outcome as the code with spaces.
_OUTCOME = re.compile(r"(The outcome of AR-\d+ is: )([a-z0-9]+(?: [a-z0-9]+)*)\.")
_VALUES = {"None": "Not recorded", "True": "Yes", "False": "No"}
# The screen standard keeps "request" for a credit request. These verbs say the same with other words.
_VERBS = (("right to request", "right to ask for"), ("Request the", "Ask for the"))


def _plain(text: Any, names: dict[str, str] | None = None) -> str:
    """A text of a rule, a deadline or a gate in the words of the screen: no ID, code or unformatted value.

    `names` gives the name of each party ID that a text can hold.
    """
    text = str(text or "")
    for party_id, name in (names or {}).items():
        text = text.replace(f" {party_id}", f" {name}")
    text = facts_in_words(text)
    text = _OUTCOME.sub(lambda found: f"{found[1]}{words(found[2].replace(' ', '_'))}.", text)
    text = re.sub(rf" \({_ID.pattern}\)", "", text)
    text = _ID.sub("a record", text)
    for old, new in _VERBS:
        text = text.replace(old, new)
    text = _TIME.sub(lambda found: date_time(None, found.group(0)), text)
    text = _CODE.sub(lambda found: found.group(0).replace("_", " "), text)
    text = _AMOUNT.sub(lambda found: f"{int(found.group(0)[:-3]):,}{found.group(0)[-3:]}", text)
    return re.sub(r"\b(?:None|True|False)\b", lambda found: _VALUES[found.group(0)], text)


def _readable(data: dict) -> dict:
    """Put each free text of the file in the words of the screen."""
    names = {party["party_id"]: party["name"] for party in data["head"]["parties"] if party["name"]}
    for part in data["regimes"]:
        for reason in part["reasons"]:
            reason["text"] = _plain(reason["text"], names)
        for item in part["determinations"]:
            item["rationale"] = _plain(item["rationale"], names)
        for item in part["deadlines"]:
            item["title"] = _plain(item["title"])
            if item["met_by"]:
                item["met_by"]["label"] = _plain(item["met_by"]["label"])
    for event in data["head"]["main_events"]:
        event["label"] = _plain(event["label"])
    return data


@router.get("/applications/{application_id}/compliance-file")
async def compliance_file_page(request: Request, application_id: str, _user: UserDep):
    outcome = operate(request, "compliance_file.get", path={"application_id": application_id})
    if not outcome.ok:
        raise HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])
    found = _readable(outcome.data)
    enrich_reasons(request, application_id, found["regimes"])
    return render(
        request,
        "compliance_file/show.html",
        application_id=application_id,
        found=found,
        can_open_review=can_open_independent_review(request, application_id),
    )


@router.get("/applications/{application_id}/credit-requests/{credit_request_id}/compliance-review")
async def independent_review_page(request: Request, application_id: str, credit_request_id: str, user: UserDep):
    """Show the authorized view for exactly one credit request."""
    outcome = operate(
        request,
        "compliance_review.get",
        path={"application_id": application_id, "credit_request_id": credit_request_id},
    )
    if not outcome.ok:
        raise HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])
    data = outcome.data
    role = review_role(user)
    response = data.get("review") if data.get("availability") == "available" else None
    if response is not None and (
        not isinstance(response, dict)
        or response.get("role") != role
        or not isinstance(response.get("view"), dict)
        or response["view"].get("kind") != role
    ):
        data = {"availability": "unavailable"}
        response = None
    directory = None
    if response is not None:
        native = operate(request, "regimes.status", path={"application_id": application_id})
        if native.ok:
            directory = native.data.get("suite_directory")
    page = render(
        request,
        "compliance_file/independent_review.html",
        application_id=application_id,
        credit_request_id=credit_request_id,
        availability=data.get("availability", "unavailable"),
        policy_alignment=data.get("policy_alignment", "not_verified"),
        response=response,
        review_role=role,
        synthetic_march=data.get("scenario") == "march-2027-synthetic",
        directory=directory,
    )
    page.headers["Cache-Control"] = "no-store"
    return page
