"""AR-16 Flood. Each test names the case of the rule (specification Part II, section 5) that it proves.

The usual context is a consumer home loan. Collateral link CL1 joins credit request CR1 to collateral C1.
C1 has one house (S1) and one flood determination (FD1) that puts the house in an SFHA in a participating
community. The loan amount is 400000.00 and the NFIP limit for a 1 to 4 unit residential building is 250000.00.
Each test changes one thing.
"""

from datetime import date
from decimal import Decimal

import pytest

import los.rules  # noqa: F401
from los.rules.ar16_flood import latest_determination_id
from los.rules.base import Result, RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-16")

DETAIL_KEYS = {
    "required_coverage",
    "notice_required",
    "escrow_required",
    "escrow_exception",
    "escrow_notice_required",
    "escrow_notice_conditional",
    "escrow_policies",
    "exemption",
    "nfip_limit_key",
    "flood_determination_id",
    "buildings",
    "local_buildings",
    "balance_basis",
}

HOUSE = {"residential_use": "Y", "detached_from_primary_residence": "N", "insurable_value": Decimal("600000.00")}
MACHINE_SHED = {
    "residential_use": "N",
    "detached_from_primary_residence": "Y",
    "flood_detached_personal_use": "N",
    "insurable_value": Decimal("80000.00"),
}
GARAGE = {**MACHINE_SHED, "flood_detached_personal_use": "Y"}
DETERMINATION = {"determination_date": date(2027, 2, 15), "in_sfha": "Y", "community_participates": "Y"}

PARAMS = {
    "flood_small_loan_amount": Decimal("5000.00"),
    "flood_small_loan_term_months": 12,
    "flood_cap_at_insurable_value": False,
    "flood_escrow_lender_profile": '{"claim": false}',
    "nfip_limit.2027.residential_1_4_building": Decimal("250000.00"),
    "nfip_limit.2027.other_residential_building": Decimal("500000.00"),
    "nfip_limit.2027.non_residential_building": Decimal("500000.00"),
}


def merged(base, override=None):
    """Join the defaults and the changes. A value of None removes the fact."""
    values = {**base, **(override or {})}
    return {name: value for name, value in values.items() if value is not None}


def determination(**changes):
    return merged(DETERMINATION, changes)


def structure(base, **changes):
    return merged(base, changes)


def context(
    *,
    collateral=None,
    structures=None,
    determinations=None,
    credit_request=None,
    link=None,
    purpose="consumer",
    flood_flag=True,
    params=None,
    as_of=date(2027, 3, 1),
):
    structure_rows = [HOUSE] if structures is None else structures
    if collateral and collateral.get("has_structure") == "N" and structures is None:
        structure_rows = []
    determination_rows = [DETERMINATION] if determinations is None else determinations
    facts = {
        ("collateral", "C1"): merged(
            {"has_structure": "Y", "collateral_type": "dwelling_1_4", "residential_units": 1}, collateral
        ),
        ("credit_request", "CR1"): merged({"note_amount": Decimal("400000.00"), "term_months": 360}, credit_request),
        ("collateral_link", "CL1"): merged({"lien_position": 1}, link),
    }
    structure_ids = []
    for number, row in enumerate(structure_rows, start=1):
        structure_ids.append(f"S{number}")
        facts[("structure", f"S{number}")] = dict(row)
        if len(structure_rows) > 1:
            facts[("structure", f"S{number}")].setdefault(
                "residential_units", 0 if row.get("residential_use") == "N" else 1
            )
    if len(structure_rows) > 1 and len(determination_rows) == 1:
        determination_rows = [{**determination_rows[0], "structure_id": sid} for sid in structure_ids]
    determination_ids = []
    for number, row in enumerate(determination_rows, start=1):
        determination_ids.append(f"FD{number}")
        facts[("flood_determination", f"FD{number}")] = dict(row)
    flags = {
        "dwelling_reg_b": flood_flag,
        "dwelling_reg_c": flood_flag,
        "principal_dwelling_reg_z": flood_flag,
        "residential_improved_real_estate_flood": flood_flag,
    }
    return RuleContext.for_test(
        as_of=as_of,
        facts=facts,
        children={
            ("collateral", "C1", "structure"): structure_ids,
            ("collateral", "C1", "flood_determination"): determination_ids,
        },
        parents={
            ("collateral_link", "CL1", "collateral"): "C1",
            ("collateral_link", "CL1", "credit_request"): "CR1",
        },
        params={**PARAMS, **(params or {})},
        outcomes={
            ("AR-01", "CR1"): purpose,
            ("AR-02", "C1"): Result("flags_set", details=flags),
        },
    )


