"""Project the original flood escrow evidence by collateral link and credit request.

An operational override is retained separately. It does not establish whether
federal escrow or its written notice is required.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import Any

from los.rules.ar16_flood import latest_determination_id
from los.rules.determinations import Determination, current
from los.runtime import Runtime
from los.types import UNKNOWN

_NO_FLOOD_COVERAGE = frozenset({"no_structure", "not_in_sfha", "in_sfha_no_nfip", "exempt"})


@dataclass(frozen=True)
class EscrowProjection:
    required: bool | str
    notice_required: bool | str
    notice_conditional: bool | str
    collateral_ids: tuple[str, ...] = ()
    required_collateral_ids: tuple[str, ...] = ()
    conditional_collateral_ids: tuple[str, ...] = ()
    policy_results: tuple[dict[str, Any], ...] = ()
    unknown_notice: bool = False


def escrow_join(values: Iterable[bool | str]) -> bool | str:
    """A known requirement wins. Otherwise any missing answer keeps the result open."""
    missing = False
    for value in values:
        if value is True:
            return True
        if value == UNKNOWN:
            missing = True
    return UNKNOWN if missing else False


def _tri(value: Any) -> bool | str:
    return value if isinstance(value, bool) else UNKNOWN


def current_escrow_forms(rt: Runtime, collateral_id: str, *, strict: bool = False) -> tuple[set[str], set[str] | None]:
    """Eligible buildings and their latest forms. A strict read rejects an unknown date among rivals."""
    structures = rt.conn.execute("SELECT id FROM structure WHERE collateral_id = ? ORDER BY rowid", (collateral_id,))

    def value(entity: str, row_id: str, attribute: str) -> Any:
        fact = rt.store.get(entity, row_id, attribute)
        return None if fact is None or fact.value == UNKNOWN else fact.value

    recorded = [row["id"] for row in structures]
    buildings = {s for s in recorded if value("structure", s, "structure_kind") != "other"}
    forms = rt.conn.execute(
        "SELECT id FROM flood_determination WHERE collateral_id = ? ORDER BY rowid", (collateral_id,)
    )
    by_scope: dict[str | None, list[tuple[str, Any]]] = {}
    for row in forms:
        form = row["id"]
        scope = value("flood_determination", form, "structure_id")
        day = value("flood_determination", form, "determination_date")
        by_scope.setdefault(scope, []).append((form, day))
    latest = set()
    for structure in sorted(buildings) or ([None] if not recorded else []):
        candidates = by_scope.get(structure) or (by_scope.get(None, []) if len(buildings) == 1 else [])
        if strict and len(candidates) > 1 and any(not isinstance(day, date) for _, day in candidates):
            return buildings, None
        if selected := latest_determination_id(candidates):
            latest.add(selected)
    return buildings, latest


def _current_link(rt: Runtime, link_id: str, credit_request_id: str, collateral_id: str) -> EscrowProjection:
    item = current(rt.conn, "AR-16", link_id)
    if item is not None and "local_buildings" in item.details:
        buildings, forms = current_escrow_forms(rt, collateral_id, strict=True)
        scoped = item.details["local_buildings"]
        captured_buildings = {entry["structure_id"] for entry in scoped}
        captured_forms = {entry["determination_id"] for entry in scoped if entry.get("determination_id")}
        if not buildings and item.outcome == "no_structure":
            forms = set()  # An old plot-level form is not evidence of a present building.
        if buildings != captured_buildings or forms is None or forms != captured_forms:
            # A newly attached building or form is not evidence from the older rule run.
            return EscrowProjection(UNKNOWN, UNKNOWN, UNKNOWN, unknown_notice=True)
    return link_escrow(item, credit_request_id, collateral_id)


def link_escrow(item: Determination | None, credit_request_id: str, collateral_id: str) -> EscrowProjection:
    """One link, using only its own structures and policy evidence, not its effective override."""
    if item is None:
        return EscrowProjection(UNKNOWN, UNKNOWN, UNKNOWN, unknown_notice=True)
    details = item.details
    if item.outcome in _NO_FLOOD_COVERAGE and "escrow_notice_required" not in details:
        return EscrowProjection(False, False, False)
    decisions = details.get("escrow_policies") or ()
    policies = tuple(
        {**decision, "credit_request_id": credit_request_id, "collateral_id": collateral_id}
        for decision in decisions
        if isinstance(decision, dict)
    )
    # Older partial and undetermined results can carry a default False. Only a
    # known requirement or a decided scope is authoritative in that data shape.
    required = (
        _tri(details.get("escrow_required"))
        if item.outcome == "designated_loan" or "escrow_notice_required" in details
        else (True if details.get("escrow_required") is True else UNKNOWN)
    )
    notice = True if required is True else _tri(details.get("escrow_notice_required"))
    has_conditional = details.get("escrow_notice_conditional") is True or any(
        decision.get("escrow_required") is False and decision.get("escrow_notice_required") is True
        for decision in policies
    )
    uncertain = notice == UNKNOWN or any(_tri(p.get("escrow_notice_required")) == UNKNOWN for p in policies)
    known_props = (collateral_id,) if notice is True else ()
    required_props = known_props if required is True else ()
    conditional_props = known_props if has_conditional else ()
    conditional = False if required is True or notice is False else (has_conditional if notice is True else UNKNOWN)
    return EscrowProjection(
        required, notice, conditional, known_props, required_props, conditional_props, policies, uncertain
    )


def request_escrow(rt: Runtime, credit_request_id: str) -> EscrowProjection:
    """Join the credit request's current collateral without guessing about an absent determination."""
    links = rt.conn.execute(
        "SELECT id, collateral_id FROM collateral_link WHERE credit_request_id = ? ORDER BY rowid", (credit_request_id,)
    )
    scoped = [_current_link(rt, link["id"], credit_request_id, link["collateral_id"]) for link in links]
    required = escrow_join(result.required for result in scoped)
    notice = escrow_join(result.notice_required for result in scoped)
    conditional = (
        False if required is True or notice is False else escrow_join(result.notice_conditional for result in scoped)
    )
    return EscrowProjection(
        required,
        notice,
        conditional,
        tuple(sorted({i for result in scoped for i in result.collateral_ids})),
        tuple(sorted({i for result in scoped for i in result.required_collateral_ids})),
        tuple(sorted({i for result in scoped for i in result.conditional_collateral_ids})),
        tuple(p for result in scoped for p in result.policy_results),
        any(result.unknown_notice for result in scoped),
    )
