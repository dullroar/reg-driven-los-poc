"""Persistent building- and request-scoped flood duty occurrences."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from los.deadlines.ended_duties import closing_duty_ended, lifecycle
from los.rules.determinations import current, effective_outcome
from los.runtime import Runtime
from los.workflow.events import Event, events_of, record_event, register_event_type

OPENED = "flood_duty_opened"
ASSESSED = "flood_duties_assessed"
REGISTRY_ACTOR = "flood-duty-registry"
register_event_type(OPENED, "A request and building flood duty opened")
register_event_type(ASSESSED, "The current request and building flood duties were assessed")
RULES = ("DL-26", "DL-27", "DL-28")


@dataclass(frozen=True)
class FloodDuty:
    trigger: Event
    rule_id: str
    request_id: str
    building_id: str
    epoch_id: int | None


def _value(rt: Runtime, entity: str, entity_id: str, attribute: str):
    fact = rt.store.get(entity, entity_id, attribute)
    return fact.value if fact else None


def building_scopes(rt: Runtime, application_id: str) -> dict[tuple[str, str], dict]:
    """Find physical buildings of each request, deduplicating aliases within that request."""
    scopes: dict[tuple[str, str], dict] = {}
    rows = rt.conn.execute(
        "SELECT l.id AS link_id, l.credit_request_id, l.collateral_id, s.id AS structure_id "
        "FROM collateral_link l JOIN credit_request r ON r.id = l.credit_request_id "
        "JOIN structure s ON s.collateral_id = l.collateral_id WHERE r.application_id = ? "
        "ORDER BY l.credit_request_id, l.id, s.id",
        (application_id,),
    ).fetchall()
    for row in rows:
        structure_id = row["structure_id"]
        if _value(rt, "structure", structure_id, "structure_kind") == "other":
            continue
        if _value(rt, "collateral", row["collateral_id"], "has_structure") == "N":
            continue
        building_id = _value(rt, "structure", structure_id, "physical_building_id") or structure_id
        if not isinstance(building_id, str) or building_id == "Unknown":
            continue
        key = (row["credit_request_id"], building_id)
        scope = scopes.setdefault(key, {"structure_ids": set(), "collateral_ids": set(), "link_ids": set()})
        scope["structure_ids"].add(structure_id)
        scope["collateral_ids"].add(row["collateral_id"])
        scope["link_ids"].add(row["link_id"])
    return scopes


def _applicable_sibling(rt: Runtime, scope: dict, building_id: str, rule_id: str) -> bool:
    for link_id in scope["link_ids"]:
        determination = current(rt.conn, "AR-16", link_id)
        outcome = effective_outcome(rt.conn, "AR-16", link_id)
        if determination is None or outcome in (None, "no_structure"):
            continue
        if outcome == "indeterminate":
            if _held_origination_supports(rt, determination, link_id, scope, building_id, rule_id):
                return True
            continue
        for item in determination.details.get("buildings", []):
            if not isinstance(item, dict) or item.get("building_id") != building_id:
                continue
            status = item.get("status")
            if rule_id == "DL-27" and status in ("in_sfha_no_nfip", "exempt", "designated_loan"):
                return True
            if rule_id == "DL-28" and status == "designated_loan":
                return True
    return False


def _held_origination_supports(
    rt: Runtime, determination, link_id: str, scope: dict, building_id: str, rule_id: str
) -> bool:
    """Open independent duties only for current, fact-backed held property evidence."""
    details = determination.details
    request = rt.conn.execute(
        "SELECT r.id, r.application_id FROM collateral_link l "
        "JOIN credit_request r ON r.id=l.credit_request_id WHERE l.id=?",
        (link_id,),
    ).fetchone()
    if not request or details.get("origination_proof") not in ("review", "recorded"):
        return False
    allowed_missing = {
        f"credit_request:{request[0]}:flood_determination_origination_occurrence",
        "setting:lender.d12.fresh_determination:verified_dated_row",
        "setting:fzd.coverage_minimum:verified_dated_row",
    }
    missing = set(determination.missing_facts)
    occurrence = f"credit_request:{request[0]}:flood_determination_origination_occurrence"
    if not missing or missing - allowed_missing:
        return False
    if details["origination_proof"] == "review" and occurrence not in missing:
        return False
    if details["origination_proof"] == "recorded" and occurrence in missing:
        return False
    expected = {"designated_loan"} if rule_id == "DL-28" else {"designated_loan", "in_sfha_no_nfip", "exempt"}
    if details.get("property_assessment") not in expected:
        return False
    for key, version in determination.facts_read.items():
        parts = key.split(":", 2)
        if len(parts) != 3:
            return False
        fact = rt.store.get(*parts)
        if fact is None or str(fact.fact_id) != str(version):
            return False
    if rule_id == "DL-28":
        for name, version in determination.params_read.items():
            found = rt.params.get(name, rt.clock.today())
            current_version = ("annual:" if name.count(".") == 2 else "") + str(found[1]) if found else None
            if current_version != str(version):
                return False
    buildings = details.get("local_buildings")
    if not isinstance(buildings, list):
        return False
    matches = [
        item
        for item in buildings
        if isinstance(item, dict)
        and item.get("building_id") == building_id
        and item.get("link_id") == link_id
        and item.get("status") in expected
    ]
    if len(matches) != 1:
        return False
    item = matches[0]
    structure, collateral, form = item.get("structure_id"), item.get("collateral_id"), item.get("determination_id")
    if (
        structure not in scope["structure_ids"]
        or collateral not in scope["collateral_ids"]
        or not isinstance(form, str)
    ):
        return False
    if not rt.conn.execute(
        "SELECT 1 FROM flood_determination WHERE id=? AND collateral_id=?", (form, collateral)
    ).fetchone():
        return False
    if details["origination_proof"] == "recorded":
        from los.services.flood_completion import current_order_evidence

        records = details.get("flood_order_evidence")
        if not isinstance(records, list):
            return False
        matching = [
            r
            for r in records
            if isinstance(r, dict)
            and r.get("credit_request_id") == request[0]
            and r.get("physical_building_id") == building_id
            and r.get("flood_determination_id") == form
        ]
        if len(matching) != 1 or type(matching[0].get("deadline_id")) is not int:
            return False
        evidence = current_order_evidence(rt, request["application_id"], matching[0]["deadline_id"])
        if not evidence or any(
            evidence.get(key) != matching[0].get(key)
            for key in ("event_id", "trigger_event_id", "completion_event_id", "flood_determination_id")
        ):
            return False
    for entity, identity, attribute in (
        ("flood_determination", form, "structure_id"),
        ("flood_determination", form, "in_sfha"),
        ("flood_determination", form, "community_participates"),
    ):
        fact = rt.store.get(entity, identity, attribute)
        if fact is None or str(fact.fact_id) != str(determination.facts_read.get(f"{entity}:{identity}:{attribute}")):
            return False
    if _value(rt, "flood_determination", form, "structure_id") != structure:
        return False
    if _value(rt, "flood_determination", form, "in_sfha") != "Y":
        return False
    participating = _value(rt, "flood_determination", form, "community_participates")
    return participating == ("N" if item["status"] == "in_sfha_no_nfip" else "Y")


def _key(event: Event) -> tuple[str, str, str, int | None]:
    p = event.payload
    return (
        p.get("deadline_rule_id"),
        p.get("credit_request_id"),
        p.get("physical_building_id"),
        p.get("epoch_event_id"),
    )


def _scope_unknown(rt: Runtime, scope: dict, building_id: str) -> bool:
    for link_id in scope["link_ids"]:
        determination = current(rt.conn, "AR-16", link_id)
        outcome = effective_outcome(rt.conn, "AR-16", link_id)
        if determination is None or outcome in (None, "indeterminate", "no_structure"):
            return True
        items = [
            item
            for item in determination.details.get("buildings", [])
            if isinstance(item, dict) and item.get("building_id") == building_id
        ]
        if not items or any(
            item.get("status") not in ("not_in_sfha", "in_sfha_no_nfip", "exempt", "designated_loan") for item in items
        ):
            return True
    return False


def sibling_scope_unknown(rt: Runtime, application_id: str) -> bool:
    """Whether a known building's current flood classification remains incomplete."""
    return any(
        _scope_unknown(rt, scope, building_id)
        for (_request_id, building_id), scope in building_scopes(rt, application_id).items()
    )