def run(ctx):
    return evaluate("AR-16", ctx, "CL1")


def test_coverage_sums_the_limits_of_two_buildings_then_caps_at_the_loan_balance():
    house = structure(HOUSE, insurable_value=Decimal("200000"))
    shop = structure(MACHINE_SHED, detached_from_primary_residence="N", insurable_value=Decimal("450000"))
    result = run(context(structures=[house, shop], params={"flood_cap_at_insurable_value": True}))
    assert result.details["required_coverage"] == "400000.00"


def test_detached_exemption_excludes_only_the_personal_garage():
    house = structure(HOUSE, insurable_value=Decimal("200000"))
    result = run(context(structures=[house, GARAGE], params={"flood_cap_at_insurable_value": True}))
    assert result.details["required_coverage"] == "200000.00"


def test_non_residential_property_does_not_get_a_detached_structure_exemption():
    result = run(
        context(
            structures=[MACHINE_SHED],
            collateral={"collateral_type": "farm_real_estate", "residential_units": 0},
            flood_flag=False,
        )
    )
    assert result.outcome == "designated_loan"


def blank(value):
    return value in ("", None)


# (1) Acceptance test values: the lesser of the loan amount and the NFIP limit.


def test_building_in_sfha_with_participation_is_a_designated_loan_capped_at_the_nfip_limit():
    result = run(context())
    assert result.outcome == "designated_loan"
    assert Decimal(result.details["required_coverage"]) == Decimal("250000.00")
    assert result.details["nfip_limit_key"] == "residential_1_4_building"
    assert result.details["notice_required"] is True
    assert blank(result.details["exemption"])
    assert result.details["flood_determination_id"] == "FD1"


def test_with_a_higher_nfip_limit_the_coverage_is_the_loan_amount():
    result = run(context(params={"nfip_limit.2027.residential_1_4_building": Decimal("500000.00")}))
    assert result.outcome == "designated_loan"
    assert Decimal(result.details["required_coverage"]) == Decimal("400000.00")


@pytest.mark.parametrize("has_structure", ["N", "Y"])
def test_details_have_exactly_the_fixed_keys(has_structure):
    result = run(context(collateral={"has_structure": has_structure}))
    assert set(result.details) == DETAIL_KEYS


# (2) No structure.


def test_no_structure_needs_no_flood_rules():
    result = run(context(collateral={"has_structure": "N"}))
    assert result.outcome == "no_structure"
    assert result.details["notice_required"] is False
    assert result.details["escrow_required"] is False
    assert blank(result.details["required_coverage"])


# (3) A structure with no determination.


def test_a_structure_without_a_determination_needs_the_form_first():
    result = run(context(determinations=[]))
    assert result.outcome == "determination_required"
    assert blank(result.details["flood_determination_id"])
    assert blank(result.details["required_coverage"])


@pytest.mark.parametrize(
    ("rows", "expected_id"),
    [
        ([determination(in_sfha="N"), determination(determination_date=date(2026, 1, 10))], "FD1"),
        ([determination(determination_date=date(2026, 1, 10)), determination(in_sfha="N")], "FD2"),
    ],
)
def test_the_latest_determination_decides(rows, expected_id):
    result = run(context(determinations=rows))
    assert result.outcome == "not_in_sfha"
    assert result.details["flood_determination_id"] == expected_id


