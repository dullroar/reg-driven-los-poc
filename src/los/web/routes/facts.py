"""Facts of one entity row: show, edit, history, and the page that says why a field exists."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from los.web.deps import UserDep, error_context, operate, redirect, render
from los.web.forms import SOURCE_CHOICES, VERIFICATION_CHOICES, fields_for, form_values, message_fields, with_errors
from los.web.markdown import to_html

router = APIRouter()


def _not_found(outcome) -> HTTPException:
    """A 404 for every outcome that gives no data (unknown, restricted or absent). Never a trace."""
    message = error_context(outcome)["message"] if outcome.status != 200 else "Not found."
    return HTTPException(status_code=404 if outcome.status == 404 else outcome.status, detail=message)


def _load(request: Request, entity: str, entity_id: str):
    """Read the description and the current facts. Raise 404 when the entity is restricted, unknown or absent."""
    facts = operate(request, "facts.get", path={"entity": entity, "entity_id": entity_id})
    if not facts.ok:
        raise _not_found(facts)
    description = operate(request, "catalog.entity", path={"entity": entity})
    if not description.ok or description.data.get("restricted"):
        raise HTTPException(status_code=404, detail=f"There is no entity {entity}.")
    return description.data, facts.data


@router.get("/e/{entity}/{entity_id}")
async def show(request: Request, entity: str, entity_id: str, _user: UserDep):
    description, facts = _load(request, entity, entity_id)
    return render(request, "facts/show.html", entity=entity, entity_id=entity_id, fields=fields_for(description, facts))


def _edit_page(request, entity, entity_id, description, facts, posted, *, outcome=None):
    fields = fields_for(description, facts)
    error = None
    status = 200
    if outcome is not None:
        error = error_context(outcome)
        status = outcome.status
        messages = message_fields(fields, entity, error["message"], error["fields"])
        fields = with_errors(fields, messages, posted.get("values", {}))
        # Field messages show at their field; keep only the rest in the general block.
        error["fields"] = {}
    return render(
        request,
        "forms/edit.html",
        status_code=status,
        error=error,
        entity=entity,
        entity_id=entity_id,
        fields=fields,
        posted=posted,
        sources=SOURCE_CHOICES,
        verifications=VERIFICATION_CHOICES,
    )


@router.get("/e/{entity}/{entity_id}/edit")
async def edit(request: Request, entity: str, entity_id: str, _user: UserDep):
    description, facts = _load(request, entity, entity_id)
    return _edit_page(request, entity, entity_id, description, facts, {"source": "applicant_stated"})


@router.post("/e/{entity}/{entity_id}/edit")
async def save(request: Request, entity: str, entity_id: str, _user: UserDep):
    description, facts = _load(request, entity, entity_id)
    form = await request.form()
    values = form_values(form)
    posted = {
        key: str(form.get(key) or "").strip()
        for key in ("source", "as_of_date", "verification_status", "supporting_document_id", "change_reason")
    }
    body = {"values": values, "source": posted["source"] or "applicant_stated"}
    for key in ("as_of_date", "verification_status", "supporting_document_id", "change_reason"):
        if posted[key]:
            body[key] = posted[key]
    outcome = operate(request, "facts.record", path={"entity": entity, "entity_id": entity_id}, body=body)
    if outcome.ok:
        return redirect(f"/e/{entity}/{entity_id}", flash="The facts were saved.")
    if outcome.status == 404:
        raise _not_found(outcome)
    posted["values"] = values
    return _edit_page(request, entity, entity_id, description, facts, posted, outcome=outcome)


@router.get("/e/{entity}/{entity_id}/{attribute}/history")
async def history(request: Request, entity: str, entity_id: str, attribute: str, _user: UserDep):
    description, _facts = _load(request, entity, entity_id)
    outcome = operate(request, "facts.history", path={"entity": entity, "entity_id": entity_id, "attribute": attribute})
    if not outcome.ok:
        raise _not_found(outcome)
    label = next((a["label"] for a in description["attributes"] if a["attribute"] == attribute), attribute)
    return render(
        request,
        "facts/history.html",
        entity=entity,
        entity_id=entity_id,
        attribute=attribute,
        label=label,
        items=outcome.data["items"],
    )


@router.get("/why/{entity}/{attribute}")
async def why(request: Request, entity: str, attribute: str, _user: UserDep):
    description = operate(request, "catalog.entity", path={"entity": entity})
    if not description.ok or description.data.get("restricted"):
        raise HTTPException(status_code=404, detail=f"There is no entity {entity}.")
    outcome = operate(request, "why.attribute", path={"entity": entity, "attribute": attribute})
    if not outcome.ok:
        raise _not_found(outcome)
    data = outcome.data
    return render(
        request,
        "facts/why.html",
        label=data["label"],
        requirements=data["requirements"],
        body_html=to_html(data["markdown"]),
    )
