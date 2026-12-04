"""The application screens: work list, intake, parties, credit requests, collateral, pricing, valuations.

Every act is one operation. A route builds the body from the posted form and calls `operate`.
The forms come from the catalog (`catalog.entity`), so no field is written by hand here.
"""

from __future__ import annotations

import importlib
import pkgutil
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from los.web import routes as route_package
from los.web.deps import UserDep, error_context, operate, redirect, render
from los.web.forms import SOURCE_CHOICES, Field, fields_for, message_fields

router = APIRouter()

NAV = [("Applications", "/applications", ())]

PURPOSE_ROWS = 3
# The buttons of the overview: the act, the label and the transition (in `allowed_transitions`) that allows it.
TRANSITION_ACTS = [
    ("incomplete", "Mark incomplete", "incomplete"),
    ("complete", "Mark complete and start underwriting", "complete"),
    ("withdraw", "Applicant withdrew", "withdrawn"),
]
# The child entities that a screen may add, below each parent (the operation checks the catalog again).
PARTY_CHILDREN = [
    ("address", "Address"),
    ("financial_statement", "Financial statement"),
    ("credit_report", "Credit report"),
]
COLLATERAL_CHILDREN = [("structure", "Structure"), ("prior_lien", "Prior lien")]


# ------------------------------------------------------------------------------------------------ helpers


def _fail(outcome) -> HTTPException:
    """A page error for an outcome that has no page (for example 404). Never a trace."""
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _overview(request: Request, application_id: str) -> dict:
    outcome = operate(request, "applications.get", path={"application_id": application_id})
    if not outcome.ok:
        raise _fail(outcome)
    return outcome.data


def _description(request: Request, entity: str) -> dict:
    outcome = operate(request, "catalog.entity", path={"entity": entity})
    if not outcome.ok or outcome.data.get("restricted"):
        raise HTTPException(status_code=404, detail=f"There is no entity {entity}.")
    return outcome.data


def _group(
    request: Request,
    entity: str,
    prefix: str,
    title: str,
    *,
    only: list[str] | None = None,
    posted: dict[str, str] | None = None,
) -> dict:
    """One group of fields of a form: the editable fields of one entity, posted names with a prefix."""
    fields = [f for f in fields_for(_description(request, entity), {}, only) if f.editable]
    for item in fields:
        text = (posted or {}).get(prefix + item.attribute, "")
        if text:
            item.value = text
    return {"entity": entity, "prefix": prefix, "title": title, "fields": fields}


def _posted(form: Any) -> dict[str, str]:
    return {key: text.strip() for key, text in form.items() if isinstance(text, str)}


def _values(posted: dict[str, str], prefix: str) -> dict[str, str]:
    """The posted fields of one group, as text. An empty field is no value."""
    return {key[len(prefix) :]: text for key, text in posted.items() if key.startswith(prefix) and text}


def _place_errors(groups: list[dict], error: dict) -> None:
    """Show each field message at its field. What has no field stays in `error` for the top of the page."""
    given = dict(error.get("fields") or {})
    left = dict(given)
    for group in groups:
        fields: list[Field] = group["fields"]
        found = message_fields(fields, group["entity"], error["message"], {})
        for key, text in given.items():
            attribute = key.split(".", 1)[1] if key.startswith(group["entity"] + ".") else key
            if any(item.attribute == attribute for item in fields):
                found[attribute] = text
                left.pop(key, None)
        for item in fields:
            if item.attribute in found:
                item.error = found[item.attribute]
    error["fields"] = left


def _form_page(
    request: Request,
    *,
    title: str,
    action: str,
    back: str,
    groups: list[dict],
    posted: dict[str, str] | None = None,
    outcome=None,
    submit: str = "Save",
    with_source: bool = True,
    extra: dict | None = None,
):
    error = None
    status = 200
    if outcome is not None:
        error = error_context(outcome)
        status = outcome.status
        _place_errors(groups, error)
    return render(
        request,
        "applications/form.html",
        status_code=status,
        error=error,
        title=title,
        action=action,
        back=back,
        groups=groups,
        posted={"source": "applicant_stated", **(posted or {})},
        sources=SOURCE_CHOICES,
        with_source=with_source,
        submit=submit,
        **(extra or {}),
    )


