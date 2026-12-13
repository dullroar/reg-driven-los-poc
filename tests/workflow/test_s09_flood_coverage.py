"""Loan-wide flood coverage and per-building policy evidence at G-05 and G-06."""

from datetime import date
from decimal import Decimal

import pytest

from los.workflow.events import record_event
from tests.workflow.test_gates_g05_g07 import (
    APP,
    COLLATERAL,
    LINK,
    REQUEST,
    _determine,
    _fact,
    _g05,
    _g06,
    _row,
)

pytest_plugins = ["tests.workflow.test_gates_g05_g07"]


def _building(building, collateral=COLLATERAL, *, status="designated_loan", cap="100000.00"):
    return {
        "building_id": building,
        "structure_id": building,
        "collateral_id": collateral,
        "determination_id": f"FD-{building}",
        "residential_units": 0,
        "status": status,
        "cap": cap,
    }


def _designate(rt, *, split=False, duplicate=False):
    buildings = [_building(f"B{i}") for i in (1, 2, 3)]
    if split:
        for index in (2, 3):
            collateral, link = f"C{index}", f"L{index}"
            _row(rt, "collateral", collateral)
            _row(rt, "collateral_link", link, credit_request_id=REQUEST, collateral_id=collateral)
            _fact(rt, "collateral_link", link, "lien_position_confirmed", True)
            buildings[index - 1] = _building(f"B{index}", collateral)
            _determine(
                rt, "AR-16", link, "designated_loan", required_coverage="150000.00", buildings=[buildings[index - 1]]
            )
        first = [buildings[0]]
    else:
        first = buildings
    if duplicate:
        _row(rt, "collateral_link", "L-DUP", credit_request_id=REQUEST, collateral_id=COLLATERAL)
        _fact(rt, "collateral_link", "L-DUP", "lien_position_confirmed", True)
        _determine(rt, "AR-16", "L-DUP", "designated_loan", required_coverage="150000.00", buildings=first)
    _determine(rt, "AR-16", LINK, "designated_loan", required_coverage="150000.00", buildings=first)
    for building in buildings:
        _row(rt, "structure", building["structure_id"], collateral_id=building["collateral_id"])
    record_event(rt, APP, "determinations_changed", by="setup")
    record_event(rt, APP, "flood_insurance_in_force", by="setup")


def _policy(rt, policy, amount, allocations=None, *, carrier=None, number=None, expiry=date(2028, 1, 1)):
    _row(rt, "insurance_policy", policy, collateral_id=COLLATERAL)
    _fact(rt, "insurance_policy", policy, "building_coverage", Decimal(amount))
    _fact(rt, "insurance_policy", policy, "effective_date", date(2027, 1, 1))
    _fact(rt, "insurance_policy", policy, "expiry_date", expiry)
    if allocations is not None:
        _fact(rt, "insurance_policy", policy, "building_allocations", allocations)
    if carrier:
        _fact(rt, "insurance_policy", policy, "carrier", carrier)
    if number:
        _fact(rt, "insurance_policy", policy, "policy_number", number)


