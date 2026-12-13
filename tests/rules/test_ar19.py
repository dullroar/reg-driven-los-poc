"""AR-19 HVCRE exposure.

The usual context is a construction loan for a commercial facility that is an HVCRE exposure: amount 2000000.00,
closing on 2027-03-01, as-completed value 4000000.00, 500000.00 contributed (12.5 percent, under 15 percent).
Each test changes one thing and says which row of the rule it proves.
"""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

import los.rules  # noqa: F401
from los.rules.base import RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-19")

DETAIL_KEYS = {"exclusion", "risk_weight_pct", "contributed_capital_pct", "transaction_date"}

PARAMS = {
    "hvcre_start_date": date(2025, 1, 1),
    "hvcre_small_loan_exclusion": Decimal("500000.00"),
    "hvcre_contributed_capital_pct": Decimal("15"),
    "hvcre_risk_weight_pct": Decimal("150"),
    "hvcre_dwelling_share_min_pct": Decimal("50"),
    "hvcre_ltv_commercial_construction_pct": Decimal("80"),
}

CREDIT_REQUEST = {
    "requested_amount": Decimal("2000000.00"),
    "expected_closing_date": date(2027, 3, 1),
    "adc_for_income_producing_property": "Y",
    "dwelling_share_of_collateral_value": Decimal("0.0000"),
    "cash_flow_supports_permanent_financing": "N",
    "ltv_within_supervisory_limit": "Y",
    "as_completed_value": Decimal("4000000.00"),
    "borrower_contributed_capital": Decimal("500000.00"),
    "contribution_before_first_advance": "Y",
    "capital_retention_required_by_contract": "Y",
    "hvcre_capital_evidence": {
        "application_id": "APP1",
        "credit_request_id": "CR1",
        "collateral_id": "C1",
        "valuation_id": "V1",
        "appraisal_for_extension": True,
        "project_category": "commercial_construction",
        "lien_basis": "all_senior_and_subject_liens",
        "total_liens": "2000000",
        "loan_amount": "2000000",
        "appraised_value": "4000000",
        "as_of_date": "2027-03-01",
        "attested_by": "officer",
        "document_id": "D1",
    },
}

COLLATERAL = {
    "collateral_type": "commercial_real_estate",
    "agricultural_land": "N",
    "income_producing": "N",
    "residential_units": 0,
}

REPAYMENT_SOURCE = {
    "depends_on_collateral_sale": "Y",
    "depends_on_refinancing": "N",
    "depends_on_future_income_of_property": "Y",
    "depends_on_real_estate_rental": "N",
}


def changed(base, changes):
    """Apply the changes to a copy of the base row. A value of None removes the fact."""
    row = {**base, **(changes or {})}
    return {name: value for name, value in row.items() if value is not None}


def context(
    *,
    credit_request=None,
    collaterals=None,
    sources=None,
    uses=("other",),
    purpose="business_commercial",
    params=None,
    as_of=date(2027, 3, 1),
):
    """One credit request CR1 of application APP1.

    collaterals: one dict of changes for each linked collateral (C1, C2, ...); the default is one usual collateral.
    sources: one dict of changes for each repayment source (RS1, ...); the default is one usual source.
    uses: the use of proceeds of each purpose allocation row (PA1, ...).
    purpose: the AR-01 outcome of CR1, or None when AR-01 has no result.
    """
    collaterals = [{}] if collaterals is None else collaterals
    sources = [{}] if sources is None else sources
    facts = {("credit_request", "CR1"): changed(CREDIT_REQUEST, credit_request)}
    links, source_ids, allocation_ids = [], [], []
    parents = {("credit_request", "CR1", "application"): "APP1"}
    for number, collateral in enumerate(collaterals, start=1):
        link_id, collateral_id = f"CL{number}", f"C{number}"
        links.append(link_id)
        parents[("collateral_link", link_id, "collateral")] = collateral_id
        parents[("collateral_link", link_id, "credit_request")] = "CR1"
        facts[("collateral", collateral_id)] = changed(COLLATERAL, collateral)
    for number, source in enumerate(sources, start=1):
        source_ids.append(f"RS{number}")
        parents[("repayment_source", f"RS{number}", "credit_request")] = "CR1"
        facts[("repayment_source", f"RS{number}")] = changed(REPAYMENT_SOURCE, source)
    for number, use in enumerate(uses, start=1):
        allocation_ids.append(f"PA{number}")
        parents[("purpose_allocation", f"PA{number}", "credit_request")] = "CR1"
        facts[("purpose_allocation", f"PA{number}")] = {"use_of_proceeds": use}
    facts[("valuation", "V1")] = {
        "valuation_kind": "appraisal",
        "value_basis": "as_completed",
        "relied_on_for_decision": True,
        "credential": "state_certified",
        "completed_at": datetime(2027, 2, 1, tzinfo=UTC),
        "value": Decimal("4000000.00"),
    }
    ctx = RuleContext.for_test(
        as_of=as_of,
        facts=facts,
        children={
            ("collateral", "C1", "valuation"): ["V1"],
            ("credit_request", "CR1", "collateral_link"): links,
            ("credit_request", "CR1", "repayment_source"): source_ids,
            ("credit_request", "CR1", "purpose_allocation"): allocation_ids,
        },
        parents=parents,
        params={**PARAMS, **(params or {})},
        outcomes={("AR-01", "CR1"): purpose} if purpose else {},
    )
    ctx._source.documented_request_fact = lambda request, attribute, version, value: bool(value.get("document_id"))
    ctx._source.request_document_linked = lambda request, document, attribute, as_of: document == "D1"
    return ctx


