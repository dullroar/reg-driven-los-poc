"""AR-13 collateral evaluation type. Each test changes one thing in the usual context."""

from decimal import Decimal

import pytest

import los.rules  # noqa: F401
from los.rules.base import Result, RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-13")

PARAMS = {
    "fca_appraisal_certified_threshold": Decimal("1000000.00"),
    "fca_appraisal_licensed_threshold": Decimal("250000.00"),
    "fca_business_loan_appraisal_exemption": Decimal("1000000.00"),
}

DETAIL_KEYS = {
    "transaction_value",
    "exemption_basis",
    "hpml_appraisal_applies",
    "interior_visit_required",
    "second_appraisal_required",
    "income_capacity_documentation_required",
    "income_capacity_documentation_reason",
    "business_loan_exemption_reason",
}

NO_HPML = Result(
    "not_hpml",
    details={"appraisal_required": False, "principal_dwelling_collateral_id": None, "second_appraisal_required": False},
)

_DEFAULT = object()


def hpml(collateral_id="C1", second=False):
    """An AR-05 result that requires an HPML appraisal on one collateral."""
    return Result(
        "hpml",
        details={
            "appraisal_required": True,
            "principal_dwelling_collateral_id": collateral_id,
            "second_appraisal_required": second,
        },
    )


def context(
    *,
    value="500000.00",
    collateral_type="farm_real_estate",
    attached="Y",
    purpose="consumer",
    ar05=_DEFAULT,
    sources=((1, "N", "N"),),
    link_facts=None,
    amounts=None,
    sale_real_estate=None,
    cash_rental=None,
):
    """One collateral link CL1 from credit request CR1 to collateral C1.

    sources: one tuple (rank, depends_on_collateral_sale, depends_on_real_estate_rental) for each repayment source.
    amounts: other amount facts of the credit request, for example {"requested_amount": Decimal("300000.00")}.
    """
    collateral = {}
    if collateral_type is not None:
        collateral["collateral_type"] = collateral_type
    if attached is not None:
        collateral["attached_to_real_property"] = attached

    credit_request = dict(amounts or {})
    if value is not None:
        credit_request["transaction_value"] = Decimal(value)

    facts = {
        ("collateral", "C1"): collateral,
        ("collateral_link", "CL1"): dict(link_facts or {}),
        ("credit_request", "CR1"): credit_request,
    }
    source_ids = []
    for number, (rank, sale, rental, *future_income) in enumerate(sources, start=1):
        source_id = f"RS{number}"
        source_ids.append(source_id)
        facts[("repayment_source", source_id)] = {
            "rank": rank,
            "depends_on_collateral_sale": sale,
            "depends_on_real_estate_rental": rental,
            "depends_on_future_income_of_property": future_income[0] if future_income else "N",
        }
        if sale_real_estate is not None:
            facts[("repayment_source", source_id)]["depends_on_real_estate_sale"] = sale_real_estate
        if cash_rental is not None:
            facts[("repayment_source", source_id)]["depends_on_cash_rental_of_real_estate"] = cash_rental

    outcomes = {}
    if purpose is not None:
        outcomes[("AR-01", "CR1")] = purpose
    ar05_result = NO_HPML if ar05 is _DEFAULT else ar05
    if ar05_result is not None:
        outcomes[("AR-05", "CR1")] = ar05_result

    return RuleContext.for_test(
        facts=facts,
        children={("credit_request", "CR1", "repayment_source"): source_ids},
        parents={
            ("collateral_link", "CL1", "credit_request"): "CR1",
            ("collateral_link", "CL1", "collateral"): "C1",
        },
        params=PARAMS,
        outcomes=outcomes,
    )


def run(ctx):
    return evaluate("AR-13", ctx, "CL1")


def business_context(**kwargs):
    return context(
        link_facts={"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent"},
        amounts={"fca_business_loan_evidence": {"category": "business_entity", "reference": "DOC-1"}},
        sale_real_estate=kwargs.pop("sale_real_estate", "N"),
        **kwargs,
    )