def _flood_short(rt, gate):
    result = _g05(rt) if gate == "G-05" else _g06(rt)
    return [item for item in result.blockers if item.code == f"{gate.replace('-', '')}_FLOOD_COVERAGE_SHORT"]


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
@pytest.mark.parametrize("split,duplicate", [(False, False), (True, False), (False, True)])
@pytest.mark.parametrize(
    "allocations",
    [
        {"B1": "50000.00", "B2": "50000.00", "B3": "50000.00"},
        {"B1": "100000.00", "B2": "25000.00", "B3": "25000.00"},
    ],
)
def test_flood_loan_minimum_once_with_each_building_covered(consummated, gate, split, duplicate, allocations):
    _designate(consummated, split=split, duplicate=duplicate)
    _policy(consummated, "P1", "150000.00", allocations)
    assert _flood_short(consummated, gate) == []
    if gate == "G-06":
        from los.deadlines.engine import sync
        from los.deadlines.flood_sibling_evidence import ready_insurance_duties, record_insurance

        sync(consummated, APP)
        for item in ready_insurance_duties(consummated, APP):
            record_insurance(consummated, APP, item["deadline_id"], by="setup", note="Verified policy allocation")
        assert "G06_FLOOD_POLICY_NOT_IN_FORCE" not in {item.code for item in _g06(consummated).blockers}


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_unscoped_legacy_policies_only_apply_to_their_own_single_building(consummated, gate):
    _designate(consummated, split=True)
    buildings = [_building("B1"), _building("B2", "C2"), _building("B3", "C3")]
    for link in (LINK, "L2", "L3"):
        _determine(consummated, "AR-16", link, "designated_loan", required_coverage="150000.00", buildings=buildings)
    for index, collateral in enumerate((COLLATERAL, "C2", "C3"), 1):
        policy = f"LEGACY-{index}"
        _row(consummated, "insurance_policy", policy, collateral_id=collateral)
        _fact(consummated, "insurance_policy", policy, "building_coverage", Decimal("50000.00"))
        _fact(consummated, "insurance_policy", policy, "effective_date", date(2027, 1, 1))
        _fact(consummated, "insurance_policy", policy, "expiry_date", date(2028, 1, 1))
    assert _flood_short(consummated, gate) == []


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_duplicate_physical_building_uses_each_actual_link_for_legacy_policy(consummated, gate):
    _designate(consummated, split=True)
    _fact(consummated, "structure", "B2", "physical_building_id", "B1")
    alias = {**_building("B1"), "link_ids": [LINK, "L2"]}
    buildings = [alias, _building("B3", "C3")]
    for link in (LINK, "L2", "L3"):
        _determine(consummated, "AR-16", link, "designated_loan", required_coverage="150000.00", buildings=buildings)
    for index, collateral in enumerate(("C2", "C3"), 1):
        policy = f"ALIASED-{index}"
        _row(consummated, "insurance_policy", policy, collateral_id=collateral)
        _fact(consummated, "insurance_policy", policy, "building_coverage", Decimal("75000.00"))
        _fact(consummated, "insurance_policy", policy, "effective_date", date(2027, 1, 1))
        _fact(consummated, "insurance_policy", policy, "expiry_date", date(2028, 1, 1))
    assert _flood_short(consummated, gate) == []


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
@pytest.mark.parametrize(
    "amount,allocations",
    [
        ("150000.00", {"B1": "150000.00"}),
        ("150000.00", {"B1": "149998.00", "B2": "1.00", "B3": "1.00"}),
        ("150000.00", {"B1": "50000.00", "B2": "50000.00", "B3": "49999.99"}),
        ("149999.99", {"B1": "50000.00", "B2": "50000.00", "B3": "50000.00"}),
        ("150000.00", None),
    ],
)
def test_flood_missing_building_or_short_or_unsupported_allocation_blocks(consummated, gate, amount, allocations):
    _designate(consummated)
    _policy(consummated, "P1", amount, allocations)
    assert len(_flood_short(consummated, gate)) == 1


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_duplicate_policy_identity_is_not_double_counted(consummated, gate):
    _designate(consummated)
    schedule = {"B1": "25000.00", "B2": "25000.00", "B3": "25000.00"}
    _policy(consummated, "P1", "75000.00", schedule, carrier="Carrier", number="123")
    _policy(consummated, "P2", "75000.00", schedule, carrier="Carrier", number="123")
    assert len(_flood_short(consummated, gate)) == 1


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_missing_form_blocks_even_after_generic_determination_event(consummated, gate):
    _determine(consummated, "AR-16", LINK, "determination_required")
    record_event(consummated, APP, "flood_determination_completed", by="setup")
    assert len(_flood_short(consummated, gate)) == 1


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
@pytest.mark.parametrize("other_status", ["designated_loan", "exempt"])
def test_flood_mixed_missing_form_and_other_building_needs_review(consummated, gate, other_status):
    _determine(
        consummated,
        "AR-16",
        LINK,
        "determination_required",
        buildings=[_building("B1", status=other_status), _building("B2", status="determination_required", cap=None)],
    )
    record_event(consummated, APP, "flood_determination_completed", by="setup")
    assert len(_flood_short(consummated, gate)) == 1


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_exempt_building_cannot_cover_a_required_building(consummated, gate):
    _designate(consummated)
    entries = [_building("B1"), _building("B2"), _building("B3", status="exempt", cap=None)]
    _determine(consummated, "AR-16", LINK, "designated_loan", required_coverage="150000.00", buildings=entries)
    _policy(consummated, "P1", "150000.00", {"B1": "100000.00", "B3": "50000.00"})
    assert len(_flood_short(consummated, gate)) == 1


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_missing_insurable_value_needs_review(consummated, gate):
    _designate(consummated)
    entries = [_building("B1"), _building("B2", cap=None), _building("B3")]
    _determine(consummated, "AR-16", LINK, "designated_loan", required_coverage="150000.00", buildings=entries)
    _policy(consummated, "P1", "150000.00", {"B1": "50000.00", "B2": "50000.00", "B3": "50000.00"})
    assert len(_flood_short(consummated, gate)) == 1


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_exempt_only_policy_does_not_block_supported_designated_coverage(consummated, gate):
    _designate(consummated, split=True)
    buildings = [_building("B1"), _building("B2", "C2"), _building("B3", "C3", status="exempt", cap=None)]
    for link in (LINK, "L2"):
        _determine(consummated, "AR-16", link, "designated_loan", required_coverage="150000.00", buildings=buildings)
    _determine(consummated, "AR-16", "L3", "exempt", buildings=buildings)
    _policy(consummated, "P1", "150000.00", {"B1": "75000.00", "B2": "75000.00"})
    _row(consummated, "insurance_policy", "EXEMPT", collateral_id="C3")
    _fact(consummated, "insurance_policy", "EXEMPT", "effective_date", date(2027, 1, 1))
    _fact(consummated, "insurance_policy", "EXEMPT", "expiry_date", date(2028, 1, 1))
    assert _flood_short(consummated, gate) == []


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_zero_balance_requires_origination_review(consummated, gate):
    _designate(consummated)
    buildings = [_building(f"B{i}") for i in (1, 2, 3)]
    _determine(consummated, "AR-16", LINK, "designated_loan", required_coverage="0.00", buildings=buildings)
    _policy(consummated, "P1", "0.03", {"B1": "0.01", "B2": "0.01", "B3": "0.01"})
    (blocker,) = _flood_short(consummated, gate)
    assert "zero balance" in blocker.text


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
@pytest.mark.parametrize(("policy_limit", "blocked"), [("150001.00", False), ("150000.00", True)])
def test_flood_policy_limit_includes_unrelated_schedule_entries(consummated, gate, policy_limit, blocked):
    _designate(consummated)
    schedule = {"B1": "50000.00", "B2": "50000.00", "B3": "50000.00", "OTHER-LOAN": "1.00"}
    _policy(consummated, "P1", policy_limit, schedule)
    assert bool(_flood_short(consummated, gate)) is blocked