def run(**changes):
    return evaluate("AR-19", context(**changes), "CR1")


def as_percent(text):
    """Read a share as a percent. The detail can hold a ratio (0.15) or a percent (15)."""
    value = Decimal(text)
    return value * 100 if value <= 1 else value


def assert_excluded(result, exclusion):
    assert result.outcome == "not_hvcre"
    assert set(result.details) >= DETAIL_KEYS
    assert result.details["exclusion"] == exclusion
    assert not result.details["risk_weight_pct"]


# The changes that make each of the four exclusions of 12 CFR 628.2 apply to the usual loan.
ONE_TO_FOUR_FAMILY = {
    "collaterals": [{"collateral_type": "dwelling_1_4", "residential_units": 4}],
    "credit_request": {"dwelling_share_of_collateral_value": Decimal("0.5000")},
    "uses": ("construct_dwelling",),
}
AGRICULTURAL_LAND = {
    "purpose": "agricultural",
    "credit_request": {
        "hvcre_agricultural_evidence": {
            "credit_request_id": "CR1",
            "collateral_id": "C1",
            "bona_fide_farmer": True,
            "agricultural_or_aquatic_needs": True,
            "document_id": "D1",
        }
    },
    "collaterals": [{"collateral_type": "farm_real_estate", "agricultural_land": "Y"}],
    "uses": ("purchase_real_estate",),
}
EXISTING_INCOME_PRODUCING = {
    "collaterals": [{"income_producing": "Y"}],
    "credit_request": {"cash_flow_supports_permanent_financing": "Y"},
}
CONTRIBUTED_CAPITAL = {"credit_request": {"borrower_contributed_capital": Decimal("600000.00")}}


def test_rental_alone_is_dependence_on_future_property_income():
    result = run(
        sources=[
            {
                "depends_on_collateral_sale": "N",
                "depends_on_refinancing": "N",
                "depends_on_future_income_of_property": "N",
                "depends_on_real_estate_rental": "Y",
            }
        ]
    )
    assert result.outcome == "hvcre"


def test_unknown_ltv_with_enough_contributed_capital_is_indeterminate():
    result = run(credit_request={**CONTRIBUTED_CAPITAL["credit_request"], "ltv_within_supervisory_limit": "Unknown"})
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:ltv_within_supervisory_limit" in result.missing_facts


def test_residential_dwelling_share_parameter_is_used_and_traced():
    ctx = context(**ONE_TO_FOUR_FAMILY, params={"hvcre_dwelling_share_min_pct": Decimal("51")})
    assert evaluate("AR-19", ctx, "CR1").outcome == "hvcre"
    assert "hvcre_dwelling_share_min_pct" in ctx.params_read


def test_land_improvements_with_only_closing_costs_do_not_get_the_residential_exclusion():
    result = run(**{**ONE_TO_FOUR_FAMILY, "uses": ("develop_land", "closing_costs")})
    assert result.outcome == "hvcre"


# Acceptance test AT-18 values (the acceptance step owns the AT mark).