def _desired(rt: Runtime, application_id: str) -> dict[tuple, dict]:
    state = lifecycle(rt, application_id)
    epoch_id = state.epoch.event_id if state.epoch else None
    wanted = {}
    markers = events_of(rt, application_id, ASSESSED)
    marker = max(markers, key=lambda event: event.event_id) if markers else None
    previous = {_key(d.trigger) for d in _active_for_marker(rt, application_id, marker)}
    for (request_id, building_id), scope in building_scopes(rt, application_id).items():
        for rule_id in RULES:
            if closing_duty_ended(rt, application_id, rule_id, state=state):
                continue
            key = (rule_id, request_id, building_id, epoch_id)
            if (
                rule_id == "DL-26"
                or _applicable_sibling(rt, scope, building_id, rule_id)
                or (key in previous and _scope_unknown(rt, scope, building_id))
            ):
                wanted[key] = scope
    return wanted


def _active_for_marker(rt: Runtime, application_id: str, marker: Event | None) -> list[FloodDuty]:
    if marker is None:
        return []
    retained = set(marker.payload.get("retained", []))
    return [
        FloodDuty(e, *(_key(e)))
        for e in events_of(rt, application_id, OPENED)
        if e.event_id in retained or e.payload.get("assessment_id") == marker.event_id
    ]


