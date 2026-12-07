"""AR-18 risk-based pricing notice. Each test names the case of the rule that it proves."""

from datetime import date

import pytest

import los.rules  # noqa: F401
from los.rules.base import RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-18")

HOME = {"collateral_type": "dwelling_1_4", "residential_units": 1, "attached_to_real_property": "Y"}
VEHICLE = {"collateral_type": "equipment", "residential_units": 0, "attached_to_real_property": "N"}
RATE_SET = date(2027, 3, 1)


def context(
    purpose="consumer",
    reports=None,
    collaterals=(HOME,),
    terms=(("PT1", RATE_SET, "Y"),),
    others=(),
    named=None,
):
    """One application APP1 with one credit request CR1 and one applicant P1.

    reports:     {credit report ID: used_in_pricing} of the applicant P1.
    collaterals: one fact dict for each linked collateral. Empty means an unsecured loan.
    terms:       (pricing terms ID, rate_set_date, materially_less_favorable_terms or None).
    others:      more parties, each (role, {credit report ID: used_in_pricing}).
    named:       {pricing terms ID: the credit report ID that the pricing used}.
    """
    if reports is None:
        reports = {"CRPT1": True}
    facts = {}
    children = {}
    parents = {("credit_request", "CR1", "application"): "APP1"}

    party_links = []
    for number, (role, party_reports) in enumerate((("applicant", reports), *others), start=1):
        link_id, party_id = f"AP{number}", f"P{number}"
        party_links.append(link_id)
        facts[("application_party", link_id)] = {"role": role}
        parents[("application_party", link_id, "party")] = party_id
        children[("party", party_id, "credit_report")] = list(party_reports)
        for report_id, used in party_reports.items():
            facts[("credit_report", report_id)] = {"used_in_pricing": used}
    children[("application", "APP1", "application_party")] = party_links

    collateral_links = []
    for number, collateral_facts in enumerate(collaterals, start=1):
        link_id, collateral_id = f"CL{number}", f"C{number}"
        collateral_links.append(link_id)
        parents[("collateral_link", link_id, "collateral")] = collateral_id
        facts[("collateral", collateral_id)] = dict(collateral_facts)
    children[("credit_request", "CR1", "collateral_link")] = collateral_links

    terms_ids = []
    for terms_id, rate_set_date, less_favorable in terms:
        terms_ids.append(terms_id)
        row = {"rate_set_date": rate_set_date}
        if less_favorable is not None:
            row["materially_less_favorable_terms"] = less_favorable
        if terms_id in (named or {}):
            row["used_credit_report_id"] = named[terms_id]
        facts[("pricing_terms", terms_id)] = row
    children[("credit_request", "CR1", "pricing_terms")] = terms_ids

    return RuleContext.for_test(
        facts=facts,
        children=children,
        parents=parents,
        outcomes={("AR-01", "CR1"): purpose} if purpose is not None else {},
    )


@pytest.mark.parametrize("purpose", ["agricultural", "business_commercial"])
def test_agricultural_or_business_credit_is_not_applicable(purpose):
    result = evaluate("AR-18", context(purpose=purpose), "CR1")
    assert result.outcome == "not_applicable"
    assert result.details["reason"] == "business_or_agricultural_credit"


def test_an_undecided_purpose_is_indeterminate():
    assert evaluate("AR-18", context(purpose=None), "CR1").outcome == "indeterminate"


def test_a_consumer_home_loan_with_a_report_used_in_pricing_uses_the_exception():
    result = evaluate("AR-18", context(), "CR1")
    assert result.outcome == "score_disclosure_exception"
    assert result.details["credit_report_ids"] == ["CRPT1"]
    assert not result.details.get("reason")


def test_the_exception_does_not_need_the_terms_fact():
    ctx = context(terms=(("PT1", RATE_SET, None),))
    assert evaluate("AR-18", ctx, "CR1").outcome == "score_disclosure_exception"


@pytest.mark.parametrize(
    ("collateral", "outcome"),
    [
        (
            {"collateral_type": "dwelling_1_4", "residential_units": 4, "attached_to_real_property": "Y"},
            "score_disclosure_exception",
        ),
        (
            {"collateral_type": "multifamily", "residential_units": 5, "attached_to_real_property": "Y"},
            "notice_required",
        ),
    ],
)
def test_the_exception_stops_above_four_units(collateral, outcome):
    assert evaluate("AR-18", context(collaterals=(collateral,)), "CR1").outcome == outcome


def test_a_manufactured_home_that_is_not_real_property_gets_no_exception():
    home = {"collateral_type": "manufactured_home", "residential_units": 1, "attached_to_real_property": "N"}
    assert evaluate("AR-18", context(collaterals=(home,)), "CR1").outcome == "notice_required"