def income_basis(integral, supports, rental=False, agriculture=False):
    return {
        "income_capacity_basis": {
            "integral_to_primary_repayment": integral,
            "supports_primary_repayment": supports,
            "rental_market_appeal": rental,
            "integral_to_agricultural_or_aquatic_operation": agriculture,
            "reference": "DOC-INCOME",
        }
    }


def test_unclaimed_consumer_home_does_not_wait_for_repayment_source():
    result = run(context(value="285000.00", collateral_type="dwelling_1_4", purpose="consumer", sources=()))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert not result.details["exemption_basis"]


def test_ar01_business_purpose_alone_does_not_prove_fca_business_exemption():
    result = run(context(value="900000.00", purpose="agricultural"))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert not result.details["exemption_basis"]


def test_claimed_fca_business_exemption_requires_rank_one_source():
    claim = {"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent"}
    proof = {"fca_business_loan_evidence": {"category": "business_entity", "reference": "DOC-1"}}
    result = run(context(value="900000.00", purpose="consumer", sources=(), link_facts=claim, amounts=proof))
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:child:repayment_source:rank_1" in result.missing_facts


def test_claimed_business_missing_source_preserves_independent_income_duty():
    claim = {"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent", **income_basis(True, True)}
    proof = {"fca_business_loan_evidence": {"category": "business_entity", "reference": "DOC-1"}}
    result = run(context(value="900000.00", sources=(), link_facts=claim, amounts=proof))
    assert result.outcome == "indeterminate"
    assert result.details["income_capacity_documentation_required"] is True
    assert "must be documented" in result.details["income_capacity_documentation_reason"]
    assert "credit_request:CR1:child:repayment_source:rank_1" in result.missing_facts


def test_claimed_fca_business_exemption_requires_all_real_estate_sale_evidence():
    claim = {"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent"}
    proof = {"fca_business_loan_evidence": {"category": "business_entity", "reference": "DOC-1"}}
    ctx = context(value="900000.00", purpose="consumer", link_facts=claim, amounts=proof)
    result = run(ctx)
    assert result.outcome == "indeterminate"
    assert "repayment_source:RS1:depends_on_real_estate_sale" in result.missing_facts


def test_claimed_fca_business_exemption_uses_explicit_all_real_estate_sale_and_cash_rental():
    claim = {"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent"}
    proof = {"fca_business_loan_evidence": {"category": "farming_individual", "reference": "DOC-1"}}
    result = run(context(value="900000.00", purpose="consumer", link_facts=claim, amounts=proof, sale_real_estate="N"))
    assert result.outcome == "valuation"
    assert result.details["exemption_basis"] == "business_loan_not_real_estate_dependent"


def test_claimed_fca_business_exemption_rejects_unproved_category():
    claim = {"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent"}
    result = run(context(value="900000.00", purpose="agricultural", link_facts=claim))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert "review" in result.details["business_loan_exemption_reason"]
    assert "credit_request:CR1:fca_business_loan_evidence" in result.missing_facts


def test_claimed_fca_business_exemption_does_not_choose_between_rank_one_sources():
    result = run(business_context(value="900000.00", sources=((1, "N", "N"), (1, "N", "N"))))
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:child:repayment_source:unique_rank_1" in result.missing_facts


@pytest.mark.parametrize(("required", "outcome"), [(True, "appraisal_certified"), (None, "indeterminate")])
def test_lien_not_required_exemption_requires_evidence(required, outcome):
    link = {"appraisal_exemption_claimed": "lien_not_required_other_reasons"}
    if required is not None:
        link["statutorily_required_lien"] = required
    assert run(context(value="1500000.00", link_facts=link)).outcome == outcome


def test_future_property_income_requires_documentation():
    result = run(context(value="600000.00", sources=((1, "N", "N", "Y"),), link_facts=income_basis(True, True)))
    assert result.details["income_capacity_documentation_required"] is True


