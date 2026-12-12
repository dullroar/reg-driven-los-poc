"""Facts of one entity row: show, edit, history, and the page that says why a field exists.

The functions that put a stored value into the words of the screen are here too. The report and administration
screens use them.
"""

from __future__ import annotations

import json
import re
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from los.operations.local_time import local_instant
from los.web.deps import UserDep, error_context, operate, redirect, render, require_operation
from los.web.forms import (
    SOURCE_CHOICES,
    VERIFICATION_CHOICES,
    coverage_choices,
    fields_for,
    form_values,
    message_fields,
    opens,
    split_fields,
    with_errors,
)
from los.web.markdown import to_html
from los.web.routes.applications import _known_names, plain, words
from los.web.routes.compliance import _value

router = APIRouter()

SOURCE_WORDS = dict(SOURCE_CHOICES) | {"system_derived": "Derived by the system"}
VERIFICATION_WORDS = dict(VERIFICATION_CHOICES)
# The entity in words, where "underscore to space" does not say what the row is.
ENTITY_WORDS = {
    "application_party": "Party on an application",
    "collateral_link": "Collateral of a credit request",
    "purpose_allocation": "Use of the loan money",
}
# The rows that `facts.record` refuses: each one has its own operations.
OWN_OPERATIONS = ("disbursement", "loan", "credit_decision")
RESPA_EVIDENCE_FIELDS = frozenset(("respa_lender_basis", "respa_property_basis", "respa_transaction_basis"))
# Words of a parameter name that "underscore to space" does not write correctly.
PARAMETER_WORDS = {
    "apor": "APOR",
    "b": "B",
    "ecoa": "ECOA",
    "eir": "EIR",
    "fca": "FCA",
    "hmda": "HMDA",
    "hpml": "HPML",
    "hvcre": "HVCRE",
    "lei": "LEI",
    "pct": "percent",
    "reg": "Regulation",
    "trid": "TRID",
    "ybs": "YBS",
}
PARAMETER_LABELS = {"review_request_days": "Days to ask for a credit review"}
# A label of the catalog with a word that the glossary does not permit.
LABEL_TERMS = (("standard results", "standard outcomes"),)
_TOKEN = re.compile(r"[A-Za-z0-9_]+(?:-[A-Za-z0-9_]+)*")


# ------------------------------------------------------------------------------------- stored values in words


def say(text: Any, known: dict[str, str] | None = None) -> str:
    """Stored text in the words of the screen: a name for each ID, words for each code.

    One pass over the text finds the IDs. This is much faster than `plain` with a large map of names.
    """
    out = str(text or "")
    if known:
        # An ID of a record has a digit or a hyphen. A plain word (the user "system") stays.
        out = _TOKEN.sub(
            lambda m: known.get(m.group(0), m.group(0)) if "-" in m.group(0) or len(m.group(0)) > 20 else m.group(0),
            out,
        )
    out = plain(out)
    for old, new in LABEL_TERMS:
        out = out.replace(old, new)
    return out


def entity_words(entity: str) -> str:
    return ENTITY_WORDS.get(entity) or words(entity)


def parameter_label(name: str) -> str:
    if name in PARAMETER_LABELS:
        return PARAMETER_LABELS[name]
    text = " ".join(PARAMETER_WORDS.get(part, part) for part in name.replace(".", "_").split("_"))
    return say(text[:1].upper() + text[1:])


def records(request: Request) -> dict:
    """Read one time for a request: `names` (the name of each record of each application, and of each user),
    `final` (for each record of an application: true when each of its applications has a final status) and
    `applications` (for each record: the IDs of its applications)."""
    found = getattr(request.state, "records", None)
    if found is not None:
        return found
    users = operate(request, "users.list")
    names = {item["user_id"]: item["display_name"] for item in users.data["items"]} if users.ok else {}
    names["system"] = "The system"
    final: dict[str, bool] = {}
    applications: dict[str, list[str]] = {}
    listed = operate(request, "applications.list")
    for item in listed.data["items"] if listed.ok else []:
        outcome = operate(request, "applications.get", path={"application_id": item["application_id"]})
        if not outcome.ok:
            continue
        known = _known_names(request, outcome.data)
        ids = set(known)
        for credit_request in outcome.data["credit_requests"]:
            ids.update(row["purpose_allocation_id"] for row in credit_request["purposes"])
            if credit_request.get("pricing"):
                ids.add(credit_request["pricing"]["pricing_terms_id"])
        names.update(known)
        for record_id in ids:
            final[record_id] = final.get(record_id, True) and outcome.data["is_final"]
            applications.setdefault(record_id, []).append(item["application_id"])
        applications[item["application_id"]] = [item["application_id"]]
    found = request.state.records = {"names": names, "final": final, "applications": applications}
    return found


