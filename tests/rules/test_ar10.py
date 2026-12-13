"""AR-10 eligibility class. The tests follow the rows of the specification table and the step file."""

from decimal import Decimal

import pytest

import los.rules  # noqa: F401
from los.rules.base import RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-10")

DETAIL_KEYS = {"party_id", "finance_scope", "path", "denial_reason"}

PARAMS = {
    "rural_area_max_population": 2500,
    "farm_related_service_income_pct": Decimal("50"),
    "pm_majority_ownership_pct": Decimal("50"),
    "pm_minority_ownership_pct": Decimal("25"),
    "pm_minority_throughput_pct": Decimal("20"),
}

# An individual US citizen who passes the person test and no class test. Each test changes one thing.
PARTY = {
    "party_kind": "individual",
    "citizenship_status": "us_citizen",
    "owns_agricultural_land": "N",
    "produces_agricultural_products": "N",
    "furnishes_farm_related_services": "N",
    "other_fcs_rural_home_loan": "N",
}

# A legal entity formed under state law. A value of None removes the fact.
ENTITY = {"party_kind": "legal_entity", "citizenship_status": None, "formation_jurisdiction": "us_state"}

# A collateral that passes the rural home test.
RURAL_HOME = {
    "residential_units": 1,
    "occupancy": "principal_residence",
    "population_of_place": 2500,
    "moderately_priced": "Y",
}


def test_a_rural_home_without_a_unit_count_is_indeterminate():
    result = run(context(collateral={k: v for k, v in RURAL_HOME.items() if k != "residential_units"}))
    assert result.outcome == "indeterminate"
    assert "collateral:C1:residential_units" in result.missing_facts


def context(*, collateral=None, **changes):
    """One application APP1, principal applicant P1, one credit request CR1, and one collateral C1 if given.

    Each keyword sets a fact of party P1. A value of None removes the fact.
    """
    party = dict(PARTY)
    for name, value in changes.items():
        if value is None:
            party.pop(name, None)
        else:
            party[name] = value
    facts = {
        ("application", "APP1"): {"notice_recipient_party_id": "P1"},
        ("application_party", "AP1"): {"role": "applicant"},
        ("party", "P1"): party,
    }
    children = {
        ("application", "APP1", "application_party"): ["AP1"],
        ("application", "APP1", "credit_request"): ["CR1"],
    }
    parents = {
        ("application_party", "AP1", "party"): "P1",
        ("application_party", "AP1", "application"): "APP1",
        ("credit_request", "CR1", "application"): "APP1",
    }
    if collateral is not None:
        facts[("collateral", "C1")] = dict(collateral)
        children[("credit_request", "CR1", "collateral_link")] = ["CL1"]
        parents[("collateral_link", "CL1", "collateral")] = "C1"
        parents[("collateral_link", "CL1", "credit_request")] = "CR1"
    return RuleContext.for_test(facts=facts, children=children, parents=parents, params=PARAMS)


def pm(*, direct="N", ownership="0", control="N", throughput="0", representation="N"):
    """The five processing or marketing facts. The defaults fail every path."""
    return {
        "pm_direct_extension_of_eligible_operation": direct,
        "pm_eligible_ownership_pct": Decimal(ownership),
        "pm_eligible_voting_or_management_control": control,
        "pm_throughput_supplied_pct": Decimal(throughput),
        "pm_board_or_management_representation": representation,
    }


def direct_proof(**changes):
    return {
        "reference": "assessment-1",
        "eligible_borrower_id": "P2",
        "borrower_operation_id": "OP1",
        "created_for_borrower_and_would_not_exist_without": True,
        "supports_borrower_through_value_added": True,
        "functionally_integrated": True,
        "regular_receipt": True,
        "borrower_share_of_operation_throughput": "0.20",
        "operation_share_of_borrower_output": "0.10",
        **changes,
    }


def run(ctx):
    return evaluate("AR-10", ctx, "APP1")