# (1) Transaction value thresholds of 12 CFR 614.4260(b).


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("249999.99", "valuation"),
        ("250000.00", "valuation"),
        ("250000.01", "appraisal_licensed_or_certified"),
        ("999999.99", "appraisal_licensed_or_certified"),
        ("1000000.00", "appraisal_licensed_or_certified"),
        ("1000000.01", "appraisal_certified"),
    ],
)
def test_the_transaction_value_selects_the_evaluation_type(value, expected):
    result = run(context(value=value))
    assert result.outcome == expected
    assert result.details["transaction_value"] == value
    assert not result.details["exemption_basis"]


def test_details_hold_exactly_the_fixed_keys():
    result = run(context())
    assert set(result.details) == DETAIL_KEYS
    assert result.details["hpml_appraisal_applies"] is False
    assert result.details["interior_visit_required"] is False
    assert result.details["second_appraisal_required"] is False


def test_without_a_transaction_value_the_requested_amount_is_used():
    result = run(context(value=None, amounts={"requested_amount": Decimal("300000.00")}))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert result.details["transaction_value"] == "300000.00"


def test_without_a_transaction_value_the_note_amount_comes_before_the_requested_amount():
    amounts = {"note_amount": Decimal("1200000.00"), "requested_amount": Decimal("300000.00")}
    result = run(context(value=None, amounts=amounts))
    assert result.outcome == "appraisal_certified"
    assert result.details["transaction_value"] == "1200000.00"


# (2) Business loan exemption of 12 CFR 614.4260(c)(2).


@pytest.mark.parametrize("purpose", ["agricultural", "business_commercial"])
def test_a_business_loan_that_does_not_depend_on_real_estate_needs_only_a_valuation(purpose):
    result = run(business_context(value="900000.00", purpose=purpose))
    assert result.outcome == "valuation"
    assert result.details["exemption_basis"] == "business_loan_not_real_estate_dependent"


def test_a_business_loan_that_depends_on_cash_rental_gets_no_exemption():
    result = run(business_context(value="900000.00", purpose="agricultural", sources=((1, "N", "Y"),), cash_rental="Y"))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert not result.details["exemption_basis"]


def test_business_claim_distinguishes_cash_rental_from_other_rental():
    sources = ((1, "N", "Y"),)
    pending = run(business_context(value="900000.00", sources=sources))
    assert pending.outcome == "indeterminate"
    assert "repayment_source:RS1:depends_on_cash_rental_of_real_estate" in pending.missing_facts
    noncash = run(business_context(value="900000.00", sources=sources, cash_rental="N"))
    assert noncash.outcome == "valuation"


def test_a_business_loan_that_depends_on_the_sale_of_real_estate_gets_no_exemption():
    result = run(
        business_context(
            value="900000.00", purpose="business_commercial", sources=((1, "Y", "N"),), sale_real_estate="Y"
        )
    )
    assert result.outcome == "appraisal_licensed_or_certified"
    assert not result.details["exemption_basis"]


def test_the_business_loan_exemption_includes_the_exact_limit():
    result = run(business_context(value="1000000.00", purpose="agricultural"))
    assert result.outcome == "valuation"
    assert result.details["exemption_basis"] == "business_loan_not_real_estate_dependent"


def test_the_business_loan_exemption_ends_above_the_limit():
    result = run(business_context(value="1000000.01", purpose="agricultural"))
    assert result.outcome == "appraisal_certified"
    assert not result.details["exemption_basis"]


def test_a_consumer_loan_gets_no_business_loan_exemption():
    result = run(context(value="900000.00", purpose="consumer"))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert not result.details["exemption_basis"]


def test_only_the_rank_1_repayment_source_counts_for_the_exemption():
    sources = ((2, "N", "Y"), (1, "N", "N"))
    result = run(business_context(value="900000.00", purpose="agricultural", sources=sources))
    assert result.outcome == "valuation"
    assert result.details["exemption_basis"] == "business_loan_not_real_estate_dependent"