def test_a_construction_loan_of_450000_made_in_2026_is_a_small_loan():
    result = run(credit_request={"requested_amount": Decimal("450000.00"), "expected_closing_date": date(2026, 6, 1)})
    assert_excluded(result, "small_loan")
    assert result.details["transaction_date"] == "2026-06-01"


def test_a_loan_of_2000000_with_500000_contributed_is_hvcre_at_150():
    result = run()
    assert result.outcome == "hvcre"
    assert set(result.details) == DETAIL_KEYS
    assert not result.details["exclusion"]
    assert result.details["risk_weight_pct"] == "150"
    assert result.details["transaction_date"] == "2027-03-01"
    cites = " ".join(result.cites)
    assert "628.2" in cites
    assert "628.32(j)" in cites


def test_600000_contributed_before_the_first_advance_with_ltv_and_retention_is_excluded():
    result = run(**CONTRIBUTED_CAPITAL)
    assert_excluded(result, "contributed_capital")
    assert as_percent(result.details["contributed_capital_pct"]) == Decimal("15")


# Start date: loans made on or after 2025-01-01.


def test_a_loan_made_2024_12_31_is_before_the_start_date():
    result = run(credit_request={"expected_closing_date": date(2024, 12, 31)})
    assert_excluded(result, "before_start_date")
    assert result.details["transaction_date"] == "2024-12-31"


def test_a_loan_made_2025_01_01_is_on_the_start_date():
    assert run(credit_request={"expected_closing_date": date(2025, 1, 1)}).outcome == "hvcre"


def test_without_an_expected_closing_date_the_evaluation_date_is_the_transaction_date():
    result = run(credit_request={"expected_closing_date": None}, as_of=date(2024, 12, 31))
    assert_excluded(result, "before_start_date")
    assert result.details["transaction_date"] == "2024-12-31"


def test_without_an_expected_closing_date_a_later_evaluation_date_is_used():
    result = run(credit_request={"expected_closing_date": None}, as_of=date(2027, 3, 1))
    assert result.outcome == "hvcre"
    assert result.details["transaction_date"] == "2027-03-01"


# Small-loan exclusion: originated for less than 500000.00.


@pytest.mark.parametrize(
    ("amount", "outcome"),
    [("499999.99", "not_hvcre"), ("500000.00", "hvcre"), ("500000.01", "hvcre")],
)
def test_the_small_loan_boundary(amount, outcome):
    result = run(credit_request={"requested_amount": Decimal(amount)})
    assert result.outcome == outcome
    if outcome == "not_hvcre":
        assert result.details["exclusion"] == "small_loan"


def test_the_note_amount_comes_before_the_requested_amount():
    assert_excluded(run(credit_request={"note_amount": Decimal("450000.00")}), "small_loan")


def test_the_approved_amount_comes_before_the_requested_amount():
    result = run(credit_request={"requested_amount": Decimal("450000.00"), "approved_amount": Decimal("2000000.00")})
    assert result.outcome == "hvcre"


def test_a_small_loan_does_not_need_the_adc_fact():
    result = run(credit_request={"requested_amount": Decimal("450000.00"), "adc_for_income_producing_property": None})
    assert_excluded(result, "small_loan")


def test_a_loan_before_the_start_date_does_not_need_the_adc_fact():
    result = run(
        credit_request={"expected_closing_date": date(2024, 12, 31), "adc_for_income_producing_property": None}
    )
    assert_excluded(result, "before_start_date")


# Secured by land or improved real property.


@pytest.mark.parametrize("collateral_type", ["equipment", "livestock", "crops", "inventory"])
def test_collateral_that_is_not_real_property_is_excluded(collateral_type):
    result = run(collaterals=[{"collateral_type": collateral_type}])
    assert_excluded(result, "not_real_estate_secured")


def test_no_linked_collateral_is_not_real_estate_secured():
    assert_excluded(run(collaterals=[]), "not_real_estate_secured")


@pytest.mark.parametrize("collateral_type", ["commercial_real_estate", "unimproved_land", "farm_real_estate"])
def test_land_or_improved_real_property_is_real_estate_secured(collateral_type):
    assert run(collaterals=[{"collateral_type": collateral_type}]).outcome == "hvcre"


