"""Build the fields of a form from the answer of `catalog.entity` and `facts.get`.

A field is on the form because a row of the specification puts it there (Part II section 0.2).
This module reads data only. It does not decode a value: the operation `facts.record` does.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from los.operations.local_time import local_field

# The sources that a person may choose. `system_derived` is only for rules.
SOURCE_CHOICES = [
    ("applicant_stated", "Stated by the applicant"),
    ("document", "From a document"),
    ("third_party", "From a third party"),
    ("staff_observed", "Observed by staff"),
]
VERIFICATION_CHOICES = [
    ("stated", "Stated"),
    ("documented", "Documented"),
    ("verified_third_party", "Verified by a third party"),
    ("waived_by_policy", "Waived by policy"),
    ("failed", "Failed"),
]
CLASS_NAMES = {"M": "Legal requirement", "E": "Election", "D": "Derived", "O": "Internal"}
# The technical start of a message: `entity.attribute:` and the name of a type.
_PREFIX = re.compile(r"^(?:[a-z_]+\.[a-z_0-9]+(?: has a value:|:)?\s*)+")
_TYPE = re.compile(
    r"^(?:Id|Code|Money|Rate|Ratio|Int|Year|Decimal|Date|Timestamp|Tri|Bool|Text|Record|Object|List):\s*"
)
_BAD_VALUE = re.compile(
    r"is not (?:a (?:finite )?number|a date|valid$|Y, N or Unknown|true or false)|^expected|is not allowed"
)
_CHOICE_KINDS = ("select", "tri", "bool")
TRI_CHOICES = [("Y", "Yes"), ("N", "No"), ("Unknown", "Unknown")]
BOOL_CHOICES = [("true", "Yes"), ("false", "No")]
_STEPS = {"Money": "0.01", "Rate": "0.001", "Ratio": "0.0001", "Int": "1", "Year": "1", "Decimal": "any"}
PROVENANCE_FIELDS = ("source", "as_of_date", "verification_status", "supporting_document_id", "change_reason")


@dataclass
class Field:
    """One field of a form."""

    attribute: str
    label: str
    help: str
    type: str
    kind: str  # text, number, date, tri, bool, select, json
    obligation_class: str
    class_name: str
    spec_ids: list[str]
    editable: bool
    value: str = ""
    options: list[tuple[str, str]] = field(default_factory=list)
    step: str | None = None
    provenance: dict[str, Any] | None = None
    error: str | None = None
    group: str = "later"  # first, later or system


def coverage_choices(entity: str, fields: list[Field]) -> None:
    """Use the policy types defined by the catalog, retaining other stored values."""
    if entity != "insurance_policy":
        return
    for item in fields:
        if item.attribute == "coverage_type":
            item.kind = "select"
            item.options = [("flood", "Flood"), ("hazard", "Hazard")]
            if item.value and item.value not in {code for code, _ in item.options}:
                item.options.append((item.value, item.value.replace("_", " ")))


def split_fields(fields: list[Field]) -> tuple[list[Field], list[Field]]:
    """The fields that a form shows at once, and the fields of the part "More fields". A `system` field is in
    neither. A form with no `first` field shows each field at once: the catalog does not group that entity."""
    shown = [item for item in fields if item.group != "system"]
    first = [item for item in shown if item.group == "first"]
    if not first:
        return shown, []
    return first, [item for item in shown if item.group != "first"]


def opens(fields: list[Field]) -> bool:
    """The part "More fields" is open when one of its fields has a value or an error."""
    return any(item.value != "" or item.error for item in fields)


def input_kind(type_name: str) -> str:
    """The kind of input for a type of the catalog."""
    if type_name in _STEPS:
        return "number"
    return {"Date": "date", "Tri": "tri", "Bool": "bool", "Code": "select", "Record": "json"}.get(type_name, "text")


def fields_for(
    entity_description: dict[str, Any], current_facts: dict[str, Any], only: list[str] | None = None
) -> list[Field]:
    """Make the fields. `entity_description` is the result of `catalog.entity`; `current_facts` is the result of
    `facts.get` (or its `facts` map). `only` keeps the named attributes, in the order of the catalog."""
    facts = current_facts.get("facts", current_facts) if isinstance(current_facts, dict) else {}
    fields: list[Field] = []
    for attr in entity_description.get("attributes", []):
        name = attr["attribute"]
        if only is not None and name not in only:
            continue
        type_name = attr["type"]
        kind = input_kind(type_name)
        fact = facts.get(name)
        options: list[tuple[str, str]] = []
        if kind == "select":
            options = [(code["code"], code["label"]) for code in attr.get("codes", [])]
        elif kind == "tri":
            options = list(TRI_CHOICES)
        elif kind == "bool":
            options = list(BOOL_CHOICES)
        fields.append(
            Field(
                attribute=name,
                label=attr["label"],
                help=attr.get("help", ""),
                type=type_name,
                kind=kind,
                obligation_class=attr["obligation_class"],
                class_name=CLASS_NAMES.get(attr["obligation_class"], attr["obligation_class"]),
                spec_ids=list(attr.get("spec_ids", [])),
                editable=attr["obligation_class"] != "D"
                and not (entity_description.get("entity") == "application" and name == "credit_narrative"),
                value=(local_field(fact["value"]) or fact["value"])
                if fact and fact.get("value") is not None and type_name == "Timestamp"
                else fact["value"]
                if fact and fact.get("value") is not None
                else "",
                options=options,
                step=_STEPS.get(type_name),
                provenance=fact,
                group=attr.get("group", "later"),
            )
        )
    return fields


def form_values(form: Any) -> dict[str, str]:
    """Take the posted fields as text. Posted names are `v_<attribute>`. An empty field means no change."""
    values: dict[str, str] = {}
    for key, text in form.items():
        if key.startswith("v_") and isinstance(text, str):
            values[key[2:]] = text.strip()
    return values


def with_errors(fields: list[Field], messages: dict[str, str], posted: dict[str, str]) -> list[Field]:
    """Show the posted text again, and put each message at its field. A message with no field name in
    `messages` is found by the text `entity.attribute:` that the operation puts at its start."""
    for item in fields:
        if item.attribute in posted and posted[item.attribute] != "":
            item.value = posted[item.attribute]
        if item.attribute in messages:
            item.error = messages[item.attribute]
    return fields


def plain_message(label: str, kind: str, raw: str) -> str:
    """One message of a field in the words of the screen: the label, then what to do (screen standard, part 4)."""
    if raw.startswith(f"{label}: "):
        return raw
    detail = _TYPE.sub("", _PREFIX.sub("", raw))
    act = "select" if kind in _CHOICE_KINDS else "enter"
    if detail == "this field is required" or "''" in detail:
        detail = f"{act} a value."
    elif "is not a code" in detail or (kind in _CHOICE_KINDS and _BAD_VALUE.search(detail)):
        detail = "select a value from the list."
    elif "more than 2 decimal places" in detail:
        detail = "enter an amount with 2 decimals or fewer."
    elif _BAD_VALUE.search(detail):
        what = {"number": "a number", "date": "a date"}.get(kind, "a valid value")
        detail = f"enter {what}."
    return f"{label}: {detail}"


def message_fields(fields: list[Field], entity: str, message: str, given: dict[str, str]) -> dict[str, str]:
    """Return the field messages. When `error.fields` is empty, find the attribute in the message (`entity.attr:`).
    A message of a field of `fields` names the field by its label."""
    known = {item.attribute: item for item in fields}
    if given:
        found = {key.removeprefix(f"{entity}."): text for key, text in given.items()}
    else:
        found = {}
        for item in fields:
            for prefix in (f"{entity}.{item.attribute}:", f"{entity}.{item.attribute} has a value:"):
                if prefix in message:
                    found[item.attribute] = message.split(prefix, 1)[1].strip()
    return {
        key: plain_message(known[key].label, known[key].kind, text) if key in known else text
        for key, text in found.items()
    }