@pytest.mark.spec("AR-16", "G-05", "G-06")
def test_flood_g05_checks_each_request_and_g06_checks_its_own_loan(consummated):
    _designate(consummated)
    _policy(consummated, "P1", "150000.00", {"B1": "50000.00", "B2": "50000.00", "B3": "50000.00"})
    _row(consummated, "credit_request", "OTHER-R", application_id=APP)
    _row(consummated, "collateral", "OTHER-C")
    _row(consummated, "structure", "OTHER-B", collateral_id="OTHER-C")
    _row(consummated, "collateral_link", "OTHER-L", credit_request_id="OTHER-R", collateral_id="OTHER-C")
    _determine(
        consummated,
        "AR-16",
        "OTHER-L",
        "designated_loan",
        required_coverage="50000.00",
        buildings=[_building("OTHER-B", "OTHER-C", cap="50000.00")],
    )
    assert len(_flood_short(consummated, "G-05")) == 1
    assert _flood_short(consummated, "G-06") == []
    _row(consummated, "insurance_policy", "OTHER-P", collateral_id="OTHER-C")
    _fact(consummated, "insurance_policy", "OTHER-P", "building_coverage", Decimal("50000.00"))
    _fact(consummated, "insurance_policy", "OTHER-P", "effective_date", date(2027, 1, 1))
    _fact(consummated, "insurance_policy", "OTHER-P", "expiry_date", date(2028, 1, 1))
    assert _flood_short(consummated, "G-05") == []


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_other_live_loan_on_same_building_requires_review(consummated, gate):
    _designate(consummated)
    _policy(consummated, "P1", "150000.00", {"B1": "50000.00", "B2": "50000.00", "B3": "50000.00"})
    _row(consummated, "credit_request", "OTHER-R", application_id=APP)
    _row(consummated, "collateral_link", "OTHER-L", credit_request_id="OTHER-R", collateral_id=COLLATERAL)
    _row(consummated, "loan", "OTHER-LOAN", credit_request_id="OTHER-R")
    assert any("another live loan or commitment shares" in blocker.text for blocker in _flood_short(consummated, gate))


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_combines_pledged_building_and_contents_once(consummated, gate):
    _designate(consummated)
    evidence = {
        "pledged": True,
        "building_id": "B1",
        "nfip_limit": "100000",
        "insurable_value": "100000",
        "reference": "contents evidence",
    }
    _fact(consummated, "credit_request", REQUEST, "flood_contents_collateral", evidence)
    _determine(
        consummated,
        "AR-16",
        LINK,
        "designated_loan",
        required_coverage="200000.00",
        buildings=[_building("B1", cap="250000.00")],
        contents={"building_id": "B1", "cap": "100000.00"},
    )
    _policy(consummated, "P1", "150000.00", {"B1": "150000.00"})
    _fact(consummated, "insurance_policy", "P1", "contents_coverage", Decimal("50000"))
    _fact(consummated, "insurance_policy", "P1", "flood_contents_building_id", "B1")
    assert _flood_short(consummated, gate) == []
    _fact(consummated, "insurance_policy", "P1", "contents_coverage", Decimal("0"))
    assert _flood_short(consummated, gate)
    _fact(consummated, "insurance_policy", "P1", "contents_coverage", Decimal("49999"))
    assert _flood_short(consummated, gate)
    _fact(consummated, "insurance_policy", "P1", "contents_coverage", Decimal("50000"))
    _fact(consummated, "insurance_policy", "P1", "flood_contents_building_id", "other-building")
    assert _flood_short(consummated, gate)


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_unmatched_or_changed_contents_does_not_complete_coverage(consummated, gate):
    _designate(consummated)
    record = {
        "pledged": True,
        "building_id": "B1",
        "nfip_limit": "100000",
        "insurable_value": "100000",
        "reference": "evidence",
    }
    _fact(consummated, "credit_request", REQUEST, "flood_contents_collateral", record)
    _determine(
        consummated,
        "AR-16",
        LINK,
        "designated_loan",
        required_coverage="200000.00",
        buildings=[_building("B1", cap="250000.00")],
        contents={"building_id": "B1", "cap": "100000.00"},
    )
    _policy(consummated, "P1", "200000.00", {"B1": "200000.00"})
    assert _flood_short(consummated, gate)  # Building insurance alone does not cover pledged contents.
    _fact(consummated, "insurance_policy", "P1", "contents_coverage", Decimal("50000"))
    _fact(consummated, "insurance_policy", "P1", "flood_contents_building_id", "B1")
    assert not _flood_short(consummated, gate)
    _fact(consummated, "credit_request", REQUEST, "flood_contents_collateral", {**record, "insurable_value": "80000"})
    assert _flood_short(consummated, gate)  # The determination captured the previous cap.