def assert_ineligible(result):
    assert result.outcome == "ineligible"
    assert result.details["denial_reason"] == "ineligible_borrower_part_613"
    assert result.details["party_id"] == "P1"


# (1) Farmer, rancher or aquatic producer: an individual.


def test_a_citizen_who_owns_agricultural_land_is_a_farmer():
    result = run(context(owns_agricultural_land="Y"))
    assert result.outcome == "farmer_rancher_aquatic"
    assert set(result.details) == DETAIL_KEYS
    assert result.details["party_id"] == "P1"
    assert result.details["path"] == "owns_agricultural_land"
    assert not result.details["finance_scope"]
    assert not result.details["denial_reason"]


@pytest.mark.parametrize("status", ["us_citizen", "permanent_resident", "qualifying_visa"])
def test_each_qualifying_citizenship_status_passes_the_person_test(status):
    assert run(context(citizenship_status=status, owns_agricultural_land="Y")).outcome == "farmer_rancher_aquatic"


def test_owning_land_is_enough_without_a_production_fact():
    result = run(context(owns_agricultural_land="Y", produces_agricultural_products=None))
    assert result.outcome == "farmer_rancher_aquatic"


def test_production_decides_when_land_ownership_is_unknown():
    result = run(context(owns_agricultural_land="Unknown", produces_agricultural_products="Y"))
    assert result.outcome == "farmer_rancher_aquatic"


def test_the_farmer_result_cites_part_613():
    result = run(context(owns_agricultural_land="Y"))
    assert any("613.3000" in cite for cite in result.cites)


# (2) Farmer: a legal entity. A foreign entity fails the person test.


def test_an_llc_formed_under_state_law_that_produces_is_a_farmer():
    result = run(context(**ENTITY, produces_agricultural_products="Y"))
    assert result.outcome == "farmer_rancher_aquatic"
    assert result.details["party_id"] == "P1"


@pytest.mark.parametrize("jurisdiction", ["us_federal", "us_state", "tribal"])
def test_each_qualifying_formation_jurisdiction_passes_the_person_test(jurisdiction):
    changes = {**ENTITY, "formation_jurisdiction": jurisdiction}
    assert run(context(**changes, produces_agricultural_products="Y")).outcome == "farmer_rancher_aquatic"


def test_a_foreign_entity_is_ineligible():
    changes = {**ENTITY, "formation_jurisdiction": "foreign"}
    assert_ineligible(run(context(**changes, produces_agricultural_products="Y")))


# (3) Person test of an individual.


def test_an_individual_with_other_citizenship_is_ineligible():
    assert_ineligible(run(context(citizenship_status="other", owns_agricultural_land="Y")))


# (4) Processing or marketing: each path of 12 CFR 613.3010(a), and a case that fails all.


@pytest.mark.parametrize(
    ("facts", "path"),
    [
        (
            {**pm(direct="Y", ownership="0.10"), "pm_direct_extension_assessment": direct_proof()},
            "pm_direct_extension",
        ),
        (pm(ownership="0.51", throughput="0.01"), "pm_majority_owned"),
        (pm(ownership="0.40", control="Y", throughput="0.01"), "pm_minority_with_control"),
        (pm(ownership="0.25", throughput="0.20", representation="Y"), "pm_25_20_representation"),
    ],
)
def test_each_processing_or_marketing_path(facts, path):
    result = run(context(**ENTITY, **facts))
    assert result.outcome == "processing_marketing"
    assert set(result.details) == DETAIL_KEYS
    assert result.details["path"] == path
    assert not result.details["denial_reason"]


def test_processing_or_marketing_with_ownership_below_25_percent_fails_all_paths():
    facts = pm(ownership="0.24", throughput="0.50", representation="Y")
    assert_ineligible(run(context(**ENTITY, **facts)))


# (5) Boundaries of the processing or marketing paths.