def active_duties(rt: Runtime, application_id: str) -> list[FloodDuty]:
    """Return the current registered occurrences, excluding obsolete assessment epochs."""
    markers = events_of(rt, application_id, ASSESSED)
    marker = max(markers, key=lambda event: event.event_id) if markers else None
    wanted = _desired(rt, application_id)
    return [d for d in _active_for_marker(rt, application_id, marker) if _key(d.trigger) in wanted]


def register_duties(rt: Runtime, application_id: str) -> None:
    """Open each duty once per uninterrupted applicable scope and lifecycle epoch."""
    from los.deadlines.flood_sibling_evidence import assess

    wanted = _desired(rt, application_id)
    markers = events_of(rt, application_id, ASSESSED)
    marker = max(markers, key=lambda event: event.event_id) if markers else None
    if marker is None and not wanted:
        return
    previous = _active_for_marker(rt, application_id, marker)
    invalidated = set(marker.payload.get("invalidated", [])) if marker else set()
    for duty in previous:
        if duty.rule_id not in ("DL-27", "DL-28") or _key(duty.trigger) not in wanted:
            continue
        scope = wanted[_key(duty.trigger)]
        if _scope_unknown(rt, scope, duty.building_id):
            continue
        row = rt.conn.execute(
            "SELECT status FROM deadline WHERE application_id = ? AND deadline_rule_id = ? AND trigger_event_id = ?",
            (application_id, duty.rule_id, duty.trigger.event_id),
        ).fetchone()
        if row is not None and row["status"] == "met":
            evidence = assess(
                rt,
                application_id,
                duty.request_id,
                duty.building_id,
                duty.rule_id,
                epoch_id=duty.epoch_id,
                trigger_event_id=duty.trigger.event_id,
            )
            if evidence.state != "met":
                invalidated.add(duty.trigger.event_id)
    signature = hashlib.sha256(
        json.dumps([sorted(wanted, key=str), sorted(invalidated)], separators=(",", ":")).encode()
    ).hexdigest()
    if marker is None or marker.payload.get("signature") != signature:
        retained = [
            d.trigger.event_id for d in previous if _key(d.trigger) in wanted and d.trigger.event_id not in invalidated
        ]
        marker = record_event(
            rt,
            application_id,
            ASSESSED,
            by=REGISTRY_ACTOR,
            payload={"signature": signature, "retained": retained, "invalidated": sorted(invalidated)},
        )
    existing = {_key(d.trigger) for d in _active_for_marker(rt, application_id, marker)}
    for (rule_id, request_id, building_id, epoch_id), scope in wanted.items():
        key = (rule_id, request_id, building_id, epoch_id)
        if key in existing:
            continue
        record_event(
            rt,
            application_id,
            OPENED,
            by=REGISTRY_ACTOR,
            payload={
                "deadline_rule_id": rule_id,
                "credit_request_id": request_id,
                "subject_id": request_id,
                "physical_building_id": building_id,
                "structure_ids": sorted(scope["structure_ids"]),
                "collateral_ids": sorted(scope["collateral_ids"]),
                "epoch_event_id": epoch_id,
                "assessment_id": marker.event_id,
            },
        )
        existing.add(key)


def is_current_duty(rt: Runtime, application_id: str, trigger_event_id: int) -> bool:
    """Whether the exact trigger remains active in its request, building and epoch."""
    return any(duty.trigger.event_id == trigger_event_id for duty in active_duties(rt, application_id))


def is_current_order_duty(rt: Runtime, application_id: str, trigger_event_id: int) -> bool:
    """Check DL-26 directly, without evaluating its independent sibling duties."""
    state = lifecycle(rt, application_id)
    if closing_duty_ended(rt, application_id, "DL-26", state=state):
        return False
    epoch_id = state.epoch.event_id if state.epoch else None
    markers = events_of(rt, application_id, ASSESSED)
    marker = max(markers, key=lambda event: event.event_id) if markers else None
    scopes = building_scopes(rt, application_id)
    return any(
        duty.trigger.event_id == trigger_event_id
        and duty.rule_id == "DL-26"
        and duty.epoch_id == epoch_id
        and (duty.request_id, duty.building_id) in scopes
        for duty in _active_for_marker(rt, application_id, marker)
    )