def record_name(request: Request, record_id: str | None, *kinds: str) -> str:
    """The name of one record. `kinds` are the kinds of `names.resolve` to try for an ID that no application holds."""
    if not record_id:
        return "Not recorded"
    known = records(request)["names"]
    if record_id in known:
        return known[record_id]
    for kind in kinds:
        outcome = operate(request, "names.resolve", query={"refs": f"{kind}:{record_id}"})
        if outcome.ok and outcome.data["items"][0]["found"]:
            return outcome.data["items"][0]["text"]
    return "A record"


def structured(value: Any, known: dict[str, str]) -> str:
    """A record or a list as words. It shows names for IDs and "Yes" or "No" for a true or false value."""
    if value is None or value == "" or value == [] or value == {}:
        return "Not recorded"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, dict):
        return "; ".join(
            f"{known.get(key) or say(words(key), known)}: {structured(item, known)}" for key, item in value.items()
        )
    if isinstance(value, list | tuple):
        return ", ".join(structured(item, known) for item in value)
    text = str(value)
    if text in known:
        return known[text]
    # One code alone (a value of a record) shows as words.
    if "_" in text and " " not in text:
        return say(words(text), known)
    return say(text, known)


def _decoded(value: Any) -> Any:
    """The stored text of a record, a list or a quoted value as a value."""
    if isinstance(value, str) and value[:1] in ("{", "[", '"'):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def shown(value: Any, attribute: dict, known: dict[str, str]) -> str:
    """The value of a fact in the form of its type (screen standard, part 3)."""
    value = _decoded(value)
    if value is None or value == "":
        return "Not recorded"
    name = attribute.get("attribute")
    if name in {"atr_evidence", "atr_scope_evidence", "dti_evidence"} and isinstance(value, dict):
        if name == "dti_evidence":
            return "See the decision page for the reviewed income, payments, and debts."
        if name == "atr_scope_evidence":
            return say(value.get("rationale"), known) or "Scope review recorded."
        conclusion = {
            "can_repay": "The Credit Analyst found that the consumer can repay.",
            "cannot_repay": "The Credit Analyst found an ability-to-repay concern.",
        }.get(value.get("conclusion"), "The Credit Analyst recorded a review.")
        return " ".join(filter(None, (conclusion, say(value.get("rationale"), known))))
    if name in RESPA_EVIDENCE_FIELDS and isinstance(value, dict):
        # The lineage table already shows the credit request, staff member,
        # document and exact read versions. Give the material attestation in
        # words without repeating the technical IDs and index of versions.
        technical = {"request_id", "application_id", "attested_by", "document_id", "scope_snapshot"}
        return structured({key: item for key, item in value.items() if key not in technical}, known)
    if isinstance(value, dict | list | tuple | bool):
        return structured(value, known)
    if attribute.get("type") == "Id" or str(value) in known:
        return known.get(str(value), "A record")
    if str(value) == "Unknown":
        return "Not known"
    if attribute.get("type") in ("Code", "Money", "Rate", "Bool", "Tri", "Timestamp"):
        return say(_value(value, attribute, {}), known)
    return say(value, known)


def requirement(spec_id: str) -> dict:
    """A link text for a requirement ID. A number shows as "Requirement 171"; another ID shows its name."""
    return {"id": spec_id, "number": spec_id.isdigit()}


# ------------------------------------------------------------------------------------------------ pages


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


def _title(request: Request, entity: str, entity_id: str) -> str:
    name = record_name(request, entity_id, entity)
    kind = entity_words(entity)
    return kind if name == "A record" else f"{kind}: {name}"


