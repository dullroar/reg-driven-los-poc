"""Current collateral and lien evidence for the Regulation X rule."""

from dataclasses import dataclass

from los.rules.base import RuleContext

STATES = frozenset(
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA "
    "RI SC SD TN TX UT VT VA WA WV WI WY DC PR AS GU MP VI UM".split()
)
STRUCTURE_TYPES = ("one_to_four", "individual_condo", "individual_cooperative", "manufactured_home")
MODES = ("present", "future_structure", "vacant_land", "contract_property", "no_qualifying_security")
CANADIAN_REGIONS = frozenset("AB BC MB NB NL NS NT NU ON PE QC SK YT".split())


@dataclass(frozen=True)
class PropertyAssessment:
    modes: dict[str, str]
    proven_negative: bool
    subordinate_lien: bool | None
    complete: bool


def current_scope(ctx: RuleContext, request: str) -> dict:
    """Capture current membership, material values and fact versions."""
    scope = {}
    for link in sorted(ctx.children("credit_request", request, "collateral_link")):
        collateral = ctx.parent("collateral_link", link, "collateral")
        lien = ctx.fact("collateral_link", link, "lien_position", default=None)
        state = ctx.fact("collateral", collateral, "state", default=None)
        kind = ctx.fact("collateral", collateral, "collateral_type", default=None)
        has_structure = ctx.fact("collateral", collateral, "has_structure", default=None)
        units = ctx.fact("collateral", collateral, "residential_units", default=None)
        cooperative = ctx.fact("collateral", collateral, "cooperative_unit", default=None)
        attached = ctx.fact("collateral", collateral, "attached_to_real_property", default=None)
        structures = sorted(ctx.children("collateral", collateral, "structure"))
        attached_residences = []
        for structure in structures:
            structure_kind = ctx.fact("structure", structure, "structure_kind", default=None)
            residential = ctx.fact("structure", structure, "residential_use", default=None)
            structure_units = ctx.fact("structure", structure, "residential_units", default=None)
            if structure_kind == "building" and residential == "Y" and type(structure_units) is int:
                attached_residences.append(structure_units)
        prefixes = (f"collateral_link:{link}:", f"collateral:{collateral}:")
        prefixes += tuple(f"structure:{item}:" for item in structures)
        scope[link] = {
            "collateral_id": collateral,
            "structures": structures,
            "facts": {key: value for key, value in ctx.facts_read.items() if key.startswith(prefixes)},
            "lien_position": lien,
            "state": state,
            "collateral_kind": kind,
            "has_structure": has_structure,
            "units": units,
            "cooperative": cooperative,
            "attached": attached,
            "residential_structure_units": attached_residences,
        }
    return scope


def valid_shape(record, scope):
    """Guard exact scope without requiring that unknown facts be filled in."""
    liens = record.get("liens")
    if not isinstance(liens, list) or any(
        type(record.get(k)) not in (bool, type(None))
        for k in ("all_security_documented", "documented_no_real_property_lien")
    ):
        return False
    seen = set()
    for item in liens:
        if not isinstance(item, dict):
            return False
        link = item.get("collateral_link_id")
        if not isinstance(link, str) or link in seen or link not in scope:
            return False
        if item.get("collateral_id") != scope[link]["collateral_id"]:
            return False
        if item.get("mode") is not None and item["mode"] not in MODES:
            return False
        seen.add(link)
    if record.get("all_security_documented") is True and seen != set(scope):
        return False
    return record.get("documented_no_real_property_lien") is not True or not scope


def _present(item, current):
    structure_type = item.get("structure_type")
    if (
        structure_type not in STRUCTURE_TYPES
        or current.get("has_structure") != "Y"
        or current.get("collateral_kind") == "unimproved_land"
    ):
        return False
    if structure_type == "individual_cooperative":
        return current.get("cooperative") is True or item.get("individual_occupancy_interest") is True
    if structure_type == "individual_condo":
        return item.get("individual_unit") is True
    if structure_type == "manufactured_home":
        return current.get("collateral_kind") == "manufactured_home" and current.get("attached") == "Y"
    proved = current.get("residential_structure_units", [])
    count = current.get("units")
    return any(1 <= n <= 4 for n in proved) or (
        current.get("collateral_kind") == "dwelling_1_4" and type(count) is int and 1 <= count <= 4
    )


def assess(record, scope):
    """Return supported linked property modes, never a negative from silence."""
    if record.get("scope_snapshot") != scope or not valid_shape(record, scope):
        return PropertyAssessment({}, False, None, False)
    modes, positions = {}, []
    uncertain = set(scope) - {item["collateral_link_id"] for item in record["liens"]}
    for item in record["liens"]:
        link = item["collateral_link_id"]
        current = scope[link]
        state = current["state"]
        position = current["lien_position"]
        mode = item.get("mode")
        if mode == "no_qualifying_security":
            why = item.get("negative_reason")
            # Unknown postal abbreviations do not prove foreign location. The
            # only separately modeled foreign jurisdiction is a documented
            # Canadian province/territory that matches this collateral.
            outside = (
                why == "outside_defined_state"
                and item.get("country_code") == "CA"
                and isinstance(state, str)
                and state.upper() in CANADIAN_REGIONS
            )
            no_lien = why == "no_real_property_lien" and item.get("no_real_property_lien") is True
            if no_lien and type(position) is int and position > 0:
                no_lien = False
            unsupported = why == "no_eligible_residential_improvement" and (
                not _present({"structure_type": "one_to_four"}, current)
                and not current.get("cooperative")
                and item.get("residential_scope_complete") is True
                and item.get("no_qualifying_individual_unit_or_manufactured_home") is True
                and item.get("no_loan_financed_future_structure") is True
                and (type(current.get("units")) is int and current["units"] > 4 or current.get("has_structure") == "N")
            )
            if not (outside or no_lien or unsupported):
                uncertain.add(link)
            continue
        if not isinstance(state, str) or state.upper() not in STATES:
            uncertain.add(link)
            continue
        if (
            mode == "contract_property"
            and item.get("identified_in_funded_contract") is True
            and _present(item, current)
        ):
            modes[link] = mode
            continue
        if type(position) is not int or position < 1:
            uncertain.add(link)
            continue
        if mode == "present":
            eligible = _present(item, current)
        elif mode == "future_structure":
            eligible = item.get("structure_type") in STRUCTURE_TYPES and item.get("financed_by_loan") is True
        elif mode == "vacant_land":
            eligible = current.get("has_structure") == "N" or current.get("collateral_kind") == "unimproved_land"
        else:
            eligible = False
        if eligible:
            modes[link] = mode
        else:
            uncertain.add(link)
        if link in modes:
            positions.append(position)
    negative = (
        not modes
        and not uncertain
        and record.get("all_security_documented") is True
        and (bool(scope) or record.get("documented_no_real_property_lien") is True)
    )
    subordinate = all(p > 1 for p in positions) if positions and not uncertain else None
    return PropertyAssessment(
        modes, negative, subordinate, not uncertain and record.get("all_security_documented") is True
    )
