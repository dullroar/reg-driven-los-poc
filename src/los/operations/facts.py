"""Fact operations: read the facts of one entity row, record facts with their source, read the history.

Specification Part II sections 0.4 and 3.3. The rules of the fact pattern are in `los.facts` and
`los.services.facts`; an operation here only reads the call and calls them.
"""

from __future__ import annotations

from typing import Any

from los import monitoring
from los.db.connection import transaction
from los.errors import FactError
from los.facts import Fact
from los.operations.applications import decode_values
from los.operations.registry import REGISTRY, Call, NotFound, operation
from los.services import facts as fact_service
from los.services import pricing

_PROVENANCE = (
    "source",
    "as_of_date",
    "verification_status",
    "collected_by",
    "collected_at",
    "supporting_document_id",
    "changed_by",
    "change_reason",
    "superseded_at",
)


def _target(call: Call, *, reading: bool = False) -> tuple[str, str]:
    """Return `(entity, entity_id)`. 404 for an unknown entity, a restricted entity or an absent row."""
    entity, entity_id = call.path["entity"], call.path["entity_id"]
    try:
        definition = call.rt.catalog.entity(entity)
    except KeyError:
        raise NotFound(f"there is no entity {entity}") from None
    if definition.restricted:
        if reading:
            monitoring.log_refused_read(
                call.rt,
                row_id=entity_id,
                by=call.user["user_id"],
                user_roles=call.user["roles"],
                reason="Generic fact read.",
            )
        raise NotFound(f"there is no entity {entity}")  # restricted data has no facts here
    if (
        reading
        and entity == "credit_enhancement"
        and not set(REGISTRY["guarantees.list"].roles).intersection(call.user["roles"])
    ):
        raise NotFound(f"there is no entity {entity}")
    scoped_read = {
        "mortgage_originator_involvement": "originators.involvements",
        "loan_officer_originator_profile": "originators.profiles",
        "hvcre_reclassification": "hvcre.reclassifications",
        "credit_risk_assessment": "risk_assessments.list",
    }.get(entity)
    if reading and scoped_read and not set(REGISTRY[scoped_read].roles).intersection(call.user["roles"]):
        raise NotFound(f"there is no entity {entity}")
    row = call.rt.conn.execute(f'SELECT 1 FROM "{entity}" WHERE id = ?', (entity_id,)).fetchone()  # read model
    if row is None:
        raise NotFound(f"there is no {entity} {entity_id}")
    return entity, entity_id


MASK = "*****"


def _masked(value: Any) -> str:
    """The last four characters of a tax ID. The catalog says that each display masks it."""
    text = str(value)
    return MASK + text[-4:] if len(text) > 4 else MASK


def _shape(fact: Fact) -> dict[str, Any]:
    value = _masked(fact.value) if fact.attribute == "tax_id" and fact.value else fact.value
    shaped: dict[str, Any] = {"attribute": fact.attribute, "value": value, "fact_id": fact.fact_id}
    shaped.update({key: getattr(fact, key) for key in _PROVENANCE})
    return shaped


@operation(
    "facts.get", "GET", "/entities/{entity}/{entity_id}/facts", summary="Get the current facts of one entity row"
)
def get_facts(call: Call) -> dict:
    """Result: `{"entity", "entity_id", "facts": {attribute: {"attribute", "value" (text), "fact_id", "source",
    "as_of_date", "verification_status", "collected_by", "collected_at", "supporting_document_id", "changed_by",
    "change_reason", "superseded_at"}}}`. 404 for an unknown or restricted entity."""
    entity, entity_id = _target(call, reading=True)
    current = call.rt.store.current(entity, entity_id)
    return {"entity": entity, "entity_id": entity_id, "facts": {name: _shape(fact) for name, fact in current.items()}}


