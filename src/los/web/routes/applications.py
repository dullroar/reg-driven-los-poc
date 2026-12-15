"""The application screens: work list, intake, parties, credit requests, collateral, pricing, valuations.

Every act is one operation. A route builds the body from the posted form and calls `operate`.
The forms come from the catalog (`catalog.entity`), so no field is written by hand here.
"""

from __future__ import annotations

import importlib
import pkgutil
import re
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from los.operations.local_time import local_display
from los.web import routes as route_package
from los.web.deps import (
    TEMPLATES,
    UserDep,
    can_open_independent_review,
    error_context,
    operate,
    redirect,
    render,
    require_operation,
    stop_error_context,
)
from los.web.forms import SOURCE_CHOICES, Field, coverage_choices, fields_for, message_fields, opens, split_fields
from los.web.missing import facts_in_words

router = APIRouter()

# Each role but the appraiser: the registry does not let the appraiser read the applications.
NAV = [
    (
        "Applications",
        "/applications",
        (
            "loan_officer",
            "customer_service_rep",
            "underwriter",
            "compliance",
            "examiner",
            "approver",
            "closer",
            "funding_authorizer",
            "funding_releaser",
            "administrator",
        ),
    )
]

PURPOSE_ROWS = 3
LINK_FIELDS = ["role", "liability", "signs_note"]
# The kinds of valuation that a loan officer or a customer service representative records.
DATA_ENTRY_KINDS = ("applicant_estimate", "purchase_price", "avm")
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
COLLATERAL_CHILDREN = [
    ("structure", "Structure"),
    ("prior_lien", "Prior lien"),
    ("insurance_policy", "Insurance policy"),
]


# The outcomes of the rules that need more than "underscore to space".
OUTCOME_WORDS = {
    "hpml": "HPML",
    "not_hpml": "Not HPML",
    "ybs": "YBS",
    "not_ybs": "Not YBS",
    "hvcre": "HVCRE",
    "not_hvcre": "Not HVCRE",
    "in_sfha_no_nfip": "In a special flood hazard area, with no NFIP",
    "not_in_sfha": "Not in a special flood hazard area",
    "indeterminate": "Not determined",
    "regime_a": "Regime A",
    "regime_b": "Regime B",
    "regime_c": "Regime C",
}
_ID = re.compile(r"\b[0-9a-fA-F]{32}\b")
_DOTTED = re.compile(r"\b([a-z]+(?:_[a-z0-9]+)*)\.([a-z]+(?:_[a-z0-9]+)+)\b")
_CODE = re.compile(r"\b[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+\b")
_TIME = re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}):\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?")
_AMOUNT = re.compile(r"(?<![\d.,-])(?<!CFR )(?<!\u00a7 )\d{4,}\.\d{2}(?![\d(])")
# Words of stored text and of the catalog that the glossary does not permit, with the words that the screen shows.
# The order is important: a long phrase comes before a short one. `state` here is one of the United States.
_TERMS = tuple(
    (re.compile(pattern), text)
    for pattern, text in (
        (r"^None$", "Nothing"),
        (r"\bdwelling 1 4\b", "dwelling for 1 to 4 families"),
        (r"^State$", "One of the United States"),
        (r"^US state$", "In the United States"),
        (r"^Credential state$", "Credential: which of the United States"),
        (r"The state that issued", "Which of the United States issued"),
        (r"abbreviation of the state of the property", "abbreviation, for the property"),
        (r"abbreviation of the state\.", "abbreviation, for the United States."),
        (r"2 digits of the state and 3 of the county", "2 digits, then 3 digits, for state and county"),
        (r"Property state, county and census tract", "Property: state and county, and census tract"),
        (r"\bon file\b", "on record"),
        (r"\bin the file\b", "in the application"),
        (r"\bthe file documentation\b", "the documentation in the application"),
        (r"\bthe result of\b", "the outcome of"),
        (r"\bresult, date\b", "outcome, date"),
        (r"\b(?:credit )?request proceeds screen\b", "credit request proceeds screen"),
        (r"\bRequest the demographic\b", "Ask for the demographic"),
        (r"\bright to request\b", "right to ask for"),
        (r"\brecent requests for the credit report\b", "recent inquiries about the credit report"),
        (r"\bunderwriter's\b", "Credit Analyst's"),
        (r"\bother evaluation\b", "of another kind"),
        (r"\bevaluation date\b", "date of the check"),
    )
)


