"""The reason for each field: why an attribute exists, in the words of the specification.

Specification Part II sections 0.2 and 3, and Part I. The answer is Markdown text; a screen renders it.
"""

from __future__ import annotations

import json

from los.operations.registry import Call, NotFound, operation
from los.operations.spec_text import load_spec_text, requirement_row, section_text

CLASS_WORDS = {
    "M": "Mandated: the text of a regulation requires this data.",
    "E": "Evidence: not mandated itself, but needed to show compliance with a mandated requirement.",
    "D": "Derived: computed from other facts by a rule. It is never keyed in.",
    "O": "Operational: an internal milestone chosen to make a mandated deadline achievable.",
}


def _rules_reading(call: Call, entity: str, attribute: str) -> list[str]:
    """Return the IDs of the rules whose current determinations read the attribute (`facts_read`)."""
    found: set[str] = set()
    # read model
    for row in call.rt.conn.execute("SELECT rule_id, facts_read FROM determination WHERE superseded_at IS NULL"):
        for key in json.loads(row["facts_read"]):
            parts = key.split(":")
            if len(parts) == 3 and parts[0] == entity and parts[2] == attribute:
                found.add(row["rule_id"])
    return sorted(found)


def _citations(call: Call, rule_id: str) -> list[str]:
    """The citations of the current determinations of a rule."""
    found: set[str] = set()
    # read model
    query = "SELECT cites FROM determination WHERE superseded_at IS NULL AND rule_id = ?"
    for row in call.rt.conn.execute(query, (rule_id,)):
        found.update(json.loads(row["cites"]))
    return sorted(found)


def _part_two_lines(spec_text: str, spec_section: str, attribute: str) -> list[str]:
    """Return the table rows of Part II section 3 that name the attribute (in its own sub-section when known)."""
    text = section_text(spec_text, f"#### {spec_section} ") if spec_section else ""
    if not text:
        text = section_text(spec_text, "### 3. ")
    needle = f"`{attribute}`"
    lines = []
    for line in text.splitlines():
        if line.startswith("|") and needle in line.strip("|").split("|")[0]:
            lines.append(line.strip())
    return lines


@operation("why.attribute", "GET", "/why/{entity}/{attribute}", summary="Say why a field exists")
def why_attribute(call: Call) -> dict:
    """Result: `{"entity", "attribute", "label", "help", "obligation_class", "class_text",
    "requirements": [{"id", "capability", "regimes", "required_by"}], "specification_rows": [text],
    "rules": [rule ID], "markdown": text}`. 404 when the entity or the attribute does not exist."""
    entity, name = call.path["entity"], call.path["attribute"]
    try:
        attr = call.rt.catalog.attribute(entity, name)
    except KeyError:
        raise NotFound(f"there is no attribute {entity}.{name}") from None
    spec_text = load_spec_text()
    requirements = [row for req_id in attr.spec_ids if (row := requirement_row(spec_text, req_id)) is not None]
    rows = _part_two_lines(spec_text, attr.spec_section, name)
    rules = _rules_reading(call, entity, name)
    class_text = CLASS_WORDS[attr.obligation_class]

    parts = [
        f"## {attr.label} (`{entity}.{name}`)",
        "",
        attr.help,
        "",
        f"**Class {attr.obligation_class}.** {class_text}",
    ]
    if requirements:
        parts += ["", "### Requirements (Part I)", ""]
        parts += [
            f"- **{row['id']}**: {row['capability']} (regimes: {row['regimes']}; needed: {row['required_by']})"
            for row in requirements
        ]
    if rows:
        parts += ["", "### Data definition (Part II, section 3)", "", *rows]
    if rules:
        parts += ["", "### Rules that read this fact", ""] + [f"- {rule}" for rule in rules]
    return {
        "entity": entity,
        "attribute": name,
        "label": attr.label,
        "help": attr.help,
        "obligation_class": attr.obligation_class,
        "class_text": class_text,
        "requirements": requirements,
        "specification_rows": rows,
        "rules": rules,
        "rule_citations": [{"rule_id": rule, "citations": _citations(call, rule)} for rule in rules],
        "markdown": "\n".join(parts),
    }