def _panels() -> dict[str, Any]:
    """The panels that other route modules add to the overview, by template file name."""
    found: dict[str, Any] = {}
    for info in pkgutil.iter_modules(route_package.__path__):
        module = importlib.import_module(f"{route_package.__name__}.{info.name}")
        found.update(getattr(module, "PANELS", {}) or {})
    return dict(sorted(found.items()))


# ------------------------------------------------------------------------------------------------ list, new, overview


@router.get("/applications")
async def list_page(request: Request, _user: UserDep, status: str = ""):
    query = {"status": status} if status else None
    outcome = operate(request, "applications.list", query=query)
    if not outcome.ok:
        raise _fail(outcome)
    return render(request, "applications/list.html", items=outcome.data["items"], status=status)


@router.get("/applications/new")
async def new_page(request: Request, _user: UserDep):
    groups = [_group(request, "application", "v_", "The application", only=["channel"])]
    return _form_page(
        request, title="Take a new application", action="/applications/new", back="/applications", groups=groups,
        with_source=False, submit="Take the application",
    )  # fmt: skip


@router.post("/applications/new")
async def create(request: Request, _user: UserDep):
    posted = _posted(await request.form())
    outcome = operate(request, "applications.create", body={"channel": posted.get("v_channel", "")})
    if outcome.ok:
        return redirect(f"/applications/{outcome.data['application_id']}", flash="The application was taken.")
    groups = [_group(request, "application", "v_", "The application", only=["channel"], posted=posted)]
    return _form_page(
        request, title="Take a new application", action="/applications/new", back="/applications", groups=groups,
        outcome=outcome, with_source=False, submit="Take the application",
    )  # fmt: skip


def _overview_page(request: Request, application_id: str, *, error=None, status_code: int = 200, extra=None):
    data = _overview(request, application_id)
    allowed = set(data["allowed_transitions"])
    buttons = [(act, label) for act, label, transition in TRANSITION_ACTS if transition in allowed]
    panels = []
    for name, function in _panels().items():
        panels.append({"template": f"applications/panels/{name}", "panel": function(request, application_id)})
    codes = _description(request, "application")
    methods = next((a.get("codes", []) for a in codes["attributes"] if a["attribute"] == "channel"), [])
    return render(
        request,
        "applications/show.html",
        status_code=status_code,
        error=error,
        app=data,
        buttons=buttons,
        can_intent=data["status"] in ("inquiry", "received"),
        can_supply=data["status"] == "incomplete" and "received" in allowed,
        methods=methods,
        party_children=PARTY_CHILDREN,
        collateral_children=COLLATERAL_CHILDREN,
        panels=panels,
        **(extra or {}),
    )


@router.get("/applications/{application_id}")
async def show(request: Request, application_id: str, _user: UserDep):
    return _overview_page(request, application_id)


# ------------------------------------------------------------------------------------------------ transitions


@router.post("/applications/{application_id}/act/{act}")
async def act(request: Request, application_id: str, act: str, _user: UserDep):
    form = _posted(await request.form())
    path = {"application_id": application_id}
    if act == "intent":
        body = {"method": form.get("method", ""), "who": form.get("who", "")}
        outcome = operate(request, "applications.intent_to_proceed", path=path, body=body)
    elif act == "incomplete":
        items = [line.strip() for line in form.get("missing_items", "").splitlines() if line.strip()]
        outcome = operate(request, "applications.mark_incomplete", path=path, body={"missing_items": items})
    elif act == "supplied":
        outcome = operate(request, "applications.items_supplied", path=path, body={})
    elif act == "complete":
        outcome = operate(request, "applications.mark_complete", path=path, body={})
    elif act == "withdraw":
        outcome = operate(request, "applications.withdraw", path=path, body={})
    else:
        raise HTTPException(status_code=404, detail="There is no such act.")
    if outcome.ok:
        return redirect(f"/applications/{application_id}", flash=f"The application is now {outcome.data['status']}.")
    return _overview_page(request, application_id, error=error_context(outcome), status_code=outcome.status)