def test_ownership_of_exactly_half_with_control_qualifies():
    result = run(context(**ENTITY, **pm(ownership="0.50", control="Y", throughput="0.01")))
    assert result.outcome == "processing_marketing"
    assert result.details["path"] == "pm_minority_with_control"


def test_ownership_of_exactly_half_without_control_is_not_a_majority():
    assert_ineligible(run(context(**ENTITY, **pm(ownership="0.50"))))


@pytest.mark.parametrize(("throughput", "outcome"), [("0.19", "ineligible"), ("0.20", "processing_marketing")])
def test_the_20_percent_throughput_boundary(throughput, outcome):
    facts = pm(ownership="0.30", throughput=throughput, representation="Y")
    assert run(context(**ENTITY, **facts)).outcome == outcome


def test_no_processing_or_marketing_fact_is_not_a_missing_fact():
    result = run(context(**ENTITY))
    assert_ineligible(result)
    assert result.missing_facts == ()


# (6) Farm-related service business.


@pytest.mark.parametrize(
    ("share", "scope"),
    [("0.50", "service_activities_only"), ("0.51", "all_farm_related_activities")],
)
def test_farm_related_service_scope_follows_the_income_share(share, scope):
    facts = {"furnishes_farm_related_services": "Y", "farm_related_service_income_share": Decimal(share)}
    result = run(context(**ENTITY, **facts))
    assert result.outcome == "farm_related_service"
    assert set(result.details) == DETAIL_KEYS
    assert result.details["finance_scope"] == scope
    assert not result.details["denial_reason"]


def test_an_absent_service_fact_is_not_this_class():
    result = run(context(furnishes_farm_related_services=None))
    assert_ineligible(result)
    assert result.missing_facts == ()


# (7) Rural home.


def test_a_rural_home_at_the_population_limit_qualifies():
    result = run(context(collateral=RURAL_HOME))
    assert result.outcome == "rural_home"
    assert set(result.details) == DETAIL_KEYS
    assert result.details["party_id"] == "P1"
    assert not result.details["finance_scope"]
    assert not result.details["denial_reason"]


@pytest.mark.parametrize(
    "change",
    [
        {"population_of_place": 2501},
        {"moderately_priced": "N"},
        {"residential_units": 2},
        {"occupancy": "second_residence"},
    ],
)
def test_a_collateral_that_fails_the_rural_home_test(change):
    assert_ineligible(run(context(collateral={**RURAL_HOME, **change})))


def test_another_fcs_rural_home_loan_fails():
    assert_ineligible(run(context(collateral=RURAL_HOME, other_fcs_rural_home_loan="Y")))


def test_a_legal_entity_can_not_have_a_rural_home_loan():
    assert_ineligible(run(context(**ENTITY, collateral=RURAL_HOME)))


# (8) No test passes.


def test_no_test_passes_gives_ineligible_with_the_denial_reason():
    result = run(context())
    assert_ineligible(result)
    assert set(result.details) == DETAIL_KEYS
    assert result.missing_facts == ()


# (9) Unknown and missing facts.


def test_unknown_land_ownership_and_no_production_fact_is_indeterminate():
    result = run(context(owns_agricultural_land="Unknown", produces_agricultural_products=None))
    assert result.outcome == "indeterminate"
    assert result.missing_facts
    assert set(result.missing_facts) <= {
        "party:P1:owns_agricultural_land",
        "party:P1:produces_agricultural_products",
    }


def test_no_land_and_unknown_production_is_indeterminate():
    result = run(context(produces_agricultural_products="Unknown"))
    assert result.outcome == "indeterminate"


def test_a_missing_party_kind_is_indeterminate_and_names_the_fact():
    result = run(context(party_kind=None))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("party:P1:party_kind",)


def test_a_missing_citizenship_status_is_indeterminate_and_names_the_fact():
    result = run(context(citizenship_status=None, owns_agricultural_land="Y"))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("party:P1:citizenship_status",)


