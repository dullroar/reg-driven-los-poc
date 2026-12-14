"""AR-05 higher-priced mortgage loan. Each test changes one thing in a usual first-lien HPML context."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

import los.rules  # noqa: F401
from los.rules.base import Result, RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-05")

DETAIL_KEYS = {
    "rate_spread",
    "threshold",
    "escrow_required",
    "escrow_exemption",
    "appraisal_required",
    "appraisal_exemption",
    "second_appraisal_required",
    "second_appraisal_status",
    "second_appraisal_reason",
    "principal_dwelling_collateral_id",
}

CREDIT_REQUEST = {"credit_form": "closed_end", "term_months": 360, "requested_amount": Decimal("300000.00")}
LINK = {"lien_position": 1}
COLLATERAL = {"collateral_type": "dwelling_1_4", "attached_to_real_property": "Y"}
PRICING = {"rate_set_date": date(2027, 3, 1), "rate_spread": Decimal("1.500")}
PARAMS = {
    "hpml_spread_first_lien_conforming": Decimal("1.500"),
    "hpml_spread_first_lien_jumbo": Decimal("2.500"),
    "hpml_spread_subordinate": Decimal("3.500"),
    "conforming_limit.2027.baseline_1_unit": Decimal("855400.00"),
    "hpml_appraisal_exemption.2027.amount": Decimal("35500.00"),
    "hpml_small_creditor_escrow_exempt": "N",
    "hpml_second_appraisal_days_1": 90,
    "hpml_second_appraisal_pct_1": Decimal("10"),
    "hpml_second_appraisal_days_2": 180,
    "hpml_second_appraisal_pct_2": Decimal("20"),
}


def context(
    *,
    credit_request=None,
    link=None,
    collateral=None,
    pricing=None,
    extra_pricing=None,
    purposes=("refinance_debt",),
    ar03="covered",
    ar22=None,
    principal_dwelling=True,
    params=None,
    as_of=date(2027, 3, 1),
    drop=(),
):
    """Credit request CR1 of application APP1, secured through link CL1 by collateral C1, priced by PT1.

    Each keyword adds or replaces facts. `extra_pricing` adds more pricing_terms rows after PT1.
    `drop` removes facts, each as ("entity", "id", "attribute").
    """
    facts = {
        ("credit_request", "CR1"): {**CREDIT_REQUEST, **(credit_request or {})},
        ("collateral_link", "CL1"): {**LINK, **(link or {})},
        ("collateral", "C1"): {**COLLATERAL, **(collateral or {})},
        ("pricing_terms", "PT1"): {**PRICING, **(pricing or {})},
    }
    facts[("credit_request", "CR1")].setdefault("expected_closing_date", date(2027, 3, 1))
    pricing_ids = ["PT1"]
    for pricing_id, row in (extra_pricing or {}).items():
        pricing_ids.append(pricing_id)
        facts[("pricing_terms", pricing_id)] = dict(row)
    # Synthetic comparable APOR proof supports the existing spread assertions.
    for pricing_id in pricing_ids:
        row = facts[("pricing_terms", pricing_id)]
        row.setdefault("apor", Decimal("5"))
        row.setdefault("apr", row["apor"] + row["rate_spread"])
        row.setdefault("apor_table_date", row["rate_set_date"])
        row.setdefault("rate_type", "fixed")
        row.setdefault("apor_term_used", 30)
        row.setdefault("apor_comparable_term_months", facts[("credit_request", "CR1")].get("term_months", 360))
    allocation_ids = []
    for number, use in enumerate(purposes, start=1):
        allocation_ids.append(f"PA{number}")
        facts[("purpose_allocation", f"PA{number}")] = {"use_of_proceeds": use}
    for entity, entity_id, attribute in drop:
        del facts[(entity, entity_id)][attribute]

    dwelling_flags = Result(
        "evaluated",
        details={
            "dwelling_reg_b": True,
            "dwelling_reg_c": True,
            "principal_dwelling_reg_z": principal_dwelling,
            "residential_improved_real_estate_flood": True,
        },
    )
    outcomes = {("AR-02", "C1"): dwelling_flags}
    if ar03 is not None:
        outcomes[("AR-03", "CR1")] = ar03
    if ar22 is not None:
        outcomes[("AR-22", "CR1")] = ar22
    ctx = RuleContext.for_test(
        facts=facts,
        children={
            ("credit_request", "CR1", "collateral_link"): ["CL1"],
            ("credit_request", "CR1", "pricing_terms"): pricing_ids,
            ("credit_request", "CR1", "purpose_allocation"): allocation_ids,
            ("collateral", "C1", "collateral_link"): ["CL1"],
        },
        parents={
            ("credit_request", "CR1", "application"): "APP1",
            ("collateral_link", "CL1", "collateral"): "C1",
            ("collateral_link", "CL1", "credit_request"): "CR1",
        },
        params={**PARAMS, **(params or {})},
        outcomes=outcomes,
        as_of=as_of,
    )
    ctx._source.matched_release = lambda: "test-release"
    ctx._source.hpml_apor_matches = lambda *args: True
    return ctx


def seller_facts(days_held, acquisition_price, contract_price):
    """Seller facts of a purchase: the contract is on 2027-02-01, the seller acquired `days_held` days before."""
    contract_date = date(2027, 2, 1)
    return {
        "seller_acquisition_date": contract_date - timedelta(days=days_held),
        "seller_acquisition_price": Decimal(acquisition_price),
        "contract_date": contract_date,
        "contract_price": Decimal(contract_price),
    }


def documented_prior_sale(ctx):
    """Provide explicit test-source provenance without changing the resale boundary facts."""
    facts = ctx._source._facts[("collateral", "C1")]
    fields = ("seller_acquisition_date", "contract_date", "seller_acquisition_price", "contract_price")
    evidence = {
        "request_id": "CR1",
        "collateral_id": "C1",
        "written_sources_reviewed": True,
        "conflicting_information": False,
        "sale_price_is_actual": True,
        "document_id": "D1",
        "contract_document_id": "D2",
        "document_versions": {"D1": {}, "D2": {}},
        "fact_versions": {name: f"test:collateral:C1:{name}" for name in fields if name in facts},
        "pricing_versions": {
            pricing_id: {
                field: f"test:pricing_terms:{pricing_id}:{field}"
                if field in ctx._source._facts[("pricing_terms", pricing_id)]
                else None
                for field in ("rate_set_date", "rate_spread", "note_rate", "rate_type", "apr")
            }
            for pricing_id in ctx.children("credit_request", "CR1", "pricing_terms")
        },
    }
    ctx._source._facts[("credit_request", "CR1")]["hpml_prior_sale_evidence"] = evidence
    ctx._source.documented_request_fact = lambda request, attribute, version, value: (
        request == "CR1" and attribute == "hpml_prior_sale_evidence" and value == evidence
    )
    return ctx


def run(ctx):
    return evaluate("AR-05", ctx, "CR1")


# (1) AT-08 values on a first-lien conforming loan.


def test_spread_at_the_conforming_threshold_is_hpml():
    result = run(context(pricing={"rate_spread": Decimal("1.500")}))
    assert result.outcome == "hpml"
    assert result.details["rate_spread"] == "1.500"
    assert result.details["threshold"] == "1.500"
    assert result.details["principal_dwelling_collateral_id"] == "C1"


def test_spread_below_the_conforming_threshold_is_not_hpml():
    result = run(context(pricing={"rate_spread": Decimal("1.499")}))
    assert result.outcome == "not_hpml"
    assert result.details["rate_spread"] == "1.499"
    assert result.details["threshold"] == "1.500"


def test_an_hpml_result_has_exactly_the_fixed_detail_keys():
    assert set(run(context()).details) == DETAIL_KEYS


def test_a_loan_at_the_conforming_limit_uses_the_conforming_spread():
    ctx = context(credit_request={"requested_amount": Decimal("855400.00")}, pricing={"rate_spread": Decimal("1.500")})
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["threshold"] == "1.500"


# (2) Jumbo first lien.


@pytest.mark.parametrize(("spread", "outcome"), [("2.499", "not_hpml"), ("2.500", "hpml")])
def test_jumbo_first_lien_uses_the_jumbo_spread(spread, outcome):
    ctx = context(
        credit_request={"requested_amount": Decimal("855400.01"), "hpml_limit_evidence": baseline_evidence()},
        collateral={"county_fips": "01001", "residential_units": 1},
        pricing={"rate_spread": Decimal(spread)},
    )
    result = run(ctx)
    assert result.outcome == outcome
    assert result.details["threshold"] == "2.500"


def test_the_note_amount_comes_before_the_requested_amount():
    ctx = context(
        credit_request={
            "requested_amount": Decimal("300000.00"),
            "note_amount": Decimal("900000.00"),
            "hpml_limit_evidence": baseline_evidence(),
        },
        collateral={"county_fips": "01001", "residential_units": 1},
        pricing={"rate_spread": Decimal("2.000")},
    )
    result = run(ctx)
    assert result.outcome == "not_hpml"
    assert result.details["threshold"] == "2.500"


def baseline_evidence():
    """The existing boundary tests now include the missing county limit proof."""
    return {
        "collateral_id": "C1",
        "county_fips": "01001",
        "units": 1,
        "year": 2027,
        "rate_set_date": "2027-03-01",
        "pricing_terms_id": "PT1",
        "amount": "855400",
        "source_sha256": "e51647a55f183588a8c6848daf6e25affb0b36f9d9695ebe9efad51573e5398c",
        "bundle_id": "test-release",
    }


def test_above_baseline_needs_matching_area_limit():
    ctx = context(credit_request={"requested_amount": Decimal("900000")}, pricing={"rate_spread": Decimal("2")})
    assert run(ctx).outcome == "indeterminate"


def test_high_cost_limit_uses_conforming_spread():
    evidence = {**baseline_evidence(), "county_fips": "15003", "amount": "1283100"}
    ctx = context(
        credit_request={"requested_amount": Decimal("900000"), "hpml_limit_evidence": evidence},
        collateral={"county_fips": "15003", "residential_units": 1},
        pricing={"rate_spread": Decimal("2")},
    )
    assert run(ctx).outcome == "hpml"


def test_assessment_2026_limit_and_2027_baseline():
    source = "37bcc60143ee4f58ea2be1f6467122a99df7ba4ef71a11ff3c1cfe1fa81f2fd6"
    evidence = {
        **baseline_evidence(),
        "year": 2026,
        "rate_set_date": "2026-06-01",
        "amount": "832750",
        "source_sha256": source,
    }
    ctx = context(
        credit_request={"requested_amount": Decimal("900000"), "hpml_limit_evidence": evidence},
        collateral={"county_fips": "01001", "residential_units": 1},
        pricing={"rate_set_date": date(2026, 6, 1), "rate_spread": Decimal("2")},
        params={"conforming_limit.2026.baseline_1_unit": Decimal("832750")},
    )
    assert run(ctx).outcome == "not_hpml"
    assert (
        run(
            context(credit_request={"requested_amount": Decimal("400000")}, pricing={"rate_spread": Decimal("2")})
        ).outcome
        == "hpml"
    )


def test_stale_limit_and_future_apor_are_indeterminate():
    evidence = {**baseline_evidence(), "year": 2026}
    ctx = context(
        credit_request={"requested_amount": Decimal("900000"), "hpml_limit_evidence": evidence},
        collateral={"county_fips": "01001", "residential_units": 1},
    )
    assert run(ctx).outcome == "indeterminate"
    assert run(context(as_of=date(2027, 2, 28))).outcome == "indeterminate"


def test_limit_from_another_release_is_indeterminate():
    evidence = {**baseline_evidence(), "bundle_id": "old-release"}
    ctx = context(
        credit_request={"requested_amount": Decimal("900000"), "hpml_limit_evidence": evidence},
        collateral={"county_fips": "01001", "residential_units": 1},
    )
    assert run(ctx).outcome == "indeterminate"


def test_revised_pricing_cannot_reuse_prior_sale_review():
    ctx = documented_prior_sale(
        context(purposes=("purchase_dwelling",), collateral=seller_facts(200, "100000", "105000"))
    )
    assert run(ctx).details["second_appraisal_status"] == "not_required"
    original = ctx._source.fact

    def revised(entity, entity_id, attribute):
        found = original(entity, entity_id, attribute)
        if entity == "pricing_terms" and attribute == "rate_type" and found:
            return found[0], "revised-pricing-version"
        return found

    ctx._source.fact = revised
    assert run(ctx).details["second_appraisal_status"] == "pending"


# (3) Subordinate lien.


@pytest.mark.parametrize(("spread", "outcome"), [("3.499", "not_hpml"), ("3.500", "hpml")])
def test_subordinate_lien_uses_the_subordinate_spread(spread, outcome):
    result = run(context(link={"lien_position": 2}, pricing={"rate_spread": Decimal(spread)}))
    assert result.outcome == outcome
    assert result.details["threshold"] == "3.500"


def test_a_large_subordinate_lien_still_uses_the_subordinate_spread():
    ctx = context(
        link={"lien_position": 2},
        credit_request={"requested_amount": Decimal("900000.00")},
        pricing={"rate_spread": Decimal("3.000")},
    )
    result = run(ctx)
    assert result.outcome == "not_hpml"
    assert result.details["threshold"] == "3.500"


def test_the_pricing_terms_with_the_latest_rate_set_date_decide():
    ctx = context(
        pricing={"rate_set_date": date(2027, 3, 1), "rate_spread": Decimal("1.600")},
        extra_pricing={"PT2": {"rate_set_date": date(2027, 1, 15), "rate_spread": Decimal("1.000")}},
    )
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["rate_spread"] == "1.600"


# (4) and (5) Not applicable.


@pytest.mark.parametrize("ar03", ["exempt_business_or_agricultural_purpose", "exempt_not_a_natural_person"])
def test_a_credit_exempt_from_regulation_z_is_not_applicable(ar03):
    assert run(context(ar03=ar03)).outcome == "not_applicable"


def test_an_undecided_regulation_z_coverage_is_indeterminate():
    assert run(context(ar03="indeterminate")).outcome == "indeterminate"


def test_open_end_credit_is_not_applicable():
    assert run(context(credit_request={"credit_form": "open_end"})).outcome == "not_applicable"


def test_no_principal_dwelling_collateral_is_not_applicable():
    assert run(context(principal_dwelling=False)).outcome == "not_applicable"


def test_not_hpml_sets_the_escrow_and_appraisal_flags_to_false():
    result = run(context(pricing={"rate_spread": Decimal("1.000")}))
    assert result.outcome == "not_hpml"
    assert result.details["escrow_required"] is False
    assert result.details["appraisal_required"] is False
    assert result.details["second_appraisal_required"] is False


# (6) and (7) Escrow.


def test_a_first_lien_hpml_requires_escrow_and_an_appraisal():
    result = run(context())
    assert result.outcome == "hpml"
    assert result.details["escrow_required"] is True
    assert not result.details["escrow_exemption"]
    assert result.details["appraisal_required"] is True
    assert not result.details["appraisal_exemption"]
    assert result.details["second_appraisal_required"] is False


@pytest.mark.parametrize(
    ("overrides", "exemption"),
    [
        ({"collateral": {"cooperative_unit": True}}, "cooperative_unit"),
        ({"credit_request": {"initial_construction_of_dwelling": True}}, "initial_construction"),
        ({"credit_request": {"bridge_loan": True, "term_months": 12}}, "bridge_loan_12_months"),
        ({"credit_request": {"reverse_mortgage": True}}, "reverse_mortgage"),
        ({"credit_request": {"pace_financing": True}}, "pace"),
        ({"params": {"hpml_small_creditor_escrow_exempt": "Y"}}, "small_creditor"),
    ],
)
def test_each_escrow_exemption(overrides, exemption):
    result = run(context(**overrides))
    assert result.outcome == "hpml"
    assert result.details["escrow_required"] is False
    assert result.details["escrow_exemption"] == exemption


def test_a_bridge_loan_over_12_months_has_no_escrow_exemption():
    result = run(context(credit_request={"bridge_loan": True, "term_months": 13}))
    assert result.outcome == "hpml"
    assert result.details["escrow_required"] is True
    assert not result.details["escrow_exemption"]


def test_a_subordinate_lien_hpml_requires_no_escrow():
    result = run(context(link={"lien_position": 2}, pricing={"rate_spread": Decimal("3.500")}))
    assert result.outcome == "hpml"
    assert result.details["escrow_required"] is False


# (8) Appraisal.


@pytest.mark.parametrize(
    ("overrides", "exemption"),
    [
        ({"ar22": Result("qualified_mortgage", details={"qm_status": "qualified"})}, "qualified_mortgage"),
        ({"credit_request": {"requested_amount": Decimal("35500.00")}}, "small_loan"),
        ({"credit_request": {"initial_construction_of_dwelling": True}}, "initial_construction"),
        ({"credit_request": {"bridge_loan": True, "term_months": 12}}, "bridge_loan_12_months"),
        ({"credit_request": {"reverse_mortgage": True}}, "reverse_mortgage"),
    ],
)
def test_each_appraisal_exemption(overrides, exemption):
    result = run(context(**overrides))
    assert result.outcome == "hpml"
    assert result.details["appraisal_required"] is False
    assert result.details["appraisal_exemption"] == exemption


@pytest.mark.parametrize(
    "overrides",
    [
        {"credit_request": {"requested_amount": Decimal("35500.01")}},
        {"collateral": {"collateral_type": "manufactured_home", "attached_to_real_property": "Y"}},
        {"credit_request": {"bridge_loan": True, "term_months": 13}},
    ],
)
def test_an_appraisal_is_required_just_outside_an_exemption(overrides):
    result = run(context(**overrides))
    assert result.outcome == "hpml"
    assert result.details["appraisal_required"] is True
    assert not result.details["appraisal_exemption"]


# (9) and (10) Second appraisal.


@pytest.mark.parametrize(
    ("days_held", "acquisition_price", "contract_price", "required"),
    [
        (85, "200000.00", "220001.00", True),
        (85, "200000.00", "220000.00", False),
        (90, "200000.00", "220001.00", True),
        (91, "200000.00", "220001.00", False),
        (91, "200000.00", "240001.00", True),
        (180, "200000.00", "240001.00", True),
        (180, "200000.00", "240000.00", False),
        (181, "200000.00", "240001.00", False),
    ],
)
def test_second_appraisal_on_a_purchase(days_held, acquisition_price, contract_price, required):
    ctx = documented_prior_sale(
        context(
            purposes=("purchase_dwelling",),
            collateral=seller_facts(days_held, acquisition_price, contract_price),
        )
    )
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["appraisal_required"] is True
    assert result.details["second_appraisal_required"] is required


def test_no_second_appraisal_when_the_credit_is_not_a_purchase():
    ctx = context(purposes=("refinance_debt",), collateral=seller_facts(85, "200000.00", "300000.00"))
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["second_appraisal_required"] is False


def test_no_second_appraisal_when_no_appraisal_is_required():
    ctx = context(
        purposes=("purchase_dwelling",), ar22=Result("qualified_mortgage", details={"qm_status": "qualified"})
    )
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["appraisal_required"] is False
    assert result.details["second_appraisal_required"] is False


@pytest.mark.spec("AT-90")
def test_atr_exclusion_and_legacy_qm_flag_do_not_supply_qm_appraisal_exemption():
    ctx = context(credit_request={"qualified_mortgage": True}, ar22=Result("not_applicable"))
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["appraisal_required"] is True


def test_an_absent_seller_fact_keeps_hpml_second_appraisal_pending():
    ctx = context(
        purposes=("purchase_dwelling",),
        collateral=seller_facts(85, "200000.00", "220001.00"),
        drop=(("collateral", "C1", "seller_acquisition_date"),),
    )
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["second_appraisal_status"] == "pending"
    assert result.missing_facts == ("collateral:C1:seller_acquisition_date",)


@pytest.mark.spec("AT-23")
def test_hpml_status_is_known_while_second_appraisal_facts_are_missing():
    ctx = context(purposes=("purchase_dwelling",))
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["rate_spread"] == "1.500"
    assert result.details["escrow_required"] is True
    assert result.details["appraisal_required"] is True
    assert result.details["second_appraisal_status"] == "pending"
    assert result.details["second_appraisal_required"] is None
    assert "collateral:C1:seller_acquisition_date" in result.missing_facts
    assert "pricing_terms:PT1:rate_spread" in ctx.facts_read


def test_hpml_status_survives_unknown_bridge_term_without_guessing_duties():
    ctx = context(
        purposes=("purchase_dwelling",),
        credit_request={"bridge_loan": True},
        drop=(("credit_request", "CR1", "term_months"),),
    )
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["escrow_required"] is None
    assert result.details["appraisal_required"] is None
    assert result.details["second_appraisal_required"] is None
    assert result.details["second_appraisal_status"] == "pending"
    assert "credit_request:CR1:term_months" in result.missing_facts
    assert "first appraisal requirement" in result.details["second_appraisal_reason"]


def test_hpml_refinance_needs_no_second_appraisal_with_unknown_bridge_term():
    ctx = context(credit_request={"bridge_loan": True}, drop=(("credit_request", "CR1", "term_months"),))
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["escrow_required"] is None and result.details["appraisal_required"] is None
    assert result.details["second_appraisal_status"] == "not_required"
    assert result.details["second_appraisal_required"] is False


def test_hpml_second_appraisal_status_resolves_with_facts():
    ctx = context(purposes=("purchase_dwelling",), collateral=seller_facts(90, "200000.00", "220001.00"))
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["second_appraisal_status"] == "required"
    assert result.details["second_appraisal_required"] is True


def test_hpml_old_seller_acquisition_needs_no_price_to_decide():
    facts = seller_facts(181, "200000.00", "220001.00")
    del facts["seller_acquisition_price"]
    del facts["contract_price"]
    result = run(documented_prior_sale(context(purposes=("purchase_dwelling",), collateral=facts)))
    assert result.outcome == "hpml"
    assert result.details["second_appraisal_status"] == "not_required"
    assert result.details["second_appraisal_required"] is False
    assert "outside the resale window" in result.details["second_appraisal_reason"]


def test_hpml_without_a_purpose_does_not_assume_a_nonpurchase():
    result = run(context(purposes=()))
    assert result.outcome == "hpml"
    assert result.details["second_appraisal_status"] == "pending"
    assert result.details["second_appraisal_required"] is None
    assert result.missing_facts == ("credit_request:CR1:child:purpose_allocation",)
    assert "credit purpose" in result.details["second_appraisal_reason"]


def test_hpml_invalid_seller_chronology_stays_pending():
    result = run(context(purposes=("purchase_dwelling",), collateral=seller_facts(-1, "200000", "220001")))
    assert result.outcome == "hpml"
    assert result.details["second_appraisal_status"] == "pending"
    assert result.details["second_appraisal_required"] is None
    assert "after the consumer agreement" in result.details["second_appraisal_reason"]


# Missing facts.


def test_a_missing_credit_form_is_indeterminate_and_names_the_fact():
    result = run(context(drop=(("credit_request", "CR1", "credit_form"),)))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("credit_request:CR1:credit_form",)


def test_a_missing_rate_spread_is_indeterminate_and_names_the_fact():
    result = run(context(drop=(("pricing_terms", "PT1", "rate_spread"),)))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("pricing_terms:PT1:rate_spread",)


def test_streamlined_refinance_claim_without_criteria_is_not_a_proven_exemption():
    result = run(context(credit_request={"streamlined_refinance": True}))
    assert result.outcome == "hpml"
    assert result.details["appraisal_required"] is None
    assert result.details["escrow_required"] is True


def test_manufactured_home_is_not_a_mobile_home_appraisal_exemption():
    result = run(context(collateral={"collateral_type": "manufactured_home", "attached_to_real_property": "N"}))
    assert result.outcome == "hpml"
    assert result.details["appraisal_required"] is True


def test_small_loan_exemption_uses_expected_consummation_year_not_rate_year():
    params = {
        "conforming_limit.2026.baseline_1_unit": Decimal("832750"),
        "hpml_appraisal_exemption.2026.amount": Decimal("34200"),
    }
    base = {"requested_amount": Decimal("35000")}
    pricing = {"rate_set_date": date(2026, 12, 1)}
    prior = run(
        context(credit_request={**base, "expected_closing_date": date(2026, 12, 30)}, pricing=pricing, params=params)
    )
    later = run(
        context(credit_request={**base, "expected_closing_date": date(2027, 1, 4)}, pricing=pricing, params=params)
    )
    assert prior.details["appraisal_required"] is True
    assert later.details["appraisal_required"] is False
    assert later.details["appraisal_exemption"] == "small_loan"
    unknown = run(
        context(
            credit_request=base,
            pricing=pricing,
            params=params,
            drop=(("credit_request", "CR1", "expected_closing_date"),),
        )
    )
    assert unknown.details["appraisal_required"] is None
    independent = run(
        context(
            credit_request={**base, "reverse_mortgage": True},
            pricing=pricing,
            params=params,
            drop=(("credit_request", "CR1", "expected_closing_date"),),
        )
    )
    assert independent.details["appraisal_exemption"] == "reverse_mortgage"


def test_missing_or_contradictory_closing_date_does_not_hold_amount_above_published_limits():
    params = {
        "conforming_limit.2026.baseline_1_unit": Decimal("832750"),
        "hpml_appraisal_exemption.2026.amount": Decimal("34200"),
    }
    pricing = {"rate_set_date": date(2026, 12, 1)}
    for closing in (None, date(2026, 11, 30)):
        result = run(
            context(
                credit_request={"requested_amount": Decimal("35501"), "expected_closing_date": closing},
                pricing=pricing,
                params=params,
                as_of=date(2026, 12, 1),
            )
        )
        assert result.details["appraisal_required"] is True
        assert result.details["appraisal_exemption"] == ""
        at_next_limit = run(
            context(
                credit_request={"requested_amount": Decimal("35500"), "expected_closing_date": closing},
                pricing=pricing,
                params=params,
                as_of=date(2026, 12, 1),
            )
        )
        assert at_next_limit.details["appraisal_required"] is None
    unsupported = run(
        context(
            credit_request={"requested_amount": Decimal("300000"), "expected_closing_date": date(2028, 1, 1)},
            pricing=pricing,
            params=params,
        )
    )
    assert unsupported.details["appraisal_required"] is None
    # A historical rate must not hide a later, published evaluation-year horizon.
    later = run(
        context(
            credit_request={"requested_amount": Decimal("36000"), "expected_closing_date": None},
            pricing=pricing,
            params={**params, "hpml_appraisal_exemption.2028.amount": Decimal("37000")},
        )
    )
    assert later.details["appraisal_required"] is None