@router.get("/e/{entity}/{entity_id}")
async def show(request: Request, entity: str, entity_id: str, _user: UserDep):
    description, facts = _load(request, entity, entity_id)
    known = records(request)["names"]
    attributes = {item["attribute"]: item for item in description["attributes"]}
    rows = []
    for item in fields_for(description, facts):
        fact = item.provenance
        rows.append(
            {
                "attribute": item.attribute,
                "label": say(item.label),
                "obligation_class": item.obligation_class,
                "requirements": [requirement(spec_id) for spec_id in item.spec_ids],
                "value": shown(item.value if fact else None, attributes[item.attribute], known),
                # The stored text of an amount, for a program that reads the page. A person reads `value`.
                "stored": item.value if fact and item.type == "Money" else "",
                "source": SOURCE_WORDS.get(fact["source"], words(fact["source"])) if fact else "",
                "as_of": fact.get("as_of_date") if fact else "",
                "verification": _verification(fact.get("verification_status")) if fact else "",
                "collected_by": shown(fact.get("collected_by"), {}, known) if fact else "",
            }
        )
    return render(
        request,
        "facts/show.html",
        # Not `entity` and `fields`: `render` reads those two as the fields of a form.
        kind=entity,
        entity_id=entity_id,
        title=_title(request, entity, entity_id),
        rows=rows,
        act=entity not in OWN_OPERATIONS and not records(request)["final"].get(entity_id, False),
        closed=records(request)["final"].get(entity_id, False),
    )


def _verification(code: str | None) -> str:
    return VERIFICATION_WORDS.get(code, words(code)) if code else ""


def _edit_page(request, entity, entity_id, description, facts, posted, *, outcome=None):
    fields = [field for field in fields_for(description, facts) if field.attribute not in RESPA_EVIDENCE_FIELDS]
    error = None
    status = 200
    if outcome is not None:
        error = error_context(outcome)
        status = outcome.status
        messages = message_fields(fields, entity, error["message"], error["fields"])
        fields = with_errors(fields, messages, posted.get("values", {}))
        # Field messages show at their field; keep only the rest in the general block.
        error["fields"] = {}
    coverage_choices(entity, fields)
    first, later = split_fields(fields)
    return render(
        request,
        "forms/edit.html",
        status_code=status,
        error=error,
        entity=entity,
        entity_id=entity_id,
        title=_title(request, entity, entity_id),
        fields=fields,
        first=first,
        later=later,
        more_open=opens(later),
        posted=posted,
        sources=SOURCE_CHOICES,
        verifications=VERIFICATION_CHOICES,
    )


@router.get("/e/{entity}/{entity_id}/edit")
async def edit(request: Request, entity: str, entity_id: str, _user: UserDep):
    require_operation(request, "facts.record")
    description, facts = _load(request, entity, entity_id)
    return _edit_page(request, entity, entity_id, description, facts, {"source": "applicant_stated"})


@router.post("/e/{entity}/{entity_id}/edit")
async def save(request: Request, entity: str, entity_id: str, _user: UserDep):
    description, facts = _load(request, entity, entity_id)
    form = await request.form()
    values = form_values(form)
    current = facts.get("facts", facts)
    for attribute in description.get("attributes", []):
        key = attribute["attribute"]
        if attribute.get("type") != "Timestamp" or key not in values:
            continue
        prior = current.get(key) or {}
        old_value = prior.get("value") if isinstance(prior, dict) else None
        new_instant, old_instant = local_instant(values[key]), local_instant(old_value)
        if new_instant is not None and old_instant is not None and new_instant.isoformat() == old_instant.isoformat():
            values[key] = old_value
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
    known = records(request)["names"]
    described = next((a for a in description["attributes"] if a["attribute"] == attribute), {})
    items = [
        {
            "value": shown(item["value"], described, known),
            "source": SOURCE_WORDS.get(item["source"], words(item["source"])),
            "as_of": item.get("as_of_date"),
            "collected_at": item.get("collected_at"),
            "by": shown(item.get("changed_by") or item.get("collected_by"), {}, known),
            "reason": say(item.get("change_reason"), known),
            "superseded_at": item.get("superseded_at"),
        }
        for item in outcome.data["items"]
    ]
    return render(
        request,
        "facts/history.html",
        kind=entity,
        entity_id=entity_id,
        attribute=attribute,
        title=_title(request, entity, entity_id),
        label=say(described.get("label") or words(attribute)),
        items=items,
    )


def _why_text(data: dict) -> str:
    """The Markdown of the reason with no technical name: a sentence for each row of the specification table."""
    text = data["markdown"].replace(f" (`{data['entity']}.{data['attribute']}`)", "")
    for row in data["specification_rows"]:
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        meaning = say(cells[2].replace("`", "")).rstrip(".") if len(cells) > 2 else data["help"].rstrip(".")
        text = text.replace(row, f"{say(data['label'])}: {meaning}.")
    return text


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
        label=say(data["label"]),
        kind_words=entity_words(entity),
        obligation_class=data["obligation_class"],
        requirements=[requirement(item["id"]) for item in data["requirements"]],
        body_html=to_html(_why_text(data)),
        rule_citations=data["rule_citations"],
    )