@pytest.mark.parametrize(
    ("dated", "expected"),
    [
        ([], None),
        ([("FD1", None)], "FD1"),
        ([("FD1", date(2027, 2, 1)), ("FD2", date(2027, 1, 1))], "FD1"),
        ([("FD1", date(2027, 1, 1)), ("FD2", date(2027, 1, 1))], "FD2"),
        ([("FD1", date(2027, 1, 1)), ("FD2", "Unknown")], "FD1"),
        ([("FD1", None), ("FD2", None)], "FD2"),
    ],
)
def test_the_form_that_holds_the_results(dated, expected):
    assert latest_determination_id(dated) == expected


# (4) Not in an SFHA.


def test_not_in_an_sfha_needs_no_insurance_and_no_notice():
    result = run(context(determinations=[determination(in_sfha="N")]))
    assert result.outcome == "not_in_sfha"
    assert result.details["notice_required"] is False
    assert result.details["escrow_required"] is False
    assert blank(result.details["required_coverage"])
    assert result.details["flood_determination_id"] == "FD1"


# (5) In an SFHA, the community does not participate.


def test_in_sfha_without_nfip_needs_the_notice_but_no_insurance():
    result = run(context(determinations=[determination(community_participates="N")]))
    assert result.outcome == "in_sfha_no_nfip"
    assert result.details["notice_required"] is True
    assert blank(result.details["required_coverage"])
    assert result.details["escrow_required"] is False


# (6) Small loan exemption: amount and term, both sides of each threshold.


@pytest.mark.parametrize(
    ("amount", "term", "outcome"),
    [
        ("5000.00", 12, "exempt"),
        ("4999.99", 11, "exempt"),
        ("5000.01", 12, "designated_loan"),
        ("5000.00", 13, "designated_loan"),
    ],
)
def test_small_loan_exemption(amount, term, outcome):
    result = run(context(credit_request={"note_amount": Decimal(amount), "term_months": term}))
    assert result.outcome == outcome
    if outcome == "exempt":
        assert result.details["exemption"] == "small_loan"
        assert result.details["notice_required"] is True
    else:
        assert blank(result.details["exemption"])


# (7) Detached non-residential structure, and the other exemption.


def test_a_detached_personal_garage_only_is_exempt():
    result = run(context(structures=[GARAGE]))
    assert result.outcome == "exempt"
    assert result.details["exemption"] == "detached_non_residential_structure"
    assert result.details["notice_required"] is True


def test_a_house_and_a_detached_shed_are_not_exempt():
    result = run(context(structures=[HOUSE, MACHINE_SHED]))
    assert result.outcome == "designated_loan"
    assert blank(result.details["exemption"])


def test_farm_shed_and_personal_garage_without_secured_house():
    result = run(context(structures=[MACHINE_SHED, GARAGE], collateral={"residential_units": 0}, flood_flag=False))
    assert result.outcome == "designated_loan"
    assert result.details["required_coverage"] == "80000.00"
    assert [item["status"] for item in result.details["local_buildings"]] == ["designated_loan", "exempt"]


@pytest.mark.parametrize("personal_use", [None, "Unknown", "N"])
def test_unproved_personal_use_does_not_establish_detached_exemption(personal_use):
    result = run(context(structures=[structure(GARAGE, flood_detached_personal_use=personal_use)]))
    assert result.outcome == "designated_loan"


def test_nonbuilding_record_does_not_need_a_form_or_add_to_the_minimum():
    ctx = context(structures=[HOUSE, {"structure_kind": "other"}])
    ctx._source._children[("collateral", "C1", "flood_determination")] = ["FD1"]
    result = run(ctx)
    assert result.outcome == "designated_loan"
    assert [item["structure_id"] for item in result.details["local_buildings"]] == ["S1"]


def test_only_nonbuilding_records_conflict_with_the_claim_that_a_building_exists():
    result = run(context(structures=[{"structure_kind": "other"}]))
    assert result.outcome == "indeterminate"


