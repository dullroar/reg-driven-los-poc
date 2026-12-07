"""Build the fields of a form from the answer of `catalog.entity` and `facts.get`.

A field is on the form because a row of the specification puts it there (Part II section 0.2).
This module reads data only. It does not decode a value: the operation `facts.record` does.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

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
CLASS_NAMES = {"M": "Mandated", "E": "Evidence", "D": "Derived", "O": "Operational"}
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
                editable=attr["obligation_class"] != "D",
                value=fact["value"] if fact and fact.get("value") is not None else "",
                options=options,
                step=_STEPS.get(type_name),
                provenance=fact,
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


def message_fields(fields: list[Field], entity: str, message: str, given: dict[str, str]) -> dict[str, str]:
    """Return the field messages. When `error.fields` is empty, find the attribute in the message (`entity.attr:`)."""
    if given:
        return {key.removeprefix(f"{entity}."): text for key, text in given.items()}
    found: dict[str, str] = {}
    for item in fields:
        prefix = f"{entity}.{item.attribute}:"
        if prefix in message:
            found[item.attribute] = message.split(prefix, 1)[1].strip()
    return found
