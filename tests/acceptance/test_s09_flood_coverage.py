"""AR-16 and G-05 use one loan-wide minimum with evidence for each building."""

from datetime import date
from decimal import Decimal

import pytest

import los.workflow.gates.g05_g07  # noqa: F401 - register the gates
from los.rules import determinations
from los.rules.engine import run_rules
from los.services.facts import create_row, record_facts
from los.workflow.gates import check

APP = "s06-app-1"
REQUEST = "s06-cr-1"
COLLATERAL = "s06-col-1"
LINK = "s06-cl-1"


def _set(rt, entity, entity_id, values):
    record_facts(rt, entity, entity_id, values, by="u-officer", source="document", change_reason="Test evidence")


@pytest.mark.spec("AR-16", "G-05")
def test_flood_rule_to_gate_uses_one_loan_minimum_and_all_buildings(seeded_rt):
    rt = seeded_rt
    _set(rt, "credit_request", REQUEST, {"outstanding_principal_balance": Decimal("150000.00")})
    _set(rt, "structure", "s06-building-1", {"insurable_value": Decimal("100000.00")})
    building_ids = ["s06-building-1"]
    for _ in range(2):
        structure = create_row(rt, "structure", by="u-officer", parents={"collateral_id": COLLATERAL})
        _set(
            rt,
            "structure",
            structure,
            {
                "structure_kind": "building",
                "residential_use": "Y",
                "residential_units": 1,
                "insurable_value": Decimal("100000.00"),
            },
        )
        form = create_row(rt, "flood_determination", by="u-officer", parents={"collateral_id": COLLATERAL})
        _set(
            rt,
            "flood_determination",
            form,
            {
                "structure_id": structure,
                "determination_date": date(2027, 2, 22),
                "in_sfha": "Y",
                "community_participates": "Y",
            },
        )
        building_ids.append(structure)
    run_rules(rt, APP, by="u-officer")
    determination = determinations.current(rt.conn, "AR-16", LINK)
    assert determination.outcome == "designated_loan"
    assert Decimal(determination.details["required_coverage"]) == Decimal("150000.00")
    assert {item["building_id"] for item in determination.details["buildings"]} == set(building_ids)
    policy = create_row(rt, "insurance_policy", by="u-officer", parents={"collateral_id": COLLATERAL})
    _set(
        rt,
        "insurance_policy",
        policy,
        {
            "coverage_type": "flood",
            "building_coverage": Decimal("150000.00"),
            "effective_date": date(2027, 1, 1),
            "expiry_date": date(2028, 1, 1),
            "building_allocations": {item: "50000.00" for item in building_ids},
        },
    )
    assert "G05_FLOOD_COVERAGE_SHORT" not in {b.code for b in check(rt, "G-05", APP).blockers}
    _set(rt, "insurance_policy", policy, {"building_allocations": {building_ids[0]: "150000.00"}})
    assert "G05_FLOOD_COVERAGE_SHORT" in {b.code for b in check(rt, "G-05", APP).blockers}
