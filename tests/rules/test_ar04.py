"""AR-04 TRID coverage. Each test changes one fact of a covered consumer closed-end loan on a home."""

import pytest

import los.rules  # noqa: F401
from los.rules.base import RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-04")

HOME = {"collateral_type": "dwelling_1_4"}
REAL_PROPERTY_TYPES = ["farm_real_estate", "dwelling_1_4", "multifamily", "commercial_real_estate", "unimproved_land"]
OTHER_TYPES = [
    "equipment",
    "livestock",
    "crops",
    "inventory",
    "receivables",
    "securities",
    "government_guarantee",
    "stock_in_institution",
    "other",
]


def context(*, ar03="covered", credit_form="closed_end", reverse_mortgage=None, collaterals=(HOME,)):
    """One credit request CR1. Each item of `collaterals` holds the facts of one collateral C1, C2, ...

    The collateral is linked to CR1 through the collateral links L1, L2, ... in the same order.
    A value of None leaves the fact out.
    """
    request = {}
    if credit_form is not None:
        request["credit_form"] = credit_form
    if reverse_mortgage is not None:
        request["reverse_mortgage"] = reverse_mortgage
    facts = {("credit_request", "CR1"): request}
    links = []
    parents = {}
    for number, collateral in enumerate(collaterals, start=1):
        links.append(f"L{number}")
        parents[("collateral_link", f"L{number}", "collateral")] = f"C{number}"
        facts[("collateral", f"C{number}")] = dict(collateral)
    return RuleContext.for_test(
        facts=facts,
        children={("credit_request", "CR1", "collateral_link"): links},
        parents=parents,
        outcomes={("AR-03", "CR1"): ar03} if ar03 is not None else {},
    )


def run(ctx):
    return evaluate("AR-04", ctx, "CR1")


def test_a_consumer_closed_end_loan_on_a_home_is_covered():
    result = run(context())
    assert result.outcome == "covered"
    assert result.details["reason"] == ""
    assert "12 CFR 1026.19(e)(1)(i)" in result.cites
    assert "12 CFR 1026.19(f)(1)(i)" in result.cites


@pytest.mark.parametrize("exemption", ["exempt_business_or_agricultural_purpose", "exempt_not_a_natural_person"])
def test_a_reg_z_exempt_loan_is_not_covered(exemption):
    result = run(context(ar03=exemption))
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "reg_z_exempt"


def test_a_reg_z_exempt_loan_needs_no_more_facts():
    result = run(context(ar03="exempt_business_or_agricultural_purpose", credit_form=None, collaterals=()))
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "reg_z_exempt"


def test_an_open_end_loan_is_not_covered():
    result = run(context(credit_form="open_end"))
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "open_end"


def test_open_end_is_tested_before_reverse_mortgage_and_collateral():
    result = run(
        context(credit_form="open_end", reverse_mortgage=True, collaterals=({"collateral_type": "equipment"},))
    )
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "open_end"


def test_a_reverse_mortgage_is_not_covered():
    result = run(context(reverse_mortgage=True))
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "reverse_mortgage"


def test_reverse_mortgage_is_tested_before_collateral():
    result = run(context(reverse_mortgage=True, collaterals=({"collateral_type": "equipment"},)))
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "reverse_mortgage"


def test_a_loan_that_is_not_a_reverse_mortgage_is_covered():
    assert run(context(reverse_mortgage=False)).outcome == "covered"


def test_only_equipment_as_collateral_is_not_covered():
    result = run(context(collaterals=({"collateral_type": "equipment"},)))
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "not_secured_by_real_property"


def test_no_collateral_is_not_covered():
    result = run(context(collaterals=()))
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "not_secured_by_real_property"


@pytest.mark.parametrize("collateral_type", REAL_PROPERTY_TYPES)
def test_each_real_property_type_is_covered(collateral_type):
    result = run(context(collaterals=({"collateral_type": collateral_type},)))
    assert result.outcome == "covered"
    assert result.details["reason"] == ""


@pytest.mark.parametrize("collateral_type", OTHER_TYPES)
def test_each_type_that_is_not_real_property_is_not_covered(collateral_type):
    result = run(context(collaterals=({"collateral_type": collateral_type},)))
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "not_secured_by_real_property"


def test_one_real_property_collateral_among_others_is_enough():
    result = run(context(collaterals=({"collateral_type": "equipment"}, HOME)))
    assert result.outcome == "covered"


def test_a_manufactured_home_not_attached_to_real_property_is_not_covered():
    home = {"collateral_type": "manufactured_home", "attached_to_real_property": "N"}
    result = run(context(collaterals=(home,)))
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "not_secured_by_real_property"


def test_a_manufactured_home_attached_to_real_property_is_covered():
    home = {"collateral_type": "manufactured_home", "attached_to_real_property": "Y"}
    result = run(context(collaterals=(home,)))
    assert result.outcome == "covered"
    assert result.details["reason"] == ""


@pytest.mark.parametrize("attached", [None, "Unknown"])
def test_a_manufactured_home_with_unknown_attachment_is_indeterminate(attached):
    home = {"collateral_type": "manufactured_home"}
    if attached is not None:
        home["attached_to_real_property"] = attached
    result = run(context(collaterals=(home,)))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("collateral:C1:attached_to_real_property",)


def test_a_cooperative_unit_is_covered():
    result = run(context(collaterals=({"collateral_type": "other", "cooperative_unit": True},)))
    assert result.outcome == "covered"
    assert result.details["reason"] == ""


def test_a_collateral_that_is_not_a_cooperative_unit_stays_not_covered():
    result = run(context(collaterals=({"collateral_type": "other", "cooperative_unit": False},)))
    assert result.outcome == "not_covered"
    assert result.details["reason"] == "not_secured_by_real_property"


@pytest.mark.parametrize("ar03", ["indeterminate", None])
def test_an_undecided_reg_z_coverage_is_indeterminate(ar03):
    assert run(context(ar03=ar03)).outcome == "indeterminate"


def test_a_missing_credit_form_is_indeterminate_and_names_the_fact():
    result = run(context(credit_form=None))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("credit_request:CR1:credit_form",)


def test_a_missing_collateral_type_is_indeterminate_and_names_the_fact():
    result = run(context(collaterals=({},)))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("collateral:C1:collateral_type",)