@pytest.mark.spec("AR-16", "G-05", "G-06", "162")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_flood_private_policy_needs_documented_staff_acceptance(consummated, gate):
    _designate(consummated)
    _policy(consummated, "P1", "150000.00", {"B1": "50000", "B2": "50000", "B3": "50000"})
    _fact(consummated, "insurance_policy", "P1", "policy_kind", "private")
    _fact(consummated, "insurance_policy", "P1", "private_policy_basis", "mandatory_acceptance_reviewed")
    assert _flood_short(consummated, gate)
    names = (
        "policy_kind",
        "private_policy_basis",
        "building_coverage",
        "building_allocations",
        "effective_date",
        "expiry_date",
        "coverage_type",
        "contents_coverage",
        "flood_contents_building_id",
        "carrier",
        "policy_number",
    )
    versions = {
        name: fact.fact_id if (fact := consummated.store.get("insurance_policy", "P1", name)) else None
        for name in names
    }
    assessment = {
        "policy_id": "P1",
        "basis": "mandatory_acceptance_reviewed",
        "reference": "review-1",
        "reviewed_by": "reviewer",
        "accepted": True,
        "fact_versions": versions,
    }
    _fact(consummated, "insurance_policy", "P1", "flood_private_acceptance", assessment)
    assert not _flood_short(consummated, gate)
    _fact(consummated, "insurance_policy", "P1", "building_coverage", Decimal("160000"))
    assert _flood_short(consummated, gate)


