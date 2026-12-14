"""Record facts for the screens: one transaction, a clear error, and the TRID elements.

Specification Part II sections 0.4 and 3.3, requirements 056 and 059. `record_facts` is the one way for a
service or a screen to write the facts of an entity row. `create_row` makes the key row first.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from typing import Any

from los.db.connection import transaction
from los.db.schema import parent_table
from los.db.views import quote_identifier
from los.errors import FactError
from los.facts import Fact
from los.runtime import Runtime
from los.spec import implements
from los.types import UNKNOWN, new_id
from los.workflow.events import TRID_ELEMENT_EVENT, events_of, record_trid_element

DEFAULT_VERIFICATION = "stated"
WORKFLOW_ACTION_FACTS = frozenset({"action_taken", "action_taken_date"})
APPLICANT_ROLES = {"applicant", "co_applicant", "borrower", "co_borrower"}
PAST_DATES = frozenset({("party", "date_of_birth")})  # (entity, attribute) with a date that is not after today

# (entity, attribute) -> TRID element (Regulation Z 1026.2(a)(3)(ii)). An income figure comes from several attributes.
TRID_SOURCES: dict[tuple[str, str], str] = {
    ("party", "legal_name"): "name",
    ("party", "tax_id"): "ssn",
    ("party", "gross_revenue_prior_fy"): "income",
    ("financial_statement", "income_relied_on"): "income",
    ("income_line", "amount"): "income",
    ("collateral", "address"): "property_address",
    ("valuation", "value"): "estimated_value",
    ("credit_request", "requested_amount"): "loan_amount",
}


def create_row(
    rt: Runtime, entity: str, *, by: str, parents: Mapping[str, str] | None = None, entity_id: str | None = None
) -> str:
    """Insert the key row of an entity and return its ID (a `new_id()` unless `entity_id` is given).

    `parents` maps each parent column of the catalog (for example `application_id`) to a parent row ID.
    """
    if not by:
        raise FactError("Say who made the row (by).")
    try:
        definition = rt.catalog.entity(entity)
    except KeyError:
        raise FactError(f"The entity '{entity}' does not exist.") from None
    given = dict(parents or {})
    missing = [column for column in definition.parents if column not in given]
    extra = [column for column in given if column not in definition.parents]
    if missing or extra:
        raise FactError(f"{entity}: the parent keys are {', '.join(definition.parents) or 'none'}.")
    row_id = entity_id or new_id()
    columns = ["id", *definition.parents, "created_at", "created_by"]
    values = [row_id, *(given[c] for c in definition.parents), rt.clock.now().isoformat(), by]
    marks = ", ".join("?" for _ in columns)
    names = ", ".join(quote_identifier(c) for c in columns)
    try:
        rt.conn.execute(f"INSERT INTO {quote_identifier(entity)} ({names}) VALUES ({marks})", values)
    except Exception as error:  # noqa: BLE001 - a key or foreign-key error becomes a plain FactError
        raise FactError(f"{entity}: cannot make the row: {error}") from None
    return row_id


def application_of(rt: Runtime, entity: str, entity_id: str, *, applicant_only: bool = False) -> list[str]:
    """Return the IDs of the applications that an entity row belongs to, in ID order."""
    found: set[str] = set()
    _walk(rt, entity, entity_id, found, set(), applicant_only)
    return sorted(found)


def _walk(
    rt: Runtime, entity: str, entity_id: str, found: set[str], seen: set[tuple[str, str]], applicant_only: bool
) -> None:
    if (entity, entity_id) in seen:
        return
    seen.add((entity, entity_id))
    if entity == "application":
        found.add(entity_id)
        return
    if entity == "party":
        for row in rt.conn.execute("SELECT id, application_id FROM application_party WHERE party_id = ?", (entity_id,)):
            if applicant_only:
                role = rt.store.get("application_party", row["id"], "role")
                if role is None or role.value not in APPLICANT_ROLES:
                    continue
            found.add(row["application_id"])
        return
    if entity == "collateral":
        for row in rt.conn.execute(
            "SELECT DISTINCT credit_request_id FROM collateral_link WHERE collateral_id = ?", (entity_id,)
        ):
            _walk(rt, "credit_request", row[0], found, seen, applicant_only)
        return
    names = {e.entity for e in rt.catalog.entities()}
    try:
        parents = rt.catalog.entity(entity).parents
    except KeyError:
        raise FactError(f"The entity '{entity}' does not exist.") from None
    for column in parents:
        row = rt.conn.execute(
            f"SELECT {quote_identifier(column)} FROM {quote_identifier(entity)} WHERE id = ?", (entity_id,)
        ).fetchone()
        if row is not None:
            _walk(rt, parent_table(column, names), row[0], found, seen, applicant_only)


@implements("056")
def record_facts(
    rt: Runtime,
    entity: str,
    entity_id: str,
    values: Mapping[str, Any],
    *,
    by: str,
    source: str,
    as_of_date: date | str | None = None,
    verification_status: str = DEFAULT_VERIFICATION,
    supporting_document_id: str | None = None,
    change_reason: str | None = None,
) -> list[Fact]:
    """Store the values in one transaction and return the facts. Nothing is kept when one value is refused.

    A `FactError` names the field (`entity.attribute`) so that a form can show it. When a TRID element is now
    on file, the function records EV-02 for the element (once for each application); the sixth element gives EV-03.
    """
    facts: list[Fact] = []
    if entity == "hvcre_reclassification":
        raise FactError("Use the authorized HVCRE reclassification operation.", spec_ids=("150",))
    if entity == "credit_request" and "primary_purpose_analysis" in values:
        raise FactError("Use the purpose analysis operation to record or confirm the analysis.", spec_ids=("AR-01",))
    if entity == "credit_request" and "hpml_prior_sale_evidence" in values:
        raise FactError("Use the HPML prior sale review operation.", spec_ids=("AR-05",))
    if entity == "credit_request" and {
        "industry_class",
        "commodity_class",
        "business_activity_class",
        "classification_basis",
    }.intersection(values):
        raise FactError("Use the classification operation to record sourced local classifications.", spec_ids=("041",))
    if entity == "application" and not WORKFLOW_ACTION_FACTS.isdisjoint(values):
        raise FactError("Only the application workflow sets the action taken and its date.", spec_ids=("WF-2",))
    with transaction(rt.conn):
        if (
            entity == "valuation"
            and set(values) - {"relied_on_for_decision", "copies_delivered"}
            and rt.store.get("valuation", entity_id, "completed_at") is not None
        ):
            raise FactError("A completed valuation cannot be changed; use the revision operation.")
        for attribute, value in values.items():
            try:
                fact = rt.store.set(
                    entity,
                    entity_id,
                    attribute,
                    value,
                    source=source,
                    collected_by=by,
                    as_of_date=as_of_date,
                    verification_status=verification_status,
                    supporting_document_id=supporting_document_id,
                    change_reason=change_reason,
                )
            except FactError as error:
                raise FactError(error.message, field=f"{entity}.{attribute}", spec_ids=error.spec_ids) from error
            _check_not_in_future(rt, fact)
            facts.append(fact)
        if entity == "income_line" and {"agricultural", "amount", "ownership_share_pct"}.intersection(values):
            _derive_farm_income(rt, entity_id, by)
        for attribute, value in values.items():
            element = TRID_SOURCES.get((entity, attribute))
            if element is None or (isinstance(value, str) and value == UNKNOWN):
                continue
            for application_id in application_of(rt, entity, entity_id, applicant_only=True):
                _record_element_once(rt, application_id, element, by)
        if entity == "application_party" and values.get("role") in APPLICANT_ROLES:
            _record_known_applicant_elements(rt, entity_id, by)
    return facts


def _check_not_in_future(rt: Runtime, fact: Fact) -> None:
    """Refuse a date of birth after the date of the clock. The transaction of the caller removes the fact."""
    if (fact.entity, fact.attribute) not in PAST_DATES or not isinstance(fact.value, date):
        return
    if fact.value > rt.clock.today():
        field = f"{fact.entity}.{fact.attribute}"
        raise FactError(f"{field}: the date cannot be in the future.", field=field)


@implements("AR-14")
def _derive_farm_income(rt: Runtime, line_id: str, by: str) -> None:
    statement = rt.conn.execute("SELECT financial_statement_id FROM income_line WHERE id = ?", (line_id,)).fetchone()[0]
    total = Decimal(0)
    has_income = False
    for row in rt.conn.execute("SELECT id FROM income_line WHERE financial_statement_id = ?", (statement,)):
        facts = {k: v.value for k, v in rt.store.current("income_line", row[0]).items()}
        if facts.get("agricultural") is False:
            continue
        amount, share = facts.get("amount"), facts.get("ownership_share_pct")
        if facts.get("agricultural") is not True or not isinstance(amount, Decimal) or not isinstance(share, Decimal):
            has_income = False
            break
        total += amount * share
        has_income = True
    if has_income or rt.store.get("financial_statement", statement, "gross_cash_farm_income"):
        rt.store.set(
            "financial_statement",
            statement,
            "gross_cash_farm_income",
            total.quantize(Decimal("0.01")) if has_income else UNKNOWN,
            source="system_derived",
            verification_status="derived",
            collected_by=by,
            change_reason="Income lines changed.",
        )


def _record_known_applicant_elements(rt: Runtime, link_id: str, by: str) -> None:
    """A new applicant link can make facts already on file relevant to this application."""
    link = rt.conn.execute("SELECT application_id, party_id FROM application_party WHERE id = ?", (link_id,)).fetchone()
    rows = rt.conn.execute(
        "SELECT 'party', id FROM party WHERE id = ?"
        " UNION ALL SELECT 'financial_statement', id FROM financial_statement WHERE party_id = ?"
        " UNION ALL SELECT 'income_line', i.id FROM income_line i JOIN financial_statement f"
        " ON f.id = i.financial_statement_id WHERE f.party_id = ?",
        (link["party_id"],) * 3,
    )
    for entity, entity_id in rows:
        for (source_entity, attribute), element in TRID_SOURCES.items():
            if source_entity == entity:
                fact = rt.store.get(entity, entity_id, attribute)
                if fact is not None and fact.value != UNKNOWN:
                    _record_element_once(rt, link["application_id"], element, by)


def _record_element_once(rt: Runtime, application_id: str, element: str, by: str) -> None:
    on_file = {e.payload.get("element") for e in events_of(rt, application_id, TRID_ELEMENT_EVENT)}
    if element not in on_file:
        record_trid_element(rt, application_id, element, by=by)


def fact_history(rt: Runtime, entity: str, entity_id: str, attribute: str) -> list[Fact]:
    """Return all versions of one fact, oldest first, for the screens."""
    return rt.store.history(entity, entity_id, attribute)
