"""Names for a person: a short text for each reference, so that a screen shows no ID.

Screen standard, part 3 (plan `role-pilot`). A reference is `<kind>:<id>`. The operation changes nothing and reads
no monitoring information.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from functools import cache
from typing import Any

from los.deadlines.engine import load_rules
from los.notices.send import load_notices
from los.operations.registry import APPRAISER, Call, operation
from los.operations.spec import _trace_module
from los.reports import regimes

NOT_FOUND = "Not found"
APPLICANT_ROLES = ("borrower", "applicant")
LIEN_WORDS = {1: "first lien", 2: "second lien", 3: "third lien"}
# The kinds that a user with only the role appraiser can ask for. `collateral` and `valuation` need an order too.
DESK_KINDS = ("user", "spec", "collateral", "valuation")


def _row(call: Call, table: str, key: str, value: str) -> Any:
    sql = f'SELECT * FROM "{table}" WHERE "{key}" = ?'  # the two names are constants of this module
    return call.rt.conn.execute(sql, (value,)).fetchone()  # read model


def _facts(call: Call, entity: str, entity_id: str) -> dict[str, Any]:
    return {name: fact.value for name, fact in call.rt.store.current(entity, entity_id).items()}


def _label(call: Call, code_set: str, code: str | None) -> str | None:
    if not code:
        return None
    return next((item.label for item in call.rt.catalog.codes(code_set) if item.code == code), None)


def _party(call: Call, party_id: str) -> str | None:
    if _row(call, "party", "id", party_id) is None:
        return None
    return _facts(call, "party", party_id).get("legal_name") or "Party with no name"


def _user(call: Call, user_id: str) -> str | None:
    row = _row(call, "app_user", "user_id", user_id)
    return row["display_name"] if row else None


def _application(call: Call, application_id: str) -> str | None:
    if _row(call, "application", "id", application_id) is None:
        return None
    facts = _facts(call, "application", application_id)
    party_id = facts.get("notice_recipient_party_id")
    if not party_id:
        links = call.rt.conn.execute(  # read model
            "SELECT id, party_id FROM application_party WHERE application_id = ? ORDER BY rowid", (application_id,)
        ).fetchall()
        party_id = next(
            (x["party_id"] for x in links if _facts(call, "application_party", x["id"]).get("role") in APPLICANT_ROLES),
            None,
        )
    applicant = _facts(call, "party", party_id).get("legal_name") if party_id else None
    parts = [part for part in (facts.get("application_number"), applicant) if part]
    return " ".join(parts) or "Application with no applicant"


def _collateral(call: Call, collateral_id: str) -> str | None:
    if _row(call, "collateral", "id", collateral_id) is None:
        return None
    kind = _facts(call, "collateral", collateral_id).get("collateral_type")
    parts = [_label(call, "CollateralType", kind) or "Collateral"]
    link = _row(call, "collateral_link", "collateral_id", collateral_id)
    position = _facts(call, "collateral_link", link["id"]).get("lien_position") if link else None
    if position:
        parts.append(LIEN_WORDS.get(position, f"lien position {position}"))
    return ", ".join(parts)


def _credit_request(call: Call, request_id: str) -> str | None:
    if _row(call, "credit_request", "id", request_id) is None:
        return None
    facts = _facts(call, "credit_request", request_id)
    parts = [_label(call, "credit_request.product_id", facts.get("product_id")) or "Credit request"]
    if facts.get("requested_amount") is not None:
        parts.append(f"{facts['requested_amount']:,.2f} USD")
    return ", ".join(parts)


def _loan(call: Call, loan_id: str) -> str | None:
    row = _row(call, "loan", "id", loan_id)
    if row is None:
        return None
    return f"Loan: {_credit_request(call, row['credit_request_id']) or 'no credit request'}"


def _valuation(call: Call, valuation_id: str) -> str | None:
    row = _row(call, "valuation", "id", valuation_id)
    if row is None:
        return None
    return f"Valuation: {_collateral(call, row['collateral_id']) or 'no collateral'}"


@cache
def _spec_titles() -> dict[str, str]:
    trace = _trace_module()
    return trace.spec_ids(trace.SPEC.read_text(encoding="utf-8"))


def _short_title(title: str) -> str:
    """The first sentence of a title, with no list of requirement numbers and no review mark."""
    text = re.sub(r"\s*\[[^\]]*\]|\s*\(\d{3}[^)]*\)", "", title)
    # The index cuts a long title. Remove a mark or a part in parentheses that has no end.
    text = re.sub(r"\s*(\[[^\]]*|\([^)]*)$", "", text)
    return re.split(r":\s|\.\s", text)[0].strip(" .:")


def _spec(call: Call, spec_id: str) -> dict[str, str] | None:
    """The name of a requirement and, when a data file gives one, the citation of the regulation."""
    # A deadline rule comes first: one requirement can have a row for each variant ("DL-08 regime b").
    rule = next((item for item in load_rules(call.rt.reference_dir) if item.spec_id == spec_id), None)
    title = _spec_titles().get(spec_id)
    if rule is not None:
        return {"text": rule.title, "citation": rule.cite}
    if title is None:
        return None
    notice = load_notices(call.rt).get(spec_id)
    if notice is not None:
        return {"text": notice["title"], "citation": notice["cite"]}
    regime = next((item for item in regimes.load_regimes(call.rt.reference_dir) if spec_id in item.rules), None)
    return {"text": _short_title(title), "citation": regime.citation if regime else ""}


RESOLVERS: dict[str, Callable[[Call, str], str | None]] = {
    "application": _application,
    "collateral": _collateral,
    "credit_request": _credit_request,
    "loan": _loan,
    "party": _party,
    "user": _user,
    "valuation": _valuation,
}


def _on_the_desk(call: Call, kind: str, value: str) -> bool:
    """True when the appraiser may get this name: a user, a requirement or a thing of an order to the appraiser."""
    if kind not in DESK_KINDS:
        return False
    if kind in ("user", "spec"):
        return True
    if kind == "valuation":
        row = _row(call, "valuation", "id", value)
        orders = [row] if row else []
    else:
        orders = call.rt.conn.execute("SELECT id FROM valuation WHERE collateral_id = ?", (value,)).fetchall()
    party_id = call.user["party_id"]
    return party_id is not None and any(
        _facts(call, "valuation", item["id"]).get("evaluator_party_id") == party_id for item in orders
    )


def resolve_name(call: Call, ref: str) -> dict[str, Any]:
    """The text of one reference. A reference that does not exist, or that the user may not see, is not found."""
    kind, _, value = ref.partition(":")
    answer = {"ref": ref, "text": NOT_FOUND, "citation": "", "found": False}
    if set(call.user["roles"]) == {APPRAISER} and not _on_the_desk(call, kind, value):
        return answer
    if kind == "spec":
        found = _spec(call, value)
        return {**answer, **found, "found": True} if found else answer
    resolver = RESOLVERS.get(kind)
    text = resolver(call, value) if resolver and value else None
    return {**answer, "text": text, "found": True} if text else answer


@operation("names.resolve", "GET", "/names", summary="Give a short text for a person for each reference")
def names_resolve(call: Call) -> dict:
    """Result: `{"items": [{"ref", "text", "citation", "found": bool}]}`, in the order of the query.

    Query `refs`: references with a comma between them. A reference is `<kind>:<id>`, with the kind `application`,
    `collateral`, `credit_request`, `loan`, `party`, `user`, `valuation` or `spec`. `citation` has a value only for
    a `spec` reference that has one. `text` is "Not found" for a thing that does not exist. A user with only the
    role appraiser gets a name only for a thing of the appraiser desk."""
    refs = [ref.strip() for ref in call.query.get("refs", "").split(",") if ref.strip()]
    return {"items": [resolve_name(call, ref) for ref in refs]}