def test_unfinished_building_still_needs_its_flood_determination():
    result = run(context(structures=[{"structure_kind": "building", "residential_units": 1}], determinations=[]))
    assert result.outcome == "determination_required"


def test_unknown_self_insurance_does_not_establish_exemption():
    result = run(context(collateral={"state_owned_self_insured": "Unknown"}))
    assert result.outcome == "designated_loan"


def test_a_detached_structure_in_residential_use_is_not_exempt():
    result = run(context(structures=[structure(MACHINE_SHED, residential_use="Y")]))
    assert result.outcome == "designated_loan"


def test_an_attached_non_residential_structure_is_not_exempt():
    result = run(context(structures=[structure(MACHINE_SHED, detached_from_primary_residence="N")]))
    assert result.outcome == "designated_loan"


def test_a_collateral_with_no_structure_rows_needs_review():
    assert run(context(structures=[])).outcome == "indeterminate"


def test_single_structure_scoped_form_takes_precedence_over_unscoped_form():
    ctx = context(
        determinations=[
            determination(structure_id="S1", in_sfha="Y", determination_date=date(2026, 1, 1)),
            determination(in_sfha="N", determination_date=date(2027, 2, 1)),
        ]
    )
    result = run(ctx)
    assert result.outcome == "designated_loan"
    assert result.details["local_buildings"][0]["determination_id"] == "FD1"


def test_several_structures_cannot_use_an_unscoped_form():
    ctx = context(structures=[HOUSE, MACHINE_SHED])
    for item in ctx._source._facts.values():
        if "structure_id" in item:
            del item["structure_id"]
    assert run(ctx).outcome == "determination_required"


def test_state_owned_self_insured_property_is_exempt():
    result = run(context(collateral={"state_owned_self_insured": True}))
    assert result.outcome == "exempt"
    assert result.details["exemption"] == "state_owned_self_insured"
    assert result.details["notice_required"] is True
    assert result.details["escrow_required"] is False


def test_state_owned_exemption_comes_before_the_small_loan_exemption():
    ctx = context(
        collateral={"state_owned_self_insured": True},
        credit_request={"note_amount": Decimal("5000.00"), "term_months": 12},
    )
    assert run(ctx).details["exemption"] == "state_owned_self_insured"


# NFIP limit key and the year of the parameter.


@pytest.mark.parametrize(
    ("units", "key", "coverage"),
    [
        (1, "residential_1_4_building", "250000.00"),
        (4, "residential_1_4_building", "250000.00"),
        (5, "other_residential_building", "300000.00"),
        (0, "non_residential_building", "350000.00"),
    ],
)
def test_the_nfip_limit_key_follows_the_residential_units(units, key, coverage):
    ctx = context(
        collateral={"residential_units": units},
        credit_request={"note_amount": Decimal("1000000.00")},
        params={
            "nfip_limit.2027.other_residential_building": Decimal("300000.00"),
            "nfip_limit.2027.non_residential_building": Decimal("350000.00"),
        },
    )
    result = run(ctx)
    assert result.outcome == "designated_loan"
    assert result.details["nfip_limit_key"] == key
    assert Decimal(result.details["required_coverage"]) == Decimal(coverage)


def test_the_nfip_limit_of_the_year_of_the_evaluation_date_is_used():
    ctx = context(as_of=date(2026, 6, 1), params={"nfip_limit.2026.residential_1_4_building": Decimal("200000.00")})
    assert Decimal(run(ctx).details["required_coverage"]) == Decimal("200000.00")


# (8) Insurable value cap on and off.


def test_cap_on_uses_the_insurable_value_when_it_is_the_lowest():
    ctx = context(
        structures=[structure(HOUSE, insurable_value=Decimal("180000.00"))],
        params={"flood_cap_at_insurable_value": True},
    )
    assert Decimal(run(ctx).details["required_coverage"]) == Decimal("180000.00")


