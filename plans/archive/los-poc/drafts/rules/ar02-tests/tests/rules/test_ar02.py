"""AR-02 dwelling flags. Each test changes one thing in the usual context: a site-built single home."""

import pytest

import los.rules  # noqa: F401
from los.rules.base import RULES, RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-02")

NOT_REAL_ESTATE_TYPES = [
    "equipment",
    "livestock",
    "crops",
    "inventory",
    "receivables",
    "securities",
    "government_guarantee",
    "stock_in_institution",
]


def context(structures=("Y",), **overrides):
    """One collateral C1. Each item of `structures` is the `residential_use` of one structure.

    A keyword override replaces a collateral fact. The value None removes the fact.
    """
    collateral = {
        "collateral_type": "dwelling_1_4",
        "residential_units": 1,
        "occupancy": "principal_residence",
        "has_structure": "Y",
        "attached_to_real_property": "Y",
    }
    collateral.update(overrides)
    facts = {("collateral", "C1"): {name: value for name, value in collateral.items() if value is not None}}
    ids = []
    for number, residential_use in enumerate(structures, start=1):
        ids.append(f"S{number}")
        facts[("structure", f"S{number}")] = {"structure_kind": "building", "residential_use": residential_use}
    return RuleContext.for_test(facts=facts, children={("collateral", "C1", "structure"): ids})


def flags(reg_b, reg_c, reg_z, flood):
    return {
        "dwelling_reg_b": reg_b,
        "dwelling_reg_c": reg_c,
        "principal_dwelling_reg_z": reg_z,
        "residential_improved_real_estate_flood": flood,
    }


def test_the_rule_is_registered_for_a_collateral():
    assert RULES["AR-02"].subject == "collateral"
    assert RULES["AR-02"].depends_on == ()


def test_a_site_built_single_home_that_the_borrower_occupies_has_all_four_flags():
    result = evaluate("AR-02", context(), "C1")
    assert result.outcome == "dwelling"
    assert result.details == flags(True, True, True, True)
    assert result.cites


def test_a_5_unit_building_is_a_reg_c_dwelling_but_not_a_reg_b_dwelling():
    result = evaluate("AR-02", context(collateral_type="multifamily", residential_units=5), "C1")
    assert result.outcome == "dwelling"
    assert result.details == flags(False, True, False, True)


def test_a_4_unit_building_is_a_reg_b_and_a_reg_c_dwelling():
    result = evaluate("AR-02", context(residential_units=4), "C1")
    assert result.outcome == "dwelling"
    assert result.details == flags(True, True, True, True)


def test_a_manufactured_home_not_attached_to_real_property_has_no_flood_flag():
    ctx = context(collateral_type="manufactured_home", attached_to_real_property="N")
    result = evaluate("AR-02", ctx, "C1")
    assert result.outcome == "dwelling"
    assert result.details["dwelling_reg_b"] is True
    assert result.details["dwelling_reg_c"] is True
    assert result.details["residential_improved_real_estate_flood"] is False


def test_a_farm_with_a_farmhouse_is_a_reg_b_dwelling():
    ctx = context(structures=("Y", "N"), collateral_type="farm_real_estate", residential_units=1)
    result = evaluate("AR-02", ctx, "C1")
    assert result.outcome == "dwelling"
    assert result.details == flags(True, True, True, True)


def test_bare_land_with_0_units_is_not_a_dwelling():
    ctx = context(
        structures=(),
        collateral_type="unimproved_land",
        residential_units=0,
        occupancy="not_a_dwelling",
        has_structure="N",
    )
    result = evaluate("AR-02", ctx, "C1")
    assert result.outcome == "not_a_dwelling"
    assert result.details == flags(False, False, False, False)


@pytest.mark.parametrize("collateral_type", NOT_REAL_ESTATE_TYPES)
def test_a_type_that_is_not_real_estate_is_not_a_dwelling_and_reads_nothing_more(collateral_type):
    ctx = context(collateral_type=collateral_type)
    result = evaluate("AR-02", ctx, "C1")
    assert result.outcome == "not_a_dwelling"
    assert result.details == flags(False, False, False, False)
    assert set(ctx.facts_read) == {"collateral:C1:collateral_type"}


def test_equipment_with_no_other_fact_is_not_a_dwelling():
    ctx = context(
        structures=(),
        collateral_type="equipment",
        residential_units=None,
        occupancy=None,
        has_structure=None,
        attached_to_real_property=None,
    )
    result = evaluate("AR-02", ctx, "C1")
    assert result.outcome == "not_a_dwelling"
    assert result.missing_facts == ()


def test_an_investment_home_is_not_a_principal_dwelling():
    result = evaluate("AR-02", context(occupancy="investment"), "C1")
    assert result.outcome == "dwelling"
    assert result.details == flags(True, True, False, True)


@pytest.mark.parametrize(
    "attribute", ["collateral_type", "residential_units", "occupancy", "has_structure"]
)
def test_a_missing_required_fact_is_indeterminate_and_names_the_fact(attribute):
    result = evaluate("AR-02", context(**{attribute: None}), "C1")
    assert result.outcome == "indeterminate"
    assert result.missing_facts == (f"collateral:C1:{attribute}",)


def test_an_unknown_has_structure_is_indeterminate():
    result = evaluate("AR-02", context(has_structure="Unknown"), "C1")
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("collateral:C1:has_structure",)


@pytest.mark.parametrize(
    ("units", "reg_b", "reg_c"),
    [(0, False, False), (1, True, True), (4, True, True), (5, False, True)],
)
def test_the_unit_count_boundaries(units, reg_b, reg_c):
    # No structure, so that only the unit count decides the Reg B and Reg C flags.
    ctx = context(structures=(), residential_units=units, has_structure="N")
    result = evaluate("AR-02", ctx, "C1")
    assert result.details["dwelling_reg_b"] is reg_b
    assert result.details["dwelling_reg_c"] is reg_c


@pytest.mark.parametrize(
    ("occupancy", "principal"),
    [
        ("principal_residence", True),
        ("second_residence", False),
        ("investment", False),
        ("not_a_dwelling", False),
    ],
)
def test_only_a_principal_residence_is_a_principal_dwelling(occupancy, principal):
    result = evaluate("AR-02", context(occupancy=occupancy), "C1")
    assert result.details["principal_dwelling_reg_z"] is principal
    assert result.details["dwelling_reg_b"] is True


def test_a_principal_residence_in_a_5_unit_building_is_not_a_reg_z_principal_dwelling():
    ctx = context(collateral_type="multifamily", residential_units=5, occupancy="principal_residence")
    result = evaluate("AR-02", ctx, "C1")
    assert result.details["principal_dwelling_reg_z"] is False


def test_no_structure_gives_no_flood_flag():
    result = evaluate("AR-02", context(structures=(), has_structure="N"), "C1")
    assert result.outcome == "dwelling"
    assert result.details == flags(True, True, True, False)


def test_residential_units_are_enough_for_the_flood_flag_without_structure_rows():
    result = evaluate("AR-02", context(structures=(), has_structure="Y"), "C1")
    assert result.details["residential_improved_real_estate_flood"] is True


def test_a_farm_with_only_a_barn_is_not_a_dwelling():
    ctx = context(
        structures=("N",),
        collateral_type="farm_real_estate",
        residential_units=0,
        occupancy="not_a_dwelling",
    )
    result = evaluate("AR-02", ctx, "C1")
    assert result.outcome == "not_a_dwelling"
    assert result.details == flags(False, False, False, False)