def plain(text: Any, known: dict[str, str] | None = None) -> str:
    """Stored text (a rationale, a task title) in the words of the screen: names for IDs, words for codes."""
    out = str(text or "")
    for key in sorted(known or {}, key=len, reverse=True):
        out = re.sub(rf"(?<![\w-]){re.escape(key)}(?![\w-])", lambda _m, k=key: known[k], out)
    out = facts_in_words(out)
    out = _ID.sub("(a record)", out)
    out = _DOTTED.sub(r"\1 \2", out)
    out = _CODE.sub(lambda m: m.group(0).replace("_", " "), out)
    out = _TIME.sub(lambda match: local_display(match.group(0)) or "Time zone or date not recorded", out)
    out = _AMOUNT.sub(lambda m: f"{Decimal(m.group(0)):,.2f}", out)
    for pattern, word in _TERMS:
        out = pattern.sub(word, out)
    return out


def words(code: Any) -> str:
    """A code that has no code set (an outcome, a status of a deadline) as words."""
    if code is None or code == "":
        return "Not recorded"
    return OUTCOME_WORDS.get(str(code)) or str(code).replace("_", " ").capitalize()


TEMPLATES.env.filters.update(plain=plain, words=words)


# ------------------------------------------------------------------------------------------------ helpers


def _fail(outcome) -> HTTPException:
    """A page error for an outcome that has no page (for example 404). Never a trace."""
    return HTTPException(status_code=outcome.status, detail=error_context(outcome)["message"])


def _overview(request: Request, application_id: str) -> dict:
    outcome = operate(request, "applications.get", path={"application_id": application_id})
    if not outcome.ok:
        raise _fail(outcome)
    return outcome.data


def _known_names(request: Request, data: dict) -> dict[str, str]:
    """The name of each record of the application, by its ID. The panels use it for subjects and stored text."""
    refs: dict[str, str] = {data["application_id"]: f"application:{data['application_id']}"}
    for party in data["parties"]:
        refs[party["party_id"]] = refs[party["application_party_id"]] = f"party:{party['party_id']}"
    for item in data["credit_requests"]:
        refs[item["credit_request_id"]] = f"credit_request:{item['credit_request_id']}"
        for link in item["collateral"]:
            reference = f"collateral:{link['collateral_id']}"
            refs[link["collateral_id"]] = refs[link["collateral_link_id"]] = reference
    outcome = operate(request, "names.resolve", query={"refs": ",".join(dict.fromkeys(refs.values()))})
    names = {item["ref"]: item["text"] for item in outcome.data["items"]} if outcome.ok else {}
    return {key: names[ref] for key, ref in refs.items() if ref in names}