def test_cap_on_adds_the_insurable_values_of_covered_structures():
    ctx = context(
        structures=[
            structure(HOUSE, insurable_value=Decimal("100000.00")),
            structure(MACHINE_SHED, detached_from_primary_residence="N", insurable_value=Decimal("80000.00")),
        ],
        params={"flood_cap_at_insurable_value": True},
    )
    assert Decimal(run(ctx).details["required_coverage"]) == Decimal("180000.00")


def test_cap_on_keeps_the_nfip_limit_when_it_is_lower_than_the_insurable_value():
    ctx = context(
        structures=[structure(HOUSE, insurable_value=Decimal("300000.00"))],
        params={"flood_cap_at_insurable_value": True},
    )
    assert Decimal(run(ctx).details["required_coverage"]) == Decimal("250000.00")


def test_insurable_value_is_applied_even_when_the_policy_flag_is_off():
    ctx = context(structures=[structure(HOUSE, insurable_value=Decimal("180000.00"))])
    assert Decimal(run(ctx).details["required_coverage"]) == Decimal("180000.00")


# (9) Escrow: required for a consumer home loan, and each exception.


def test_a_consumer_home_loan_requires_escrow():
    result = run(context())
    assert result.outcome == "designated_loan"
    assert result.details["escrow_required"] is True
    assert blank(result.details["escrow_exception"])


def test_a_manufactured_home_requires_escrow_without_the_residential_flag():
    result = run(context(collateral={"collateral_type": "manufactured_home"}, flood_flag=False))
    assert result.details["escrow_required"] is True


def test_no_residential_flag_and_no_manufactured_home_requires_no_escrow():
    result = run(context(flood_flag=False))
    assert result.outcome == "designated_loan"
    assert result.details["escrow_required"] is False
    assert blank(result.details["escrow_exception"])


@pytest.mark.parametrize(
    ("changes", "exception"),
    [
        ({"purpose": "agricultural"}, "business_or_agricultural_purpose"),
        ({"purpose": "business_commercial"}, "business_or_agricultural_purpose"),
        (
            {"link": {"lien_position": 2, "senior_lien_flood_coverage_adequate": "Y"}},
            "subordinate_lien_senior_coverage",
        ),
        ({"collateral": {"association_paid_flood_policy": True}}, "association_policy"),
        ({"credit_request": {"home_equity_line": True}}, "home_equity_line"),
        ({"credit_request": {"term_months": 12}}, "term_12_months_or_less"),
    ],
)
def test_each_escrow_exception(changes, exception):
    ctx = context(**changes)
    if exception == "association_policy":
        ctx._source._children[("collateral", "C1", "insurance_policy")] = ["GROUP"]
        ctx._source._facts[("insurance_policy", "GROUP")] = {
            "policy_kind": "nfip",
            "building_coverage": Decimal("250000"),
            "effective_date": date(2027, 1, 1),
            "expiry_date": date(2028, 1, 1),
            "flood_escrow_association_provider": "Y",
            "flood_escrow_common_expense": "Y",
        }
    result = run(ctx)
    assert result.outcome == "designated_loan"
    assert result.details["escrow_required"] is False
    assert result.details["escrow_exception"] == exception


def test_a_subordinate_lien_without_adequate_senior_coverage_requires_escrow():
    result = run(context(link={"lien_position": 2, "senior_lien_flood_coverage_adequate": "N"}))
    assert result.details["escrow_required"] is True
    assert blank(result.details["escrow_exception"])


def test_a_term_of_13_months_requires_escrow():
    result = run(context(credit_request={"term_months": 13}))
    assert result.details["escrow_required"] is True


def test_the_first_escrow_exception_that_matches_is_given():
    result = run(context(purpose="agricultural", credit_request={"home_equity_line": True}))
    assert result.details["escrow_exception"] == "business_or_agricultural_purpose"


# (10) Unknown and missing facts.


def test_in_sfha_unknown_is_indeterminate():
    result = run(context(determinations=[determination(in_sfha="Unknown")]))
    assert result.outcome == "indeterminate"
    assert "flood_determination:FD1:in_sfha" in result.missing_facts