def test_a_rank_1_source_that_depends_on_rental_blocks_the_exemption_even_when_rank_2_does_not():
    sources = ((1, "N", "Y"), (2, "N", "N"))
    result = run(business_context(value="900000.00", purpose="agricultural", sources=sources, cash_rental="Y"))
    assert result.outcome == "appraisal_licensed_or_certified"


# (3) Claimed exemptions of 12 CFR 614.4260(c).


def test_an_abundance_of_caution_claim_with_the_flag_needs_only_a_valuation():
    link = {
        "appraisal_exemption_claimed": "abundance_of_caution",
        "taken_in_abundance_of_caution": True,
        "abundance_of_caution_assessment": {
            "reference": "Synthetic review",
            "five_factors_support_without_property": True,
            "decision_based_on_other_support": True,
        },
    }
    result = run(context(link_facts=link))
    assert result.outcome == "valuation"
    assert result.details["exemption_basis"] == "abundance_of_caution"


def test_an_abundance_of_caution_claim_without_the_flag_gives_no_exemption():
    result = run(context(link_facts={"appraisal_exemption_claimed": "abundance_of_caution"}))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert not result.details["exemption_basis"]


def test_an_abundance_of_caution_claim_with_the_flag_false_gives_no_exemption():
    link = {"appraisal_exemption_claimed": "abundance_of_caution", "taken_in_abundance_of_caution": False}
    result = run(context(link_facts=link))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert not result.details["exemption_basis"]


@pytest.mark.parametrize("basis", ["lien_not_required_other_reasons", "subsequent_transaction", "us_agency_guaranteed"])
def test_another_claimed_exemption_needs_only_a_valuation(basis):
    link = {"appraisal_exemption_claimed": basis, "statutorily_required_lien": False}
    result = run(context(value="1500000.00", link_facts=link))
    assert result.outcome == "valuation"
    assert result.details["exemption_basis"] == basis


# (4) The HPML appraisal rule of 12 CFR 1026.35(c) is stricter and wins.


def test_an_hpml_appraisal_on_a_small_loan_needs_at_least_a_licensed_appraiser():
    result = run(context(value="200000.00", collateral_type="dwelling_1_4", ar05=hpml()))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert result.details["hpml_appraisal_applies"] is True
    assert result.details["interior_visit_required"] is True
    assert result.details["second_appraisal_required"] is False


def test_the_hpml_second_appraisal_flag_is_copied():
    result = run(context(value="200000.00", collateral_type="dwelling_1_4", ar05=hpml(second=True)))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert result.details["second_appraisal_required"] is True


def test_an_hpml_appraisal_does_not_lower_a_certified_requirement():
    result = run(context(value="1200000.00", collateral_type="dwelling_1_4", ar05=hpml()))
    assert result.outcome == "appraisal_certified"
    assert result.details["hpml_appraisal_applies"] is True
    assert result.details["interior_visit_required"] is True


def test_an_hpml_appraisal_overrides_a_claimed_exemption():
    link = {"appraisal_exemption_claimed": "subsequent_transaction"}
    result = run(context(value="200000.00", collateral_type="dwelling_1_4", ar05=hpml(), link_facts=link))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert result.details["hpml_appraisal_applies"] is True


def test_an_hpml_appraisal_on_another_collateral_does_not_apply_here():
    result = run(context(value="200000.00", collateral_type="dwelling_1_4", ar05=hpml(collateral_id="C2")))
    assert result.outcome == "valuation"
    assert result.details["hpml_appraisal_applies"] is False
    assert result.details["interior_visit_required"] is False


@pytest.mark.parametrize("collateral_type", ["dwelling_1_4", "manufactured_home"])
def test_an_undecided_hpml_rule_is_indeterminate_for_a_dwelling(collateral_type):
    result = run(context(value="200000.00", collateral_type=collateral_type, ar05="indeterminate"))
    assert result.outcome == "indeterminate"


def test_an_absent_hpml_result_is_indeterminate_for_a_dwelling():
    result = run(context(value="200000.00", collateral_type="dwelling_1_4", ar05=None))
    assert result.outcome == "indeterminate"