# ------------------------------------------------------------------------------------------------ parties


@router.get("/applications/{application_id}/parties/new")
async def party_new_page(request: Request, application_id: str, _user: UserDep, q: str = ""):
    _overview(request, application_id)
    return _party_page(request, application_id, q=q)


def _party_page(request: Request, application_id: str, *, q: str = "", posted=None, outcome=None):
    groups = [
        _group(request, "application_party", "a_", "Role on the application", posted=posted),
        _group(request, "party", "v_", "A new party", posted=posted),
    ]
    found = []
    if q:
        search = operate(request, "parties.search", query={"q": q})
        found = search.data["items"] if search.ok else []
    return _form_page(
        request,
        title="Add a party",
        action=f"/applications/{application_id}/parties/new",
        back=f"/applications/{application_id}",
        groups=groups,
        posted=posted,
        outcome=outcome,
        submit="Add the new party",
        extra={"search": True, "q": q, "found": found, "application_id": application_id},
    )


def _link_body(posted: dict[str, str]) -> dict[str, Any]:
    link = _values(posted, "a_")
    return {
        "role": link.get("role", ""),
        "liability": link.get("liability", ""),
        "signs_note": link.get("signs_note") == "true",
        "source": posted.get("source") or "applicant_stated",
    }


@router.post("/applications/{application_id}/parties/new")
async def party_new(request: Request, application_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {**_link_body(posted), "party": _values(posted, "v_")}
    outcome = operate(request, "applications.add_party", path={"application_id": application_id}, body=body)
    if outcome.ok:
        return redirect(f"/applications/{application_id}", flash="The party was added.")
    return _party_page(request, application_id, posted=posted, outcome=outcome)


@router.post("/applications/{application_id}/parties/existing")
async def party_existing(request: Request, application_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {**_link_body(posted), "party_id": posted.get("party_id", "")}
    outcome = operate(request, "applications.add_party", path={"application_id": application_id}, body=body)
    if outcome.ok:
        return redirect(f"/applications/{application_id}", flash="The party was added.")
    return _party_page(request, application_id, q=posted.get("q", ""), posted=posted, outcome=outcome)


# ------------------------------------------------------------------------------------------------ credit requests


def _request_groups(request: Request, posted: dict[str, str] | None = None) -> list[dict]:
    groups = [_group(request, "credit_request", "v_", "The credit request", posted=posted)]
    for index in range(PURPOSE_ROWS):
        groups.append(_group(request, "purpose_allocation", f"p{index}_", f"Purpose {index + 1}", posted=posted))
    return groups


@router.get("/applications/{application_id}/credit-requests/new")
async def request_new_page(request: Request, application_id: str, _user: UserDep):
    _overview(request, application_id)
    return _form_page(
        request,
        title="Add a credit request",
        action=f"/applications/{application_id}/credit-requests/new",
        back=f"/applications/{application_id}",
        groups=_request_groups(request),
        submit="Add the credit request",
        extra={"note": "The amounts of the purposes must add up to the requested amount. Leave unused rows empty."},
    )


@router.post("/applications/{application_id}/credit-requests/new")
async def request_new(request: Request, application_id: str, _user: UserDep):
    posted = _posted(await request.form())
    purposes = [row for index in range(PURPOSE_ROWS) if (row := _values(posted, f"p{index}_"))]
    body = {
        "facts": _values(posted, "v_"),
        "purposes": purposes,
        "source": posted.get("source") or "applicant_stated",
    }
    outcome = operate(request, "applications.add_credit_request", path={"application_id": application_id}, body=body)
    if outcome.ok:
        return redirect(f"/applications/{application_id}", flash="The credit request was added.")
    return _form_page(
        request,
        title="Add a credit request",
        action=f"/applications/{application_id}/credit-requests/new",
        back=f"/applications/{application_id}",
        groups=_request_groups(request, posted),
        posted=posted,
        outcome=outcome,
        submit="Add the credit request",
        extra={"note": "The amounts of the purposes must add up to the requested amount. Leave unused rows empty."},
    )


# ------------------------------------------------------------------------------------------------ collateral


def _collateral_page(request: Request, application_id: str, request_id: str, posted=None, outcome=None):
    groups = [
        _group(request, "collateral", "v_", "The collateral", posted=posted),
        _group(request, "collateral_link", "l_", "The link to the credit request", posted=posted),
    ]
    return _form_page(
        request,
        title="Add a collateral",
        action=f"/applications/{application_id}/credit-requests/{request_id}/collateral/new",
        back=f"/applications/{application_id}",
        groups=groups,
        posted=posted,
        outcome=outcome,
        submit="Add the collateral",
    )


@router.get("/applications/{application_id}/credit-requests/{request_id}/collateral/new")
async def collateral_new_page(request: Request, application_id: str, request_id: str, _user: UserDep):
    _overview(request, application_id)
    return _collateral_page(request, application_id, request_id)


@router.post("/applications/{application_id}/credit-requests/{request_id}/collateral/new")
async def collateral_new(request: Request, application_id: str, request_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {
        "collateral": _values(posted, "v_"),
        "link": _values(posted, "l_"),
        "source": posted.get("source") or "applicant_stated",
    }
    outcome = operate(request, "applications.add_collateral", path={"credit_request_id": request_id}, body=body)
    if outcome.ok:
        return redirect(f"/applications/{application_id}", flash="The collateral was added.")
    return _collateral_page(request, application_id, request_id, posted, outcome)


# ------------------------------------------------------------------------------------------------ child entities


def _child_page(
    request: Request, application_id: str, parent: str, parent_id: str, child: str, posted=None, outcome=None
):
    groups = [_group(request, child, "v_", child.replace("_", " ").capitalize(), posted=posted)]
    return _form_page(
        request,
        title=f"Add: {child.replace('_', ' ')}",
        action=f"/applications/{application_id}/add/{parent}/{parent_id}/{child}",
        back=f"/applications/{application_id}",
        groups=groups,
        posted=posted,
        outcome=outcome,
        submit="Save",
        extra={"with_dates": True},
    )


@router.get("/applications/{application_id}/add/{parent}/{parent_id}/{child}")
async def child_page(request: Request, application_id: str, parent: str, parent_id: str, child: str, _user: UserDep):
    _overview(request, application_id)
    return _child_page(request, application_id, parent, parent_id, child)


@router.post("/applications/{application_id}/add/{parent}/{parent_id}/{child}")
async def child_add(request: Request, application_id: str, parent: str, parent_id: str, child: str, _user: UserDep):
    posted = _posted(await request.form())
    body: dict[str, Any] = {"values": _values(posted, "v_"), "source": posted.get("source") or "applicant_stated"}
    if posted.get("as_of_date"):
        body["as_of_date"] = posted["as_of_date"]
    path = {"entity": parent, "entity_id": parent_id, "child_entity": child}
    outcome = operate(request, "applications.add_child", path=path, body=body)
    if outcome.ok:
        if child == "financial_statement":
            new_id = outcome.data["entity_id"]
            return redirect(
                f"/applications/{application_id}/add/financial_statement/{new_id}/income_line",
                flash="The financial statement was saved. Add its income lines.",
            )
        return redirect(f"/applications/{application_id}", flash="The record was saved.")
    return _child_page(request, application_id, parent, parent_id, child, posted, outcome)


# ------------------------------------------------------------------------------------------------ pricing


def _pricing_page(request: Request, application_id: str, request_id: str, posted=None, outcome=None):
    groups = [_group(request, "pricing_terms", "v_", "Pricing terms", posted=posted)]
    return _form_page(
        request,
        title="Price the credit request",
        action=f"/applications/{application_id}/credit-requests/{request_id}/pricing",
        back=f"/applications/{application_id}",
        groups=groups,
        posted=posted,
        outcome=outcome,
        submit="Store the pricing",
        with_source=False,
        extra={"note": "APR, APOR, rate spread and EIR are derived by rules. They show after you store the pricing."},
    )


@router.get("/applications/{application_id}/credit-requests/{request_id}/pricing")
async def pricing_page(request: Request, application_id: str, request_id: str, _user: UserDep):
    _overview(request, application_id)
    return _pricing_page(request, application_id, request_id)


@router.post("/applications/{application_id}/credit-requests/{request_id}/pricing")
async def pricing(request: Request, application_id: str, request_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body: dict[str, Any] = {"terms": _values(posted, "v_")}
    outcome = operate(request, "applications.price", path={"credit_request_id": request_id}, body=body)
    if outcome.ok:
        data = outcome.data
        shown = ", ".join(f"{label} {data[key]}" for key, label in (("apr", "APR"), ("eir", "EIR")) if data.get(key))
        return redirect(
            f"/applications/{application_id}", flash="The pricing was stored." + (f" {shown}." if shown else "")
        )
    return _pricing_page(request, application_id, request_id, posted, outcome)


# ------------------------------------------------------------------------------------------------ valuations


def _valuation_page(request: Request, application_id: str, collateral_id: str, *, posted=None, outcome=None):
    _overview(request, application_id)
    listed = operate(request, "valuations.list", path={"collateral_id": collateral_id})
    if not listed.ok:
        raise _fail(listed)
    parties = operate(request, "parties.search")
    groups = [_group(request, "valuation", "v_", "Result of the valuation", posted=posted)]
    error = None
    status = 200
    if outcome is not None:
        error = error_context(outcome)
        status = outcome.status
        if posted and posted.get("valuation_id"):
            _place_errors(groups, error)
    return render(
        request,
        "applications/valuations.html",
        status_code=status,
        error=error,
        application_id=application_id,
        collateral_id=collateral_id,
        valuations=listed.data["items"],
        parties=parties.data["items"] if parties.ok else [],
        groups=groups,
        posted=posted or {},
    )


@router.get("/applications/{application_id}/collateral/{collateral_id}/valuations")
async def valuation_page(request: Request, application_id: str, collateral_id: str, _user: UserDep):
    return _valuation_page(request, application_id, collateral_id)


@router.post("/applications/{application_id}/collateral/{collateral_id}/valuations/order")
async def valuation_order(request: Request, application_id: str, collateral_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {"evaluator_party_id": posted.get("evaluator_party_id", "")}
    outcome = operate(request, "valuations.order", path={"collateral_id": collateral_id}, body=body)
    here = f"/applications/{application_id}/collateral/{collateral_id}/valuations"
    if outcome.ok:
        return redirect(here, flash="The valuation was ordered.")
    return _valuation_page(request, application_id, collateral_id, posted=posted, outcome=outcome)


@router.post("/applications/{application_id}/collateral/{collateral_id}/valuations/{valuation_id}/complete")
async def valuation_complete(
    request: Request, application_id: str, collateral_id: str, valuation_id: str, _user: UserDep
):
    posted = _posted(await request.form())
    outcome = operate(
        request, "valuations.complete", path={"valuation_id": valuation_id}, body={"facts": _values(posted, "v_")}
    )
    here = f"/applications/{application_id}/collateral/{collateral_id}/valuations"
    if outcome.ok:
        return redirect(here, flash="The valuation was completed.")
    return _valuation_page(
        request, application_id, collateral_id, posted={**posted, "valuation_id": valuation_id}, outcome=outcome
    )


@router.post("/applications/{application_id}/collateral/{collateral_id}/valuations/{valuation_id}/rely-on")
async def valuation_rely_on(
    request: Request, application_id: str, collateral_id: str, valuation_id: str, _user: UserDep
):
    outcome = operate(request, "valuations.rely_on", path={"valuation_id": valuation_id}, body={})
    here = f"/applications/{application_id}/collateral/{collateral_id}/valuations"
    if outcome.ok:
        return redirect(here, flash="The decision now relies on this valuation.")
    return _valuation_page(request, application_id, collateral_id, outcome=outcome)
