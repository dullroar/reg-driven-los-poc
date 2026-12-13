"""Evidence-backed FIG property values for one selected collateral link."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from los.reports.hmda_register_evidence import Evidence
from los.runtime import Runtime
from los.types import UNKNOWN


def property_cells(
    rt: Runtime,
    credit_request_id: str,
    link_id: str,
    collateral_id: str,
    fact_value: Callable[..., Any],
    *,
    evidence: Evidence | None = None,
) -> dict[str, list[str]]:
    """Return supported values; absent keys require independent evidence.

    The selected collateral must belong to the selected request. Values here do
    not establish exemptions, the value relied on, or loan-to-value ratios.
    """
    linked = rt.conn.execute(
        "SELECT 1 FROM collateral_link WHERE id = ? AND credit_request_id = ? AND collateral_id = ?",
        (link_id, credit_request_id, collateral_id),
    ).fetchone()
    if not linked:
        return {}
    count = rt.conn.execute(
        "SELECT COUNT(DISTINCT collateral_id) FROM collateral_link WHERE credit_request_id = ?", (credit_request_id,)
    ).fetchone()[0]
    if count != 1:
        return {}

    def get(name: str, *positions: int) -> Any:
        if evidence is None:
            value = fact_value(rt, "collateral", collateral_id, name)
        else:
            targets = tuple(f"fig:{number}" for number in positions)
            value = evidence.fact(rt, "collateral", collateral_id, name, *targets)
            for target in targets:
                evidence.include(target, "collateral_selection")
                evidence.add(target, "record", link_id, name="collateral_link")
        return None if value == UNKNOWN else value

    result: dict[str, list[str]] = {}
    construction = get("construction_method", 8, 89, 90)
    if construction == "site_built":
        result.update({"8": ["1", ""], "89": ["3", ""], "90": ["5", ""]})
    elif construction == "manufactured":
        result["8"] = ["2", ""]
        land = get("manufactured_home_land_interest", 90)
        land_codes = {
            "direct_ownership": "1",
            "indirect_ownership": "2",
            "paid_leasehold": "3",
            "unpaid_leasehold": "4",
        }
        if land in land_codes:
            result["90"] = [land_codes[land], ""]

    units = get("residential_units", 91, 92)
    if isinstance(units, int) and not isinstance(units, bool) and units > 0:
        result["91"] = [str(units), ""]
        if units < 5:
            result["92"] = ["NA", ""]

    county = get("county_fips", 17)
    if isinstance(county, str) and re.fullmatch(r"[0-9]{5}", county):
        result["17"] = [county, ""]

    address = get("address", 13, 14, 15, 16)
    state = get("state", 13, 14, 15, 16)
    if isinstance(address, dict):
        address_state = address.get("state")
        if state and address_state and state != address_state:
            return result
        fields = {"13": "line1", "14": "city", "15": "state", "16": "postal_code"}
        for number, key in fields.items():
            value = address.get(key)
            if isinstance(value, str) and value.strip() and value != UNKNOWN:
                if key == "state" and not re.fullmatch(r"[A-Z]{2}", value):
                    continue
                if key == "postal_code" and not re.fullmatch(r"\d{5}(?:-\d{4})?", value):
                    continue
                result[number] = [value.strip(), ""]
        line2 = address.get("line2")
        if "13" in result and isinstance(line2, str) and line2.strip() and line2 != UNKNOWN:
            result["13"] = [result["13"][0] + " " + line2.strip(), ""]
    return result