def test_one_real_property_collateral_among_others_is_enough():
    result = run(collaterals=[{"collateral_type": "equipment"}, {"collateral_type": "commercial_real_estate"}])
    assert result.outcome == "hvcre"


def test_collateral_that_is_not_real_property_does_not_need_the_adc_fact():
    result = run(
        collaterals=[{"collateral_type": "equipment"}], credit_request={"adc_for_income_producing_property": None}
    )
    assert_excluded(result, "not_real_estate_secured")


# Acquisition, development or construction into income-producing property.


def test_a_loan_that_is_not_adc_is_excluded():
    assert_excluded(run(credit_request={"adc_for_income_producing_property": "N"}), "not_adc")


def test_an_absent_adc_fact_is_indeterminate():
    result = run(credit_request={"adc_for_income_producing_property": None})
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("credit_request:CR1:adc_for_income_producing_property",)


def test_an_unknown_adc_fact_is_indeterminate():
    result = run(credit_request={"adc_for_income_producing_property": "Unknown"})
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("credit_request:CR1:adc_for_income_producing_property",)


# Repayment depends on future income, sale or refinancing of the property.


def test_repayment_that_does_not_depend_on_the_property_is_excluded():
    sources = [
        {"depends_on_collateral_sale": "N", "depends_on_refinancing": "N", "depends_on_future_income_of_property": "N"}
    ]
    assert_excluded(run(sources=sources), "repayment_not_dependent")


@pytest.mark.parametrize(
    "attribute",
    ["depends_on_collateral_sale", "depends_on_refinancing", "depends_on_future_income_of_property"],
)
def test_each_kind_of_dependence_alone_is_enough(attribute):
    source = {
        "depends_on_collateral_sale": "N",
        "depends_on_refinancing": "N",
        "depends_on_future_income_of_property": "N",
    }
    source[attribute] = "Y"
    assert run(sources=[source]).outcome == "hvcre"


def test_one_dependent_source_among_others_is_enough():
    independent = {
        "depends_on_collateral_sale": "N",
        "depends_on_refinancing": "N",
        "depends_on_future_income_of_property": "N",
    }
    assert run(sources=[independent, {}]).outcome == "hvcre"


def test_an_absent_dependence_fact_is_indeterminate():
    source = {
        "depends_on_collateral_sale": "N",
        "depends_on_refinancing": None,
        "depends_on_future_income_of_property": "N",
    }
    result = run(sources=[source])
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("repayment_source:RS1:depends_on_refinancing",)


# The four exclusions, one at a time.


@pytest.mark.parametrize(
    ("changes", "exclusion"),
    [
        (ONE_TO_FOUR_FAMILY, "one_to_four_family"),
        (AGRICULTURAL_LAND, "agricultural_land"),
        (EXISTING_INCOME_PRODUCING, "existing_income_producing"),
        (CONTRIBUTED_CAPITAL, "contributed_capital"),
    ],
    ids=["one_to_four_family", "agricultural_land", "existing_income_producing", "contributed_capital"],
)
def test_each_exclusion(changes, exclusion):
    assert_excluded(run(**changes), exclusion)


# Exclusion 1: 1-4 family residential property, dwelling at least 50 percent of the collateral value.


@pytest.mark.parametrize(
    ("units", "collateral_type", "outcome"),
    [
        (0, "commercial_real_estate", "hvcre"),
        (1, "dwelling_1_4", "not_hvcre"),
        (4, "dwelling_1_4", "not_hvcre"),
        (5, "multifamily", "hvcre"),
    ],
)
def test_the_number_of_residential_units(units, collateral_type, outcome):
    result = run(
        collaterals=[{"collateral_type": collateral_type, "residential_units": units}],
        credit_request={"dwelling_share_of_collateral_value": Decimal("0.6000")},
        uses=("construct_dwelling",),
    )
    assert result.outcome == outcome


@pytest.mark.parametrize(("share", "outcome"), [("0.4999", "hvcre"), ("0.5000", "not_hvcre"), ("0.5001", "not_hvcre")])
def test_the_dwelling_share_boundary(share, outcome):
    changes = {**ONE_TO_FOUR_FAMILY, "credit_request": {"dwelling_share_of_collateral_value": Decimal(share)}}
    assert run(**changes).outcome == outcome


