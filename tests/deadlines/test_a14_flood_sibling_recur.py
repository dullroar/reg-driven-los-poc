"""A14 scratch probe of actual N06 receipt and current flood condition projection."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from los.db.loader import load_seed
from los.deadlines.conditions import condition_state
from los.rules.engine import run_rules
from los.services.disclosures import record_flood_notice_receipt, send_flood_notice
from los.services.facts import create_row, record_facts
from los.workflow.events import record_event
from los.workflow.gates.g05_g07 import _flood_coverage_blockers

APP, REQUEST, COL = "s06-app-1", "s06-cr-1", "s06-col-1"


@pytest.fixture
def flood(rt):
    load_seed(rt.conn, rt.catalog, rt.store, Path.cwd() / "data" / "seed")
    run_rules(rt, APP, by="u-officer")
    return rt


@pytest.mark.parametrize("rule", ["DL-27", "DL-28"])
def test_recur_flood_current_conditions_do_not_reuse_first_building_proof(flood, rule):
    rt = flood
    send_flood_notice(rt, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    record_flood_notice_receipt(rt, APP, rt.clock.now(), by="u-officer")
    policy = create_row(rt, "insurance_policy", by="u-officer", parents={"collateral_id": COL})
    record_facts(
        rt,
        "insurance_policy",
        policy,
        {
            "building_coverage": Decimal("250000.00"),
            "effective_date": date(2027, 1, 1),
            "expiry_date": date(2028, 1, 1),
        },
        by="u-officer",
        source="document",
    )
    record_event(rt, APP, "flood_insurance_in_force", by="u-officer")
    assert condition_state(rt, APP, "DL-27") == "met"
    assert condition_state(rt, APP, "DL-28") == "met"
    building = create_row(rt, "structure", by="u-officer", parents={"collateral_id": COL})
    record_facts(
        rt,
        "structure",
        building,
        {
            "structure_kind": "building",
            "residential_use": "Y",
            "residential_units": 1,
            "insurable_value": Decimal("100000.00"),
        },
        by="u-officer",
        source="document",
    )
    form = create_row(rt, "flood_determination", by="u-officer", parents={"collateral_id": COL})
    record_facts(
        rt,
        "flood_determination",
        form,
        {
            "structure_id": building,
            "determination_date": date(2027, 3, 1),
            "vendor": "Demo Flood",
            "flood_zone": "ae",
            "in_sfha": "Y",
            "community_participates": "Y",
        },
        by="u-officer",
        source="document",
    )
    run_rules(rt, APP, by="u-officer")
    assert _flood_coverage_blockers(rt, REQUEST, rt.clock.today(), "G-05")
    assert condition_state(rt, APP, rule) == "open"