def test_an_undecided_hpml_rule_does_not_matter_for_farm_real_estate():
    result = run(context(value="200000.00", collateral_type="farm_real_estate", ar05="indeterminate"))
    assert result.outcome == "valuation"


# (5) Collateral that is not real estate.


@pytest.mark.parametrize("collateral_type", ["equipment", "livestock", "crops", "inventory", "receivables"])
def test_collateral_that_is_not_real_estate(collateral_type):
    assert run(context(collateral_type=collateral_type)).outcome == "not_real_estate"


def test_a_manufactured_home_that_is_not_attached_is_not_real_estate():
    assert run(context(collateral_type="manufactured_home", attached="N")).outcome == "not_real_estate"


def test_a_manufactured_home_that_is_attached_is_real_estate():
    result = run(context(value="300000.00", collateral_type="manufactured_home", attached="Y"))
    assert result.outcome == "appraisal_licensed_or_certified"


def test_a_manufactured_home_with_unknown_attachment_is_indeterminate():
    result = run(context(collateral_type="manufactured_home", attached="Unknown"))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("collateral:C1:attached_to_real_property",)


@pytest.mark.parametrize(
    "collateral_type", ["farm_real_estate", "dwelling_1_4", "multifamily", "commercial_real_estate", "unimproved_land"]
)
def test_real_estate_types_are_evaluated_by_value(collateral_type):
    result = run(context(value="300000.00", collateral_type=collateral_type))
    assert result.outcome == "appraisal_licensed_or_certified"


# (6) Income and debt-servicing capacity of 12 CFR 614.4265(c).


def test_a_loan_over_the_licensed_threshold_that_depends_on_rental_needs_income_documentation():
    result = run(context(value="300000.00", sources=((1, "N", "Y"),), link_facts=income_basis(True, True)))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert result.details["income_capacity_documentation_required"] is True


def test_a_loan_over_the_licensed_threshold_that_depends_on_sale_needs_income_documentation():
    result = run(context(value="300000.00", sources=((1, "Y", "N"),), link_facts=income_basis(True, True)))
    assert result.details["income_capacity_documentation_required"] is True


def test_a_loan_at_the_licensed_threshold_needs_no_income_documentation():
    result = run(context(value="250000.00", sources=((1, "N", "Y"),)))
    assert result.outcome == "valuation"
    assert result.details["income_capacity_documentation_required"] is False


def test_a_loan_that_does_not_depend_on_real_estate_needs_no_income_documentation():
    result = run(context(value="300000.00", sources=((1, "N", "N"),), link_facts=income_basis(False, False)))
    assert result.details["income_capacity_documentation_required"] is False


# Missing facts.


def test_a_missing_collateral_type_is_indeterminate_and_names_the_fact():
    result = run(context(collateral_type=None))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("collateral:C1:collateral_type",)


def test_no_transaction_value_and_no_loan_amount_is_indeterminate():
    result = run(context(value=None))
    assert result.outcome == "indeterminate"
    assert result.missing_facts


def test_abundance_claim_needs_independent_support_assessment():
    link = {"appraisal_exemption_claimed": "abundance_of_caution", "taken_in_abundance_of_caution": True}
    result = run(context(link_facts=link))
    assert result.outcome == "appraisal_licensed_or_certified"
    assert "collateral_link:CL1:abundance_of_caution_assessment" in result.missing_facts
    assert "independent support assessment needs review" in result.rationale


@pytest.mark.parametrize("key", ["five_factors_support_without_property", "decision_based_on_other_support"])
def test_abundance_claim_does_not_apply_when_assessment_is_negative(key):
    assessment = {
        "reference": "Synthetic review",
        "five_factors_support_without_property": True,
        "decision_based_on_other_support": True,
    }
    assessment[key] = False
    link = {
        "appraisal_exemption_claimed": "abundance_of_caution",
        "taken_in_abundance_of_caution": True,
        "abundance_of_caution_assessment": assessment,
    }
    assert run(context(link_facts=link)).outcome == "appraisal_licensed_or_certified"
