"""The appraiser desk: the valuations that are ordered from the user, and the form of one result.

Every act is one operation. The desk reads `valuations.mine` and `valuations.desk_item` only, so it shows no fact of
the credit request.
"""

from __future__ import annotations

import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from los.web.deps import error_context, operate, redirect, render, require_role

router = APIRouter()
NAV = [("Appraiser desk", "/appraiser", ("appraiser",), "The valuations that are ordered from you.")]

Appraiser = Annotated[dict, Depends(require_role("appraiser"))]

# The kinds that are the work of an appraiser.
KINDS = ("appraisal", "valuation")
APPROACHES = (("income", "Income"), ("sales_comparison", "Sales comparison"), ("cost", "Cost"))
# The posted names that are the attribute names of `valuation` and go to the operation as text.
TEXT_FIELDS = (
    "valuation_kind",
    "value",
    "value_basis",
    "effective_date",
    "report_date",
    "approaches_excluded_reason",
    "credential",
    "credential_state",
    "credential_expiry",
    "interior_inspection",
    "independence_attestation",
    "no_target_value_certification",
)


def _fail(outcome) -> HTTPException:
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _codes(request: Request, code_set: str) -> list[tuple[str, str]]:
    outcome = operate(request, "catalog.code_set", path={"code_set": code_set})
    return [(item["code"], item["label"]) for item in outcome.data["items"]] if outcome.ok else []


def _item_page(request: Request, valuation_id: str, *, posted=None, approaches=(), outcome=None):
    found = operate(request, "valuations.desk_item", path={"valuation_id": valuation_id})
    if not found.ok:
        raise _fail(found)
    return render(
        request,
        "appraiser/item.html",
        status_code=200 if outcome is None else outcome.status,
        error=None if outcome is None else error_context(outcome),
        item=found.data,
        kinds=[pair for pair in _codes(request, "valuation.valuation_kind") if pair[0] in KINDS],
        bases=_codes(request, "valuation.value_basis"),
        credentials=[pair for pair in _codes(request, "valuation.credential") if pair[0] != "none"],
        approaches=APPROACHES,
        approach_labels=dict(APPROACHES),
        posted=posted or {},
        chosen=list(approaches),
    )


@router.get("/appraiser")
async def desk(request: Request, _user: Appraiser):
    outcome = operate(request, "valuations.mine")
    if not outcome.ok:
        raise _fail(outcome)
    items = outcome.data["items"]
    return render(
        request,
        "appraiser/desk.html",
        waiting=[item for item in items if not item["complete"]],
        done=[item for item in items if item["complete"]],
    )


@router.get("/appraiser/{valuation_id}")
async def item_page(request: Request, valuation_id: str, _user: Appraiser):
    return _item_page(request, valuation_id)


@router.post("/appraiser/{valuation_id}")
async def record_result(request: Request, valuation_id: str, _user: Appraiser):
    form = await request.form()
    posted = {name: str(form.get(name, "")).strip() for name in TEXT_FIELDS}
    approaches = [code for code in form.getlist("approaches") if isinstance(code, str)]
    facts = {name: text for name, text in posted.items() if text}
    if approaches:
        facts["approaches_used"] = json.dumps(approaches)
    # Only an order of the desk can be completed here.
    found = operate(request, "valuations.desk_item", path={"valuation_id": valuation_id})
    if not found.ok:
        raise _fail(found)
    outcome = operate(request, "valuations.complete", path={"valuation_id": valuation_id}, body={"facts": facts})
    if outcome.ok:
        return redirect(f"/appraiser/{valuation_id}", flash="The value was recorded.")
    return _item_page(request, valuation_id, posted=posted, approaches=approaches, outcome=outcome)


@router.post("/appraiser/{valuation_id}/revision")
async def revise_result(request: Request, valuation_id: str, _user: Appraiser):
    form = await request.form()
    posted = {name: str(form.get(name, "")).strip() for name in TEXT_FIELDS}
    approaches = [code for code in form.getlist("approaches") if isinstance(code, str)]
    facts = {name: text for name, text in posted.items() if text}
    if approaches:
        facts["approaches_used"] = json.dumps(approaches)
    found = operate(request, "valuations.desk_item", path={"valuation_id": valuation_id})
    if not found.ok:
        raise _fail(found)
    raw_predecessor = str(form.get("predecessor_event_id", ""))
    outcome = operate(
        request,
        "valuations.revise",
        path={"valuation_id": valuation_id},
        body={
            "facts": facts,
            "predecessor_event_id": int(raw_predecessor) if raw_predecessor.isdigit() else None,
            "document_id": form.get("document_id"),
            "reason": form.get("reason"),
        },
    )
    if outcome.ok:
        return redirect(f"/appraiser/{valuation_id}", flash="The revised valuation was recorded.")
    return _item_page(request, valuation_id, posted=posted, approaches=approaches, outcome=outcome)