def test_a_missing_has_structure_is_indeterminate_and_names_the_fact():
    result = run(context(collateral={"has_structure": None}))
    assert result.outcome == "indeterminate"
    assert "collateral:C1:has_structure" in result.missing_facts


def test_a_missing_community_participation_is_indeterminate_and_names_the_fact():
    result = run(context(determinations=[determination(community_participates=None)]))
    assert result.outcome == "indeterminate"
    assert "flood_determination:FD1:community_participates" in result.missing_facts


def test_requested_amount_alone_does_not_establish_original_small_loan_principal():
    result = run(context(credit_request={"note_amount": None, "requested_amount": Decimal("4000"), "term_months": 12}))
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:note_amount" in result.missing_facts


def test_small_loan_exemption_with_unknown_term_needs_review():
    result = run(context(credit_request={"note_amount": Decimal("4000"), "term_months": None}))
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:term_months" in result.missing_facts


def test_pledged_contents_increase_the_combined_maximum_before_one_balance_cap():
    record = {
        "pledged": True,
        "building_id": "S1",
        "nfip_limit": "100000",
        "insurable_value": "80000",
        "reference": "evidence",
    }
    result = run(
        context(
            credit_request={"note_amount": Decimal("200000"), "flood_contents_collateral": record},
            structures=[structure(HOUSE, insurable_value=Decimal("150000"))],
        )
    )
    assert result.outcome == "designated_loan"
    assert result.details["required_coverage"] == "200000.00"
    assert result.details["contents"] == {"building_id": "S1", "cap": "80000.00"}


@pytest.mark.parametrize(
    "change", [{"building_id": "OTHER"}, {"insurable_value": None}, {"pledged": "Unknown"}, {"reference": ""}]
)
def test_pledged_contents_needs_scoped_limits_and_evidence(change):
    record = {
        "pledged": True,
        "building_id": "S1",
        "nfip_limit": "100000",
        "insurable_value": "80000",
        "reference": "evidence",
        **change,
    }
    result = run(context(credit_request={"flood_contents_collateral": record}))
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:flood_contents_collateral" in result.missing_facts


@pytest.mark.parametrize(
    "change", [{"pledged": 1}, {"pledged": 0}, {"nfip_limit": "1e1000"}, {"insurable_value": "0.001"}]
)
def test_contents_invalid_boolean_or_money_remains_indeterminate(change):
    record = {
        "pledged": True,
        "building_id": "S1",
        "nfip_limit": "100000",
        "insurable_value": "80000",
        "reference": "evidence",
        **change,
    }
    assert run(context(credit_request={"flood_contents_collateral": record})).outcome == "indeterminate"


def test_short_amount_without_original_note_with_term_over_one_year_is_not_exempt():
    result = run(context(credit_request={"note_amount": None, "requested_amount": Decimal("4000"), "term_months": 13}))
    assert result.outcome == "designated_loan"


def test_known_flood_zone_survives_missing_form_date():
    result = run(context(determinations=[determination(determination_date=None)]))
    assert result.outcome == "designated_loan"
    assert result.details["notice_required"] is True
    assert result.details["required_coverage"] == "250000.00"


def test_unpledged_contents_with_recorded_pledged_scope_is_a_conflict():
    record = {
        "pledged": False,
        "building_id": "S1",
        "nfip_limit": "100000",
        "insurable_value": "80000",
        "reference": "evidence",
    }
    assert run(context(credit_request={"flood_contents_collateral": record})).outcome == "indeterminate"


def test_detached_personal_exemption_wins_over_missing_small_loan_term():
    result = run(context(structures=[GARAGE], credit_request={"note_amount": Decimal("4000"), "term_months": None}))
    assert result.outcome == "exempt"
    assert result.details["exemption"] == "detached_non_residential_structure"


def test_state_owned_exemption_does_not_need_small_loan_amount():
    result = run(
        context(
            collateral={"state_owned_self_insured": True}, credit_request={"note_amount": None, "term_months": None}
        )
    )
    assert result.outcome == "exempt"
    assert result.details["exemption"] == "state_owned_self_insured"