def test_a_consumer_vehicle_loan_with_less_favorable_terms_needs_the_notice():
    result = evaluate("AR-18", context(collaterals=(VEHICLE,)), "CR1")
    assert result.outcome == "notice_required"
    assert result.details["credit_report_ids"] == ["CRPT1"]
    assert not result.details.get("reason")


def test_a_consumer_vehicle_loan_with_terms_not_less_favorable_is_not_applicable():
    ctx = context(collaterals=(VEHICLE,), terms=(("PT1", RATE_SET, "N"),))
    result = evaluate("AR-18", ctx, "CR1")
    assert result.outcome == "not_applicable"
    assert result.details["reason"] == "terms_not_materially_less_favorable"


def test_no_report_used_in_pricing_is_not_applicable():
    ctx = context(reports={"CRPT1": False}, collaterals=(VEHICLE,), terms=(("PT1", RATE_SET, None),))
    result = evaluate("AR-18", ctx, "CR1")
    assert result.outcome == "not_applicable"
    assert result.details["reason"] == "no_consumer_report_used_in_pricing"


def test_no_report_at_all_is_not_applicable():
    result = evaluate("AR-18", context(reports={}, collaterals=(VEHICLE,)), "CR1")
    assert result.outcome == "not_applicable"
    assert result.details["reason"] == "no_consumer_report_used_in_pricing"


def test_a_report_of_a_guarantor_does_not_count():
    ctx = context(reports={"CRPT1": False}, collaterals=(VEHICLE,), others=(("guarantor", {"CRPT2": True}),))
    result = evaluate("AR-18", ctx, "CR1")
    assert result.outcome == "not_applicable"
    assert result.details["reason"] == "no_consumer_report_used_in_pricing"


def test_the_report_ids_are_the_sorted_reports_used_in_pricing():
    ctx = context(reports={"CRPT3": True, "CRPT2": False, "CRPT1": True}, collaterals=(VEHICLE,))
    result = evaluate("AR-18", ctx, "CR1")
    assert result.outcome == "notice_required"
    assert result.details["credit_report_ids"] == ["CRPT1", "CRPT3"]


def test_an_absent_terms_fact_on_an_unsecured_consumer_loan_is_indeterminate():
    ctx = context(collaterals=(), terms=(("PT1", RATE_SET, None),))
    result = evaluate("AR-18", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("pricing_terms:PT1:materially_less_favorable_terms",)


def test_unknown_terms_are_indeterminate():
    ctx = context(collaterals=(), terms=(("PT1", RATE_SET, "Unknown"),))
    result = evaluate("AR-18", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("pricing_terms:PT1:materially_less_favorable_terms",)


def test_the_pricing_terms_with_the_latest_rate_set_date_decide():
    ctx = context(
        collaterals=(VEHICLE,),
        terms=(("PT2", date(2027, 3, 10), "N"), ("PT1", date(2027, 3, 1), "Y")),
    )
    result = evaluate("AR-18", ctx, "CR1")
    assert result.outcome == "not_applicable"
    assert result.details["reason"] == "terms_not_materially_less_favorable"


def test_a_missing_collateral_type_is_indeterminate_and_names_the_fact():
    collateral = {"residential_units": 1, "attached_to_real_property": "Y"}
    result = evaluate("AR-18", context(collaterals=(collateral,)), "CR1")
    assert result.outcome == "indeterminate"
    assert "collateral:C1:collateral_type" in result.missing_facts


TWO_USED = {"CRPT1": True, "CRPT2": True}


@pytest.mark.spec("174")
def test_the_report_that_the_pricing_names_is_the_only_one_read():
    ctx = context(reports=TWO_USED, collaterals=(VEHICLE,), named={"PT1": "CRPT2"})
    result = evaluate("AR-18", ctx, "CR1")
    assert result.outcome == "notice_required"
    assert result.details["credit_report_ids"] == ["CRPT2"]
    assert "pricing_terms:PT1:used_credit_report_id" in ctx.facts_read


def test_a_named_report_needs_no_use_flag():
    ctx = context(reports={"CRPT1": "Unknown"}, collaterals=(VEHICLE,), named={"PT1": "CRPT1"})
    assert evaluate("AR-18", ctx, "CR1").outcome == "notice_required"


def test_only_the_report_of_the_current_terms_counts():
    terms = (("PT1", date(2027, 3, 1), "Y"), ("PT2", date(2027, 3, 10), "Y"))
    ctx = context(reports=TWO_USED, collaterals=(VEHICLE,), terms=terms, named={"PT1": "CRPT1"})
    assert evaluate("AR-18", ctx, "CR1").details["credit_report_ids"] == ["CRPT1", "CRPT2"]


def test_a_named_report_of_a_guarantor_does_not_hide_the_borrower_flags():
    others = (("guarantor", {"CRPT2": True}),)
    ctx = context(collaterals=(VEHICLE,), others=others, named={"PT1": "CRPT2"})
    assert evaluate("AR-18", ctx, "CR1").details["credit_report_ids"] == ["CRPT1"]
