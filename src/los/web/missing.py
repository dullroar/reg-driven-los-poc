"""The text of a missing fact in the words of the screen.

A rule stores a missing fact as `entity:subject:attribute` (specification DT-1). A person must not see that form.
This module puts it into the label of the attribute and a plain name of the subject.
"""

from __future__ import annotations

import re

from los.web.deps import _REQUEST, _once, _resolved, operate

# The subject is an ID, a name that a caller already put in its place, or "a record".
_FACT = re.compile(
    r"(?P<prefix>cannot decide: )?"
    r"\b(?P<entity>application_party|application|party|credit_request|credit_report|credit_decision|collateral_link|"
    r"collateral|pricing_terms|purpose_allocation|valuation|flood_determination|loan|parameter|determination)"
    r":(?P<subject>[^:\n]{1,90}?|[^:\n]*\(a record\))"
    r":(?P<attribute>(?:child|parent):[a-z_]+(?::[a-z0-9_]+(?: \d+)?)?|[a-z][a-z0-9_]*)"
    r"(?P<tail> is not known)?"
)
# The stored rationale of AR-17 lists the IDs of the reports.
_REPORTS = re.compile(r"\bused credit reports ([^.]+)\.")
_ID = re.compile(r"[0-9a-f]{32}")


def _words(code: str) -> str:
    return code.replace("_", " ")


def _label(entity: str, attribute: str) -> str:
    """The label of an attribute in the catalog. A name that the catalog does not hold shows as words."""
    if attribute.startswith(("child:", "parent:")):
        attribute = attribute.split(":", 1)[1]
        text = _words(attribute.replace(":", ", "))
        return text[:1].upper() + text[1:]

    def read(request) -> dict[str, str]:
        outcome = operate(request, "catalog.entity", path={"entity": entity})
        if not outcome.ok:
            return {}
        return {item["attribute"]: item["label"] for item in outcome.data.get("attributes", [])}

    found = _once(("attribute labels", entity), read) if _REQUEST.get(None) else {}
    return found.get(attribute) or _words(attribute).capitalize()


def _subject(entity: str, subject: str) -> str:
    """A plain name of the subject. A row with no name shows the kind of the row."""
    if _ID.fullmatch(subject):
        found = _resolved(f"{entity}:{subject}") if _REQUEST.get(None) else {"found": False}
        return found["text"] if found["found"] else _words(entity)
    return _words(entity) if subject in ("a record", "(a record)") else subject


def _fact(match: re.Match) -> str:
    entity, subject, attribute = match["entity"], match["subject"], match["attribute"]
    if entity == "determination":
        text = f"Not known: the outcome of {subject}"
    elif entity == "parameter":
        text = f"Not known: the parameter {_words(subject)}"
    else:
        text = f"Not known: {_label(entity, attribute)} ({_subject(entity, subject)})"
    return f"cannot decide. {text}" if match["prefix"] else text


def _reports(match: re.Match) -> str:
    count = len(match[1].split(", "))
    return f"used {count} credit report{'' if count == 1 else 's'}."


def facts_in_words(text: str) -> str:
    """Replace each machine reference of a stored text."""
    text = text.replace(
        "setting:lender.d15.request_proceeds_screen:supported_dated_row",
        "a supported dated credit request proceeds screen setting",
    )
    return _REPORTS.sub(_reports, _FACT.sub(_fact, text))