# The principal applicant (architecture section 9).


def test_without_a_notice_recipient_the_first_applicant_row_is_the_principal():
    ctx = RuleContext.for_test(
        facts={
            ("application_party", "AP1"): {"role": "guarantor"},
            ("application_party", "AP2"): {"role": "applicant"},
            ("party", "P1"): {**PARTY, "owns_agricultural_land": "Y"},
            ("party", "P2"): {"party_kind": "legal_entity", "formation_jurisdiction": "foreign"},
        },
        children={
            ("application", "APP1", "application_party"): ["AP1", "AP2"],
            ("application", "APP1", "credit_request"): ["CR1"],
        },
        parents={
            ("application_party", "AP1", "party"): "P2",
            ("application_party", "AP2", "party"): "P1",
            ("credit_request", "CR1", "application"): "APP1",
        },
        params=PARAMS,
    )
    result = run(ctx)
    assert result.outcome == "farmer_rancher_aquatic"
    assert result.details["party_id"] == "P1"


@pytest.mark.parametrize("ownership,control", [("0.51", "N"), ("0.40", "Y")])
def test_processing_ownership_or_control_with_zero_throughput_does_not_qualify(ownership, control):
    facts = pm(ownership=ownership, control=control, throughput="0")
    result = run(context(**ENTITY, **facts))
    assert result.outcome != "processing_marketing"


@pytest.mark.parametrize("ownership,control", [("0.51", "N"), ("0.40", "Y")])
def test_processing_ownership_or_control_with_missing_throughput_is_indeterminate(ownership, control):
    facts = pm(ownership=ownership, control=control)
    facts["pm_throughput_supplied_pct"] = None
    result = run(context(**ENTITY, **facts))
    assert result.outcome == "indeterminate"
    assert "party:P1:pm_throughput_supplied_pct" in result.missing_facts


@pytest.mark.parametrize("field", ["moderately_priced", "occupancy", "population_of_place"])
def test_rural_home_missing_property_fact_does_not_become_a_denial(field):
    result = run(context(collateral={k: v for k, v in RURAL_HOME.items() if k != field}))
    assert result.outcome == "indeterminate"
    assert f"collateral:C1:{field}" in result.missing_facts


def test_rural_home_unknown_moderate_price_does_not_become_a_denial():
    result = run(context(collateral={**RURAL_HOME, "moderately_priced": "Unknown"}))
    assert result.outcome == "indeterminate"


@pytest.mark.parametrize(
    "proof", [None, direct_proof(borrower_share_of_operation_throughput=None, operation_share_of_borrower_output=None)]
)
def test_direct_extension_needs_supporting_assessment(proof):
    result = run(context(**ENTITY, **pm(direct="Y"), pm_direct_extension_assessment=proof))
    assert result.outcome == "indeterminate"
    assert "party:P1:pm_direct_extension_assessment" in result.missing_facts


def test_direct_extension_negative_integration_does_not_qualify():
    result = run(
        context(**ENTITY, **pm(direct="Y"), pm_direct_extension_assessment=direct_proof(functionally_integrated=False))
    )
    assert result.outcome == "ineligible"


def test_direct_extension_can_qualify_by_borrower_output_share():
    proof = direct_proof(borrower_share_of_operation_throughput="0.19", operation_share_of_borrower_output="0.50")
    assert (
        run(context(**ENTITY, **pm(direct="Y"), pm_direct_extension_assessment=proof)).outcome == "processing_marketing"
    )


def test_proven_other_path_does_not_need_direct_extension_assessment():
    assert (
        run(context(**ENTITY, **pm(direct="Y", ownership="0.51", throughput="0.01"))).details["path"]
        == "pm_majority_owned"
    )


def test_individual_cannot_use_entity_only_processing_path():
    proof = direct_proof()
    result = run(context(**pm(direct="Y"), pm_direct_extension_assessment=proof))
    assert result.outcome != "processing_marketing"