def test_an_absent_dwelling_share_is_indeterminate():
    changes = {**ONE_TO_FOUR_FAMILY, "credit_request": {"dwelling_share_of_collateral_value": None}}
    assert run(**changes).outcome == "indeterminate"


def test_a_land_improvement_only_loan_does_not_get_the_one_to_four_family_exclusion():
    assert run(**{**ONE_TO_FOUR_FAMILY, "uses": ("develop_land",)}).outcome == "hvcre"


def test_land_development_with_dwelling_construction_gets_the_one_to_four_family_exclusion():
    result = run(**{**ONE_TO_FOUR_FAMILY, "uses": ("develop_land", "construct_dwelling")})
    assert_excluded(result, "one_to_four_family")


# Exclusion 2: agricultural land for the agricultural needs of eligible borrowers.


def test_an_agricultural_land_purchase_is_excluded():
    result = run(
        **{**AGRICULTURAL_LAND, "uses": ("purchase_real_estate", "livestock")},
    )
    assert_excluded(result, "agricultural_land")


def test_a_farm_building_construction_loan_does_not_get_the_agricultural_land_exclusion():
    result = run(**{**AGRICULTURAL_LAND, "uses": ("construct_farm_improvements",)})
    assert result.outcome == "hvcre"
    assert result.details["risk_weight_pct"] == "150"


def test_a_land_development_loan_does_not_get_the_agricultural_land_exclusion():
    assert run(**{**AGRICULTURAL_LAND, "uses": ("develop_land",)}).outcome == "hvcre"


def test_one_construction_allocation_among_others_removes_the_agricultural_land_exclusion():
    changes = {**AGRICULTURAL_LAND, "uses": ("purchase_real_estate", "construct_farm_improvements")}
    assert run(**changes).outcome == "hvcre"


def test_agricultural_land_with_a_business_purpose_is_not_excluded():
    assert run(**{**AGRICULTURAL_LAND, "purpose": "business_commercial"}).outcome == "hvcre"


def test_land_that_is_not_agricultural_land_is_not_excluded():
    changes = {**AGRICULTURAL_LAND, "collaterals": [{"collateral_type": "farm_real_estate", "agricultural_land": "N"}]}
    assert run(**changes).outcome == "hvcre"


# Exclusion 3: existing income-producing property whose cash flow supports permanent financing.


def test_income_producing_property_without_supporting_cash_flow_is_not_excluded():
    changes = {**EXISTING_INCOME_PRODUCING, "credit_request": {"cash_flow_supports_permanent_financing": "N"}}
    assert run(**changes).outcome == "hvcre"


def test_supporting_cash_flow_without_income_producing_property_is_not_excluded():
    assert run(credit_request={"cash_flow_supports_permanent_financing": "Y"}).outcome == "hvcre"


# Exclusion 4: LTV within the limit, 15 percent of the as-completed value contributed and retained.


@pytest.mark.parametrize(
    ("changes", "outcome"),
    [
        ({"borrower_contributed_capital": Decimal("599999.99")}, "hvcre"),
        ({"borrower_contributed_capital": Decimal("600000.00"), "contribution_before_first_advance": "N"}, "hvcre"),
        ({"borrower_contributed_capital": Decimal("600000.00"), "ltv_within_supervisory_limit": "N"}, "hvcre"),
        (
            {"borrower_contributed_capital": Decimal("600000.00"), "ltv_within_supervisory_limit": "Unknown"},
            "indeterminate",
        ),
        (
            {"borrower_contributed_capital": Decimal("600000.00"), "capital_retention_required_by_contract": "N"},
            "hvcre",
        ),
        (
            {"borrower_contributed_capital": Decimal("600000.00"), "capital_retention_required_by_contract": None},
            "indeterminate",
        ),
        ({"borrower_contributed_capital": None}, "indeterminate"),
        ({"borrower_contributed_capital": Decimal("600000.00"), "as_completed_value": None}, "indeterminate"),
    ],
    ids=[
        "599999.99 contributed",
        "contribution after the first advance",
        "LTV over the limit",
        "LTV unknown",
        "no retention clause",
        "retention fact absent",
        "contribution absent",
        "as-completed value absent",
    ],
)
def test_the_capital_exclusion_needs_each_condition(changes, outcome):
    assert run(credit_request=changes).outcome == outcome