@operation(
    "facts.record",
    "POST",
    "/entities/{entity}/{entity_id}/facts",
    summary="Record facts of one entity row with their source",
    roles=("loan_officer", "customer_service_rep", "underwriter", "compliance"),
    body={
        "values": "Object",
        "source": "Code",
        "as_of_date": "Date?",
        "verification_status": "Code?",
        "supporting_document_id": "Id?",
        "change_reason": "Text?",
    },
)
def record_facts(call: Call) -> dict:
    """Result: `{"ok": true, "facts": {attribute: <fact as in facts.get>}}` for the values that were sent.

    For a complete zero-peer `application.territory_review`, record `similar_credit_search` with `complete`, `basis`,
    `lender_policy_reference`, `lender_policy_date`, and an empty `peers` object with its application document. A
    different compliance reviewer records a new version preserving that search and adds `zero_peer_signoff` with
    `search_fact_id`, `reviewed_by`, and `reviewed_at`, linked to a separate application document. The records
    document the attestations; they do not verify document contents.

    `values` maps an attribute to text. An empty text means no change. So does the masked form of a tax ID.
    Use `underwriting.record_narrative` for the application credit narrative. 422 `invalid_fact` (nothing written)
    for a value that does not decode, an unknown attribute, a derived attribute (class D), a write to the
    credit narrative, or a changed value with no `change_reason`. 404 for an unknown or restricted entity.
    """
    entity, entity_id = _target(call)
    if entity in {
        "disbursement",
        "loan",
        "credit_decision",
        "credit_enhancement",
        "credit_risk_assessment",
        "mortgage_originator_involvement",
        "loan_officer_originator_profile",
    }:
        raise FactError(f"Use the dedicated operation for {entity}.", spec_ids=("IC-2",))
    body = call.body
    if entity == "pricing_terms" and {"apr_schedule", "calculation_evidence"}.intersection(body["values"]):
        raise FactError("Use the pricing operation to record the APR schedule.")
    if (
        entity == "pricing_terms"
        and {"note_rate", "rate_type"}.intersection(body["values"])
        and any(
            call.rt.store.get("pricing_terms", entity_id, name) is not None
            for name in ("apr_schedule", "calculation_evidence")
        )
    ):
        raise FactError("Use the pricing operation to change the rate with calculation evidence.")
    if entity in {"originating_institution", "originating_office"}:
        raise FactError("Organization reference data cannot be changed through generic facts.")
    if entity == "application" and {"originating_institution_id", "originating_office_id"}.intersection(body["values"]):
        raise FactError("Use the organization assignment operation.")
    if entity == "application" and "credit_narrative" in body["values"]:
        raise FactError("Use the credit narrative operation to write the narrative.", spec_ids=("042",))
    if entity == "valuation" and {"value", "valuation_kind", "completed_at", "evaluator_party_id"}.intersection(
        body["values"]
    ):
        raise FactError("The valuation operations set the result and the evaluator.", spec_ids=("IC-2",))
    if entity == "fee" and {"fee_type", "imposed_at"}.intersection(body["values"]):
        raise FactError("The fee operation sets the fee type and imposition time.", spec_ids=("G-01",))
    values = {k: v for k, v in body["values"].items() if not (k == "tax_id" and str(v).startswith(MASK))}
    decoded = decode_values(call, entity, values, text_only=True)
    options = {key: body[key] for key in ("as_of_date", "verification_status", "supporting_document_id") if key in body}
    with transaction(call.rt.conn):
        facts = fact_service.record_facts(
            call.rt,
            entity,
            entity_id,
            decoded,
            by=call.user["user_id"],
            source=body["source"],
            change_reason=body.get("change_reason"),
            **options,
        )
        if entity == "fee" and {"amount", "paid_to_category", "paid_by", "finance_charge_evidence"}.intersection(
            decoded
        ):
            pricing.derive_fee_flags(call.rt, entity_id, by=call.user["user_id"])
            parent = call.rt.conn.execute("SELECT credit_request_id FROM fee WHERE id = ?", (entity_id,)).fetchone()
            pricing.check_dated_fee_inventory(call.rt, parent[0])
            pricing.derive_pricing(call.rt, parent[0], by=call.user["user_id"])
    return {"ok": True, "facts": {fact.attribute: _shape(fact) for fact in facts}}


@operation(
    "facts.history",
    "GET",
    "/entities/{entity}/{entity_id}/facts/{attribute}/history",
    summary="Get each version of one fact, oldest first",
)
def get_history(call: Call) -> dict:
    """Result: `{"items": [<fact as in facts.get>]}`, oldest first. 404 for an unknown attribute or entity."""
    entity, entity_id = _target(call, reading=True)
    try:
        call.rt.catalog.attribute(entity, call.path["attribute"])
    except KeyError:
        raise NotFound(f"there is no attribute {entity}.{call.path['attribute']}") from None
    versions = fact_service.fact_history(call.rt, entity, entity_id, call.path["attribute"])
    return {"items": [_shape(fact) for fact in versions]}
