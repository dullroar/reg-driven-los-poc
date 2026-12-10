"""A14 scratch probe of actual N06 receipt and current flood condition projection."""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from los.db.loader import load_seed
from los.deadlines.conditions import condition_state
from los.deadlines.engine import sync
from los.deadlines.flood_sibling_evidence import ready_insurance_duties, record_insurance
from los.rules.engine import run_rules
from los.services.disclosures import record_flood_notice_receipt, send_flood_notice
from los.services.facts import create_row, record_facts
from los.workflow.events import events_of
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
    sync(rt, APP)
    (ready,) = ready_insurance_duties(rt, APP)
    record_insurance(rt, APP, ready["deadline_id"], by="u-officer", note="Verified coverage")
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


def test_recur_flood_new_scope_can_finish_with_exact_notice_and_policy(flood):
    rt = flood
    send_flood_notice(rt, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    record_flood_notice_receipt(rt, APP, rt.clock.now(), by="u-officer")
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
    assert condition_state(rt, APP, "DL-27") == "open"
    send_flood_notice(rt, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    record_flood_notice_receipt(rt, APP, rt.clock.now(), by="u-officer")
    assert condition_state(rt, APP, "DL-27") == "met"
    policy = create_row(rt, "insurance_policy", by="u-officer", parents={"collateral_id": COL})
    record_facts(
        rt,
        "insurance_policy",
        policy,
        {
            "building_coverage": Decimal("350000.00"),
            "effective_date": date(2027, 1, 1),
            "expiry_date": date(2028, 1, 1),
            "building_allocations": {"s06-building-1": "250000.00", building: "100000.00"},
        },
        by="u-officer",
        source="document",
    )
    sync(rt, APP)
    blockers = _flood_coverage_blockers(rt, REQUEST, rt.clock.today(), "G-05")
    assert not blockers, blockers
    ready = ready_insurance_duties(rt, APP)
    assert {item["physical_building_id"] for item in ready} == {"s06-building-1", building}
    for item in ready:
        record_insurance(rt, APP, item["deadline_id"], by="u-officer", note="Verified coverage")
    assert condition_state(rt, APP, "DL-28") == "met"


def test_recur_new_non_sfha_building_does_not_reopen_prior_notice(flood):
    from los.deadlines.flood_duties import active_duties

    rt = flood
    send_flood_notice(rt, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    record_flood_notice_receipt(rt, APP, rt.clock.now(), by="u-officer")
    original = {
        (item.request_id, item.building_id, item.trigger.event_id)
        for item in active_duties(rt, APP)
        if item.rule_id == "DL-27"
    }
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
            "flood_zone": "x",
            "in_sfha": "N",
            "community_participates": "Y",
        },
        by="u-officer",
        source="document",
    )
    run_rules(rt, APP, by="u-officer")
    assert {
        (item.request_id, item.building_id, item.trigger.event_id)
        for item in active_duties(rt, APP)
        if item.rule_id == "DL-27"
    } == original
    assert condition_state(rt, APP, "DL-27") == "met"


def test_recur_notice_reactivation_does_not_use_prior_receipt(flood):
    from los.deadlines.flood_duties import active_duties

    rt = flood
    send_flood_notice(rt, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    record_flood_notice_receipt(rt, APP, rt.clock.now(), by="u-officer")
    (old,) = [d for d in active_duties(rt, APP) if d.rule_id == "DL-27"]
    assert condition_state(rt, APP, "DL-27") == "met"
    record_facts(
        rt,
        "flood_determination",
        "s06-fd-1",
        {"in_sfha": "N", "flood_zone": "x"},
        by="u-officer",
        source="document",
        change_reason="updated flood determination",
    )
    run_rules(rt, APP, by="u-officer")
    assert not [d for d in active_duties(rt, APP) if d.rule_id == "DL-27"]
    record_facts(
        rt,
        "flood_determination",
        "s06-fd-1",
        {"in_sfha": "Y", "flood_zone": "ae"},
        by="u-officer",
        source="document",
        change_reason="new flood determination",
    )
    run_rules(rt, APP, by="u-officer")
    (new,) = [d for d in active_duties(rt, APP) if d.rule_id == "DL-27"]
    assert new.trigger.event_id != old.trigger.event_id
    assert condition_state(rt, APP, "DL-27") == "open"
    old_notice = events_of(rt, APP, "notice_sent:N-06")[-1]
    send_flood_notice(rt, APP, by="u-officer", method="us_mail", credit_request_id=REQUEST)
    fresh = events_of(rt, APP, "notice_sent:N-06")[-1]
    assert fresh.event_id != old_notice.event_id
    record_flood_notice_receipt(rt, APP, rt.clock.now(), by="u-officer")
    assert condition_state(rt, APP, "DL-27") == "met"
