"""The flood input facts keep their structure and policy evidence."""

from decimal import Decimal
from pathlib import Path

import pytest

from los.db.loader import load_seed
from los.errors import FactError


@pytest.fixture
def model(rt):
    now = rt.clock.now().isoformat()
    for collateral in ("C1", "C2"):
        rt.conn.execute("INSERT INTO collateral (id, created_at, created_by) VALUES (?, ?, 'u')", (collateral, now))
        rt.conn.execute(
            "INSERT INTO structure (id, collateral_id, created_at, created_by) VALUES (?, ?, ?, 'u')",
            (f"S{collateral[-1]}", collateral, now),
        )
    for table, row in (("flood_determination", "F1"), ("insurance_policy", "P1")):
        rt.conn.execute(
            f"INSERT INTO {table} (id, collateral_id, created_at, created_by) VALUES (?, 'C1', ?, 'u')", (row, now)
        )
    return rt


def put(rt, entity, row, attribute, value, **kwargs):
    return rt.store.set(entity, row, attribute, value, source="document", collected_by="u", **kwargs)


@pytest.mark.spec("AR-16")
def test_per_building_facts_keep_provenance_and_cross_collateral_schedule(model):
    first = put(model, "structure", "S1", "physical_building_id", "BLD-1", verification_status="documented")
    put(model, "structure", "S2", "physical_building_id", "BLD-2")
    put(model, "structure", "S1", "residential_units", 2)
    put(model, "flood_determination", "F1", "structure_id", "S1")
    schedule = {"BLD-1": "100000.00", "BLD-2": "50000.00", "external-building": "2000.00"}
    assert put(model, "insurance_policy", "P1", "building_allocations", schedule).value == schedule
    assert first.verification_status == "documented" and first.source == "document"


@pytest.mark.spec("AR-16")
@pytest.mark.parametrize("value", [[], "text", {"x": 10}, {"x": "-1.00"}, {"x": "1.001"}, {"x": "NaN"}, {"": "1.00"}])
def test_invalid_policy_schedule_is_refused_without_a_write(model, value):
    with pytest.raises(FactError):
        put(model, "insurance_policy", "P1", "building_allocations", value)
    assert model.store.get("insurance_policy", "P1", "building_allocations") is None


@pytest.mark.spec("AR-16")
def test_determination_rejects_a_structure_of_another_collateral(model):
    with pytest.raises(FactError):
        put(model, "flood_determination", "F1", "structure_id", "S2")
    assert model.store.get("flood_determination", "F1", "structure_id") is None


def test_invalid_flood_units_and_principal_are_refused(model):
    with pytest.raises(FactError):
        put(model, "structure", "S1", "residential_units", -1)
    now = model.clock.now().isoformat()
    model.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', ?, 'u')", (now,))
    model.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('R', 'A', ?, 'u')", (now,)
    )
    with pytest.raises(FactError):
        put(model, "credit_request", "R", "outstanding_principal_balance", Decimal("-1"))
    with pytest.raises(FactError):
        put(model, "credit_request", "R", "outstanding_principal_balance", Decimal("1e999"))
    assert put(model, "credit_request", "R", "outstanding_principal_balance", Decimal("150000.00")).value == Decimal(
        "150000.00"
    )


def test_invalid_replacement_preserves_original_version(model):
    original = put(model, "insurance_policy", "P1", "building_allocations", {"B1": "10.00"})
    with pytest.raises(FactError):
        put(model, "insurance_policy", "P1", "building_allocations", {"B1": "-2.00"}, change_reason="correction")
    assert model.store.get("insurance_policy", "P1", "building_allocations").fact_id == original.fact_id
    assert len(model.store.history("insurance_policy", "P1", "building_allocations")) == 1


@pytest.mark.spec("AR-16")
def test_seed_loader_keeps_the_flood_form_and_its_structure(rt):
    load_seed(rt.conn, rt.catalog, rt.store, Path(__file__).resolve().parents[1] / "data" / "seed")
    assert rt.store.get("flood_determination", "s06-fd-1", "structure_id").value == "s06-building-1"
    assert rt.store.get("structure", "s06-building-1", "residential_units").value == 1
    assert rt.store.get("structure", "s06-building-1", "insurable_value").value == Decimal("300000.00")


@pytest.mark.spec("AR-16")
def test_structure_personal_use_is_a_versioned_tri_fact(model):
    for index, value in enumerate(("Y", "N", "Unknown")):
        put(
            model,
            "structure",
            "S1",
            "flood_detached_personal_use",
            value,
            **({"change_reason": "corrected evidence"} if index else {}),
        )
    history = model.store.history("structure", "S1", "flood_detached_personal_use")
    assert [item.value for item in history] == ["Y", "N", "Unknown"]
    with pytest.raises(FactError):
        put(model, "structure", "S1", "flood_detached_personal_use", "maybe", change_reason="correction")
    assert model.store.get("structure", "S1", "flood_detached_personal_use").value == "Unknown"
