"""Flood coverage is assessed once for all buildings of a credit request."""

from decimal import Decimal

import pytest

from los.rules.base import Result, RuleContext, evaluate
from tests.rules.test_ar16 import PARAMS

pytestmark = pytest.mark.spec("AR-16", "160")


def context(*, duplicate=False, outstanding=None, missing_value=False, reverse=False):
    facts = {("credit_request", "R"): {"note_amount": Decimal("150000"), "term_months": 360}}
    if outstanding is not None:
        facts[("credit_request", "R")]["outstanding_principal_balance"] = Decimal(outstanding)
    children = {("credit_request", "R", "collateral_link"): ["L1", "L2", "L3"]}
    parents, outcomes = {}, {("AR-01", "R"): "consumer"}
    for i in range(1, 4):
        collateral, link, structure, form = f"C{i}", f"L{i}", f"S{i}", f"F{i}"
        parents[("collateral_link", link, "credit_request")] = "R"
        parents[("collateral_link", link, "collateral")] = collateral
        facts[("collateral_link", link)] = {"lien_position": 1}
        facts[("collateral", collateral)] = {"has_structure": "Y", "residential_units": 0, "collateral_type": "land"}
        facts[("structure", structure)] = {
            "residential_units": 0,
            "residential_use": "N",
            "insurable_value": Decimal("100000"),
        }
        if duplicate and i == 3:
            facts[("structure", structure)]["physical_building_id"] = "S1"
        if missing_value and i == 2:
            del facts[("structure", structure)]["insurable_value"]
        facts[("flood_determination", form)] = {
            "structure_id": structure,
            "in_sfha": "Y",
            "community_participates": "Y",
        }
        children[("collateral", collateral, "structure")] = [structure]
        children[("collateral", collateral, "flood_determination")] = [form]
        outcomes[("AR-02", collateral)] = Result("flags_set", details={"residential_improved_real_estate_flood": False})
    if reverse:
        children[("credit_request", "R", "collateral_link")].reverse()
    return RuleContext.for_test(facts=facts, children=children, parents=parents, outcomes=outcomes, params=PARAMS)


def test_three_buildings_across_links_share_one_loan_cap():
    results = [evaluate("AR-16", context(), link) for link in ("L1", "L2", "L3")]
    assert all(result.outcome == "designated_loan" for result in results)
    assert {result.details["required_coverage"] for result in results} == {"150000.00"}
    assert [item["building_id"] for item in results[0].details["buildings"]] == ["S1", "S2", "S3"]
    assert evaluate("AR-16", context(reverse=True), "L1").details["buildings"] == results[0].details["buildings"]


def test_duplicate_identity_counts_once_and_conflicting_identity_needs_review():
    result = evaluate("AR-16", context(duplicate=True, outstanding="300000"), "L3")
    assert result.details["required_coverage"] == "200000.00"
    assert len(result.details["buildings"]) == 2
    ctx = context(duplicate=True)
    ctx._source._facts[("structure", "S3")]["insurable_value"] = Decimal("50000")
    assert evaluate("AR-16", ctx, "L1").outcome == "indeterminate"


def test_missing_insurable_value_does_not_establish_coverage():
    result = evaluate("AR-16", context(missing_value=True), "L1")
    assert result.outcome == "indeterminate"
    assert "structure:S2:insurable_value" in result.missing_facts
    assert result.details["notice_required"] is True


def test_explicit_zero_balance_is_not_an_unknown_value():
    result = evaluate("AR-16", context(outstanding="0"), "L1")
    assert result.details["required_coverage"] == "0.00"
    assert result.details["balance_basis"] == "outstanding_principal_balance"


def test_unknown_outstanding_balance_does_not_fall_back_to_note_amount():
    ctx = context()
    ctx._source._facts[("credit_request", "R")]["outstanding_principal_balance"] = "Unknown"
    result = evaluate("AR-16", ctx, "L1")
    assert result.outcome == "indeterminate"
    assert "credit_request:R:outstanding_principal_balance" in result.missing_facts


def test_unknown_units_and_zero_insurable_value_require_review():
    ctx = context()
    ctx._source._facts[("structure", "S1")]["residential_units"] = "Unknown"
    assert evaluate("AR-16", ctx, "L1").outcome == "indeterminate"
    ctx = context()
    ctx._source._facts[("structure", "S1")]["insurable_value"] = Decimal(0)
    assert evaluate("AR-16", ctx, "L1").outcome == "indeterminate"


def test_missing_sibling_form_does_not_hide_known_flood_notice():
    ctx = context()
    ctx._source._children[("collateral", "C2", "flood_determination")] = []
    result = evaluate("AR-16", ctx, "L1")
    assert result.outcome == "determination_required"
    assert result.details["notice_required"] is True
    assert result.details["local_buildings"][0]["structure_id"] == "S1"