def test_the_capital_share_is_compared_with_the_parameter():
    # 500000.00 of 4000000.00 is 12.5 percent: at the parameter, so the exclusion applies.
    result = run(params={"hvcre_contributed_capital_pct": Decimal("12.5")})
    assert_excluded(result, "contributed_capital")


# The risk weight comes from the parameter.


def test_the_risk_weight_comes_from_the_parameter():
    result = run(params={"hvcre_risk_weight_pct": Decimal("100")})
    assert result.outcome == "hvcre"
    assert result.details["risk_weight_pct"] == "100"


# Missing required facts.


def test_an_absent_collateral_type_is_indeterminate_and_names_the_fact():
    result = run(collaterals=[{"collateral_type": None}])
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("collateral:C1:collateral_type",)


def test_an_absent_loan_amount_is_indeterminate_and_names_a_credit_request_fact():
    result = run(credit_request={"requested_amount": None})
    assert result.outcome == "indeterminate"
    assert len(result.missing_facts) == 1
    assert result.missing_facts[0].startswith("credit_request:CR1:")


@pytest.mark.parametrize("missing", ["adc_for_income_producing_property", "repayment"])
@pytest.mark.parametrize(
    "case,exclusion",
    [
        (ONE_TO_FOUR_FAMILY, "one_to_four_family"),
        (EXISTING_INCOME_PRODUCING, "existing_income_producing"),
        (CONTRIBUTED_CAPITAL, "contributed_capital"),
    ],
)
def test_known_exclusion_decides_with_missing_definition_fact(case, exclusion, missing):
    changes = {**case, "credit_request": dict(case.get("credit_request", {}))}
    if missing == "adc_for_income_producing_property":
        changes["credit_request"][missing] = None
    else:
        changes["sources"] = []
    assert_excluded(run(**changes), exclusion)


def test_zero_as_completed_value_cannot_establish_capital_exclusion():
    result = run(credit_request={"as_completed_value": Decimal("0"), "borrower_contributed_capital": Decimal("600000")})
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:as_completed_value" in result.missing_facts


def test_capital_cannot_clear_on_a_bare_ltv_flag():
    result = run(credit_request={"borrower_contributed_capital": Decimal("600000"), "hvcre_capital_evidence": None})
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:hvcre_capital_evidence" in result.missing_facts


def test_capital_cannot_use_an_as_is_valuation():
    ctx = context(credit_request={"borrower_contributed_capital": Decimal("600000")})
    ctx._source._facts[("valuation", "V1")]["value_basis"] = "as_is"
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert "valuation:V1:as_completed_appraisal" in result.missing_facts


def test_ltv_is_compared_to_the_category_limit():
    evidence = {**CREDIT_REQUEST["hvcre_capital_evidence"], "total_liens": "3200001"}
    result = run(credit_request={"borrower_contributed_capital": Decimal("600000"), "hvcre_capital_evidence": evidence})
    assert result.outcome == "hvcre"


def test_agricultural_exclusion_needs_bona_fide_farmer_evidence():
    changes = {**AGRICULTURAL_LAND, "credit_request": {}}
    result = run(**changes)
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:hvcre_agricultural_evidence" in result.missing_facts


def test_capital_review_can_be_older_but_must_match_current_loan_amount():
    evidence = {**CREDIT_REQUEST["hvcre_capital_evidence"], "as_of_date": "2027-02-01"}
    result = run(credit_request={"borrower_contributed_capital": Decimal("600000"), "hvcre_capital_evidence": evidence})
    assert result.outcome == "not_hvcre"
    assert result.details["ltv_limit_pct"] == "80"
    assert Decimal(result.details["ltv_ratio_pct"]) == Decimal("50")
    assert result.details["ltv_category"] == "commercial_construction"
    changed = run(
        credit_request={
            "requested_amount": Decimal("2100000"),
            "borrower_contributed_capital": Decimal("600000"),
            "hvcre_capital_evidence": evidence,
        }
    )
    assert changed.outcome == "indeterminate"
    assert "credit_request:CR1:hvcre_capital_evidence" in changed.missing_facts


def test_capital_review_binds_the_appraised_value():
    ctx = context(
        credit_request={"borrower_contributed_capital": Decimal("600000"), "as_completed_value": Decimal("3900000")}
    )
    ctx._source._facts[("valuation", "V1")]["value"] = Decimal("3900000")
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:hvcre_capital_evidence" in result.missing_facts