def _status_label(request: Request, status: str) -> str:
    outcome = operate(request, "catalog.code_set", path={"code_set": "AppStatus"})
    labels = {item["code"]: item["label"] for item in outcome.data["items"]} if outcome.ok else {}
    return labels.get(status) or words(status)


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
    """One group of fields of a form: the editable fields of one entity, posted names with a prefix. A field
    that the product sets (`system`) is not on a form."""
    described = fields_for(_description(request, entity), {}, only)
    fields = [f for f in described if f.editable and f.group != "system"]
    for item in fields:
        text = (posted or {}).get(prefix + item.attribute, "")
        if text:
            item.value = text
    coverage_choices(entity, fields)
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
    for group in groups:
        group["first"], group["later"] = split_fields(group["fields"])
        for item in group["fields"]:
            if item.kind == "tri":  # `app_field` shows no class beside a yes or no field: put it in the label
                item.label = f"{item.label} ({item.class_name})"
    later = [item for group in groups for item in group["later"]]
    return render(
        request,
        "applications/form.html",
        status_code=status,
        error=error,
        title=title,
        action=action,
        back=back,
        groups=groups,
        has_more=bool(later),
        more_open=opens(later),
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


def _application_number_key(item: dict) -> str:
    return item.get("application_number") or ""


@router.get("/applications")
async def list_page(request: Request, _user: UserDep, status: str = "", mine: str = "", q: str = ""):
    query = {"status": status, "assigned_to": "me" if mine else "", "q": q.strip()}
    outcome = operate(request, "applications.list", query={key: text for key, text in query.items() if text})
    if not outcome.ok:
        raise _fail(outcome)
    statuses = operate(request, "catalog.code_set", path={"code_set": "AppStatus"})
    return render(
        request,
        "applications/list.html",
        items=sorted(outcome.data["items"], key=_application_number_key),
        statuses=statuses.data["items"] if statuses.ok else [],
        status=status,
        mine=bool(mine),
        q=q.strip(),
    )


@router.get("/applications/new")
async def new_page(request: Request, _user: UserDep):
    require_operation(request, "applications.create")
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


def _document_types(request: Request) -> list[dict]:
    outcome = operate(request, "catalog.code_set", path={"code_set": "document.document_type"})
    return outcome.data["items"] if outcome.ok else []


def _overview_page(request: Request, application_id: str, *, error=None, status_code: int = 200, extra=None):
    from los.web.routes.facts import structured

    data = _overview(request, application_id)
    allowed = set(data["allowed_transitions"])
    buttons = [(act, label) for act, label, transition in TRANSITION_ACTS if transition in allowed]
    panels = []
    for name, function in _panels().items():
        panels.append({"template": f"applications/panels/{name}", "panel": function(request, application_id)})
    codes = _description(request, "application")
    methods = next((a.get("codes", []) for a in codes["attributes"] if a["attribute"] == "channel"), [])
    organizations = operate(request, "organizations.list")
    items = operate(request, "applications.recorded_items", path={"application_id": application_id})
    contacts = operate(request, "applications.party_contacts", path={"application_id": application_id})
    return render(
        request,
        "applications/show.html",
        status_code=status_code,
        error=error,
        app=data,
        items=items.data if items.ok else {},
        structured=structured,
        contacts={p["party_id"]: p for p in contacts.data["parties"]} if contacts.ok else {},
        known=_known_names(request, data),
        buttons=buttons,
        can_intent=data["status"] in ("inquiry", "received"),
        can_open_review=can_open_independent_review(request, application_id),
        can_supply=data["status"] == "incomplete" and "received" in allowed,
        methods=methods,
        organizations=organizations.data["items"] if organizations.ok else [],
        document_types=_document_types(request),
        party_children=PARTY_CHILDREN,
        collateral_children=COLLATERAL_CHILDREN,
        panels=panels,
        **(extra or {}),
    )


@router.get("/applications/{application_id}")
async def show(request: Request, application_id: str, _user: UserDep):
    return _overview_page(request, application_id)


@router.post("/applications/{application_id}/organization")
async def assign_organization(request: Request, application_id: str, _user: UserDep):
    form = _posted(await request.form())
    institution, separator, office = form.get("office", "").partition("|")
    if not separator:
        return _overview_page(request, application_id, error={"message": "Select an office."}, status_code=400)
    body = {"originating_institution_id": institution, "originating_office_id": office}
    if form.get("change_reason"):
        body["change_reason"] = form["change_reason"]
    outcome = operate(request, "organizations.assign", path={"application_id": application_id}, body=body)
    if outcome.ok:
        return redirect(f"/applications/{application_id}")
    return _overview_page(
        request, application_id, error=stop_error_context(request, outcome), status_code=outcome.status
    )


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
        label = _status_label(request, outcome.data["status"])
        return redirect(f"/applications/{application_id}", flash=f"The application is now {label}.")
    error = error_context(outcome)
    error["message"] = plain(error["message"])
    return _overview_page(request, application_id, error=error, status_code=outcome.status)


def _after(request: Request, application_id: str, outcome, flash: str):
    if outcome.ok:
        return redirect(f"/applications/{application_id}", flash=flash)
    error = stop_error_context(request, outcome)
    error["message"] = plain(error["message"])
    return _overview_page(request, application_id, error=error, status_code=outcome.status)


@router.post("/applications/{application_id}/conditions")
async def record_condition(request: Request, application_id: str, _user: UserDep):
    form = _posted(await request.form())
    body: dict[str, Any] = {"condition": form.get("condition", ""), "note": form.get("note", "")}
    if body["condition"] == "settlement_provider_list_sent":
        body["provider_list"] = {
            "credit_request_id": form.get("credit_request_id", ""),
            "providers": [
                {
                    "service": form.get("service", ""),
                    "name": form.get("provider_name", ""),
                    "contact": form.get("contact", ""),
                }
            ],
            "consumer_may_choose_other": form.get("choice") == "yes",
            "act": form.get("act", ""),
            "delivered_on": form.get("delivered_on", ""),
            "received_on": form.get("received_on") or None,
            "receipt_evidence": form.get("receipt_evidence") or None,
        }
    if form.get("deadline_id"):
        try:
            body["deadline_id"] = int(form["deadline_id"])
        except ValueError:
            raise HTTPException(status_code=422, detail="Select the flood insurance condition.") from None
    outcome = operate(request, "deadlines.record_condition", path={"application_id": application_id}, body=body)
    return _after(request, application_id, outcome, "The condition was recorded.")


@router.post("/applications/{application_id}/flood-determination-completions")
async def record_flood_determination_completion(request: Request, application_id: str, _user: UserDep):
    form = _posted(await request.form())
    try:
        deadline, determination_id, document_id = form.get("flood_form", "").split("/", 2)
        deadline_id = int(deadline)
    except ValueError:
        raise HTTPException(status_code=422, detail="Select the completed form for a flood determination.") from None
    outcome = operate(
        request,
        "flood.record_determination_completion",
        path={"application_id": application_id},
        body={
            "deadline_id": deadline_id,
            "flood_determination_id": determination_id,
            "evidence_document_id": document_id,
        },
    )
    return _after(request, application_id, outcome, "The flood determination was recorded for this building.")


@router.post("/applications/{application_id}/valuation-copy-evidence")
async def record_valuation_copy_evidence(request: Request, application_id: str, _user: UserDep):
    from los.operations.local_time import wall_instant

    form = _posted(await request.form())
    try:
        valuation_id, version = form.get("version", "").split("/", 1)
        delivered_on, delivered_time = form.get("delivered_at", "").split("T", 1)
        delivered = wall_instant(delivered_on, delivered_time, form.get("delivered_fold", ""))
        body = {
            "valuation_id": valuation_id,
            "version_event_id": int(version),
            "recipient_party_id": form.get("recipient_party_id", ""),
            "method": form.get("method", ""),
            "delivered_at": delivered.isoformat(),
        }
        if form.get("received_at"):
            received_on, received_time = form["received_at"].split("T", 1)
            body["received_at"] = wall_instant(received_on, received_time, form.get("received_fold", "")).isoformat()
        if form.get("receipt_evidence"):
            body["receipt_evidence"] = form["receipt_evidence"]
    except ValueError:
        raise HTTPException(422, "Select the valuation and enter a valid local delivery or receipt time.") from None
    outcome = operate(request, "valuations.record_copy", path={"application_id": application_id}, body=body)
    return _after(request, application_id, outcome, "The copy delivery was recorded.")


@router.post("/applications/{application_id}/valuation-completion")
async def record_valuation_completion(request: Request, application_id: str, _user: UserDep):
    form = await request.form()
    try:
        copies = [int(value) for value in form.getlist("copy_event_id")]
    except (TypeError, ValueError):
        raise HTTPException(422, "Select the recorded deliveries.") from None
    outcome = operate(
        request,
        "valuations.record_completion",
        path={"application_id": application_id, "deadline_id": str(form.get("deadline_id", ""))},
        body={
            "copy_event_ids": copies,
            "electronic_consent_evidence": str(form.get("electronic_consent_evidence", "")),
        },
    )
    return _after(request, application_id, outcome, "The evidence for the valuation copies was recorded.")


@router.post("/applications/{application_id}/notice-recipient")
async def record_notice_recipient(request: Request, application_id: str, _user: UserDep):
    form = _posted(await request.form())
    body = {
        "values": {"notice_recipient_party_id": form.get("party_id", "")},
        "source": "applicant_stated",
        "change_reason": "The notice recipient was recorded on the application page.",
    }
    path = {"entity": "application", "entity_id": application_id}
    outcome = operate(request, "facts.record", path=path, body=body)
    return _after(request, application_id, outcome, "The notice recipient was recorded.")


@router.post("/applications/{application_id}/documents")
async def record_document(request: Request, application_id: str, _user: UserDep):
    form = _posted(await request.form())
    body = {
        "document_type": form.get("document_type", ""),
        "source": form.get("source", ""),
        "application_id": application_id,
    }
    outcome = operate(request, "documents.record", body=body)
    return _after(request, application_id, outcome, "The document was recorded.")


@router.post("/applications/{application_id}/verification-requests")
async def request_verification(request: Request, application_id: str, _user: UserDep):
    form = _posted(await request.form())
    body = {"credit_request_id": form.get("credit_request_id", ""), "document_type": form.get("document_type", "")}
    path = {"application_id": application_id}
    outcome = operate(request, "documents.request_verification", path=path, body=body)
    return _after(request, application_id, outcome, "The request for verification was recorded.")


# ------------------------------------------------------------------------------------------------ parties


@router.get("/applications/{application_id}/parties/new")
async def party_new_page(request: Request, application_id: str, _user: UserDep, q: str = ""):
    require_operation(request, "applications.add_party")
    _overview(request, application_id)
    return _party_page(request, application_id, q=q)


def _party_page(request: Request, application_id: str, *, q: str = "", posted=None, outcome=None):
    groups = [
        # Only the fields that `applications.add_party` stores. The page of the facts records the others.
        _group(request, "application_party", "a_", "Role on the application", only=LINK_FIELDS, posted=posted),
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


# ------------------------------------------------------------------------------------------------ credit reports


def _parameter_values(request: Request, name: str) -> list[Any]:
    """Each version of the value of one parameter, as `parameters.history` gives them."""
    outcome = operate(request, "parameters.history", path={"name": name})
    if not outcome.ok:
        raise _fail(outcome)
    return [version["value"] for version in outcome.data["versions"]]


def _parameter_now(request: Request, name: str) -> Any:
    outcome = operate(request, "parameters.list")
    if not outcome.ok:
        raise _fail(outcome)
    return next((item["value"] for item in outcome.data["items"] if item["parameter"] == name), "Not recorded")


def _credit_reports_page(request: Request, application_id: str, party_id: str, *, posted=None, outcome=None):
    overview = _overview(request, application_id)
    party = next((p for p in overview["parties"] if p["party_id"] == party_id), None)
    if party is None:
        raise HTTPException(status_code=404, detail="The party is not on the application.")
    listed = operate(request, "credit_reports.list", path={"party_id": party_id})
    if not listed.ok:
        raise _fail(listed)
    groups = [
        _group(request, "credit_report", "v_", "The pull", only=["permissible_purpose"], posted=posted),
    ]
    error = None
    status = 200
    if outcome is not None:
        error = error_context(outcome)
        status = outcome.status
        _place_errors(groups, error)
    return render(
        request,
        "applications/credit_reports.html",
        status_code=status,
        error=error,
        application_id=application_id,
        party=party,
        is_final=overview["is_final"],
        reports=listed.data["items"],
        simulator_names=_parameter_values(request, "credit_bureau_name"),
        score_min=_parameter_now(request, "credit_bureau_score_min"),
        score_max=_parameter_now(request, "credit_bureau_score_max"),
        groups=groups,
    )


@router.get("/applications/{application_id}/parties/{party_id}/credit-reports")
async def credit_reports_page(request: Request, application_id: str, party_id: str, _user: UserDep):
    return _credit_reports_page(request, application_id, party_id)


@router.post("/applications/{application_id}/parties/{party_id}/credit-reports")
async def credit_report_pull(request: Request, application_id: str, party_id: str, _user: UserDep):
    posted = _posted(await request.form())
    body = {"permissible_purpose": posted.get("v_permissible_purpose", ""), "application_id": application_id}
    outcome = operate(request, "credit_reports.pull", path={"party_id": party_id}, body=body)
    if outcome.ok:
        return redirect(
            f"/applications/{application_id}/parties/{party_id}/credit-reports",
            flash=f"The credit report was received. The score is {outcome.data['score']}.",
        )
    return _credit_reports_page(request, application_id, party_id, posted=posted, outcome=outcome)


# ------------------------------------------------------------------------------------------------ credit requests


def _request_groups(request: Request, posted: dict[str, str] | None = None) -> list[dict]:
    groups = [_group(request, "credit_request", "v_", "The credit request", posted=posted)]
    for index in range(PURPOSE_ROWS):
        groups.append(_group(request, "purpose_allocation", f"p{index}_", f"Purpose {index + 1}", posted=posted))
    return groups


@router.get("/applications/{application_id}/credit-requests/new")
async def request_new_page(request: Request, application_id: str, _user: UserDep):
    require_operation(request, "applications.add_credit_request")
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
    require_operation(request, "applications.add_collateral")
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


def _default_source(child: str) -> str:
    """The source that a child form has at first. A credit report does not come from the applicant."""
    return "third_party" if child == "credit_report" else "applicant_stated"


def _child_back(application_id: str, parent: str, parent_id: str, child: str) -> str:
    if parent == "party" and child == "credit_report":
        return f"/applications/{application_id}/parties/{parent_id}/credit-reports"
    return f"/applications/{application_id}"


def _child_page(
    request: Request, application_id: str, parent: str, parent_id: str, child: str, posted=None, outcome=None
):
    groups = [_group(request, child, "v_", child.replace("_", " ").capitalize(), posted=posted)]
    by_hand = child == "credit_report"
    return _form_page(
        request,
        title="Record a report by hand" if by_hand else f"Add: {child.replace('_', ' ')}",
        action=f"/applications/{application_id}/add/{parent}/{parent_id}/{child}",
        back=_child_back(application_id, parent, parent_id, child),
        groups=groups,
        posted={"source": _default_source(child), **(posted or {})},
        outcome=outcome,
        submit="Save",
        extra={"with_dates": True},
    )


@router.get("/applications/{application_id}/add/{parent}/{parent_id}/{child}")
async def child_page(request: Request, application_id: str, parent: str, parent_id: str, child: str, _user: UserDep):
    require_operation(request, "applications.add_child")
    _overview(request, application_id)
    return _child_page(request, application_id, parent, parent_id, child)


@router.post("/applications/{application_id}/add/{parent}/{parent_id}/{child}")
async def child_add(request: Request, application_id: str, parent: str, parent_id: str, child: str, _user: UserDep):
    posted = _posted(await request.form())
    body: dict[str, Any] = {"values": _values(posted, "v_"), "source": posted.get("source") or _default_source(child)}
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
        return redirect(_child_back(application_id, parent, parent_id, child), flash="The record was saved.")
    return _child_page(request, application_id, parent, parent_id, child, posted, outcome)


# ------------------------------------------------------------------------------------------------ pricing

# Requirement N-04 needs the adjustment facts for every rate that is not fixed.
RATE_ADJUSTMENT_FIELDS = frozenset(
    {
        "index_name",
        "margin",
        "externally_published_index",
        "first_adjust_date",
        "adjust_frequency",
        "periodic_cap",
        "lifetime_cap",
        "floor",
        "adjustment_factors",
    }
)
RATE_TYPES = {"fixed", "adjustable", "variable_administered", "step"}


def _pricing_page(request: Request, application_id: str, request_id: str, posted=None, outcome=None, rate_type=""):
    groups = [_group(request, "pricing_terms", "v_", "Pricing terms", posted=posted)]
    fields = groups[0]["fields"]
    choices = next(item.options for item in fields if item.attribute == "rate_type")
    overview = _overview(request, application_id)
    credit = next((item for item in overview["credit_requests"] if item["credit_request_id"] == request_id), None)
    if credit is None:
        raise HTTPException(status_code=404, detail="There is no such credit request on this application.")
    selected = (posted or {}).get("v_rate_type") or rate_type or (credit.get("pricing") or {}).get("rate_type", "")
    if selected not in RATE_TYPES:
        selected = ""
    groups[0]["fields"] = [
        item
        for item in fields
        if item.attribute != "rate_type"
        and (selected and (selected != "fixed" or item.attribute not in RATE_ADJUSTMENT_FIELDS))
    ]
    rate = operate(
        request, "mla_draft.mapr_assessment", path={"application_id": application_id, "credit_request_id": request_id}
    )
    if not rate.ok:
        raise _fail(rate)
    apr = (credit.get("pricing") or {}).get("apr")
    apr_text = f"APR: {Decimal(str(apr)):.3f} %." if apr is not None else "APR: not available."
    mapr = rate.data.get("mapr")
    mapr_text = (
        f"MAPR: {Decimal(str(mapr)):.3f} %."
        if mapr is not None
        else ("MAPR: not applicable." if rate.data.get("status") == "not_applicable" else "MAPR: needs review.")
    )
    if rate.data.get("consumer_review"):
        mapr_text += " Review military lending status for each applicant."
    if mapr is not None and rate.data.get("status") == "above":
        mapr_text += " The limit is exceeded."
    if mapr is not None:
        if rate.data.get("basis") == "documented_offer":
            mapr_text += " This is a hypothetical offer using recorded terms and staff-reviewed documents."
        else:
            mapr_text += " The rate uses recorded terms and staff-reviewed documents."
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
        extra={
            "pricing_selection": {"selected": selected, "choices": choices},
            "note": f"{apr_text} {mapr_text} APR, APOR, rate spread and EIR are derived by rules. "
            "They show after you store the pricing.",
        },
    )


@router.get("/applications/{application_id}/credit-requests/{request_id}/pricing")
async def pricing_page(request: Request, application_id: str, request_id: str, _user: UserDep, rate_type: str = ""):
    require_operation(request, "applications.price")
    _overview(request, application_id)
    return _pricing_page(request, application_id, request_id, rate_type=rate_type)


@router.post("/applications/{application_id}/credit-requests/{request_id}/pricing")
async def pricing(request: Request, application_id: str, request_id: str, _user: UserDep):
    posted = _posted(await request.form())
    terms = _values(posted, "v_")
    if terms.get("rate_type") == "fixed":
        terms = {key: value for key, value in terms.items() if key not in RATE_ADJUSTMENT_FIELDS}
    body: dict[str, Any] = {"terms": terms}
    outcome = operate(request, "applications.price", path={"credit_request_id": request_id}, body=body)
    if outcome.ok:
        data = outcome.data
        shown = ", ".join(
            f"{label} {Decimal(str(data[key])):.3f} %"
            for key, label in (("apr", "APR"), ("eir", "EIR"))
            if data.get(key)
        )
        return redirect(
            f"/applications/{application_id}", flash="The pricing was stored." + (f" {shown}." if shown else "")
        )
    return _pricing_page(request, application_id, request_id, posted, outcome)


# ------------------------------------------------------------------------------------------------ valuations


def _valuation_page(request: Request, application_id: str, collateral_id: str, *, posted=None, outcome=None):
    overview = _overview(request, application_id)
    listed = operate(request, "valuations.list", path={"collateral_id": collateral_id})
    if not listed.ok:
        raise _fail(listed)
    evaluators = operate(request, "valuations.evaluators", path={"collateral_id": collateral_id})
    groups = [_group(request, "valuation", "v_", "Result of the valuation", posted=posted)]
    # The order sets the evaluator, and "Rely on this valuation" and the notices set the other two.
    not_a_result = ("evaluator_party_id", "relied_on_for_decision", "copies_delivered")
    groups[0]["fields"] = [item for item in groups[0]["fields"] if item.attribute not in not_a_result]
    for item in groups[0]["fields"]:  # an appraiser records the other kinds on the appraiser desk
        if item.attribute == "valuation_kind":
            item.options = [pair for pair in item.options if pair[0] in DATA_ENTRY_KINDS]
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
        is_final=overview["is_final"],
        valuations=listed.data["items"],
        evaluators=evaluators.data["items"] if evaluators.ok else [],
        data_entry_kinds=DATA_ENTRY_KINDS,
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