@pytest.mark.spec("AR-16", "G-05", "G-06")
@pytest.mark.parametrize("gate", ["G-05", "G-06"])
def test_contents_only_policy_with_zero_building_coverage_can_contribute(consummated, gate):
    _designate(consummated)
    evidence = {
        "pledged": True,
        "building_id": "B1",
        "nfip_limit": "100000",
        "insurable_value": "100000",
        "reference": "evidence",
    }
    _fact(consummated, "credit_request", REQUEST, "flood_contents_collateral", evidence)
    _determine(
        consummated,
        "AR-16",
        LINK,
        "designated_loan",
        required_coverage="200000.00",
        buildings=[_building("B1", cap="250000.00")],
        contents={"building_id": "B1", "cap": "100000.00"},
    )
    _policy(consummated, "BUILDING", "150000.00", {"B1": "150000.00"})
    _policy(consummated, "CONTENTS", "0.00", {"B1": "0.00"})
    _fact(consummated, "insurance_policy", "CONTENTS", "contents_coverage", Decimal("50000"))
    _fact(consummated, "insurance_policy", "CONTENTS", "flood_contents_building_id", "B1")
    assert not _flood_short(consummated, gate)


def test_unrelated_private_policy_does_not_block_designated_building(consummated):
    _designate(consummated)
    _policy(consummated, "P1", "150000", {"B1": "50000", "B2": "50000", "B3": "50000"})
    _row(consummated, "collateral", "OTHER-C")
    _row(consummated, "collateral_link", "OTHER-L", credit_request_id=REQUEST, collateral_id="OTHER-C")
    _determine(consummated, "AR-16", "OTHER-L", "not_in_sfha")
    _row(consummated, "insurance_policy", "OTHER-P", collateral_id="OTHER-C")
    _fact(consummated, "insurance_policy", "OTHER-P", "policy_kind", "private")
    _fact(consummated, "insurance_policy", "OTHER-P", "building_coverage", Decimal("100"))
    _fact(consummated, "insurance_policy", "OTHER-P", "effective_date", date(2027, 1, 1))
    _fact(consummated, "insurance_policy", "OTHER-P", "expiry_date", date(2028, 1, 1))
    assert not _flood_short(consummated, "G-05")
