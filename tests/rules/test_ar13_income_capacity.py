"""Link-scoped income-capacity applicability is independent of loan purpose."""

import pytest

from los.rules.ar13_income_capacity import income_capacity_duty
from los.rules.base import RuleContext


def assess(basis, lien=None, *, applicable=True):
    facts = {("collateral_link", "L1"): {"income_capacity_basis": basis}}
    if lien is not None:
        facts[("collateral_link", "L1")]["statutorily_required_lien"] = lien
    return income_capacity_duty(RuleContext.for_test(facts=facts), "L1", applicable=applicable)


def test_income_capacity_first_branch_needs_integral_and_support():
    basis = {"integral_to_primary_repayment": True, "supports_primary_repayment": True, "reference": "DOC"}
    assert assess(basis)[0] is True
    assert assess({**basis, "supports_primary_repayment": False})[0] is False


def test_income_capacity_second_branch_needs_all_property_conditions():
    basis = {
        "integral_to_primary_repayment": False,
        "supports_primary_repayment": False,
        "rental_market_appeal": True,
        "integral_to_agricultural_or_aquatic_operation": True,
        "reference": "DOC",
    }
    assert assess(basis, True)[0] is True
    assert assess(basis, False)[0] is False
    assert assess(basis)[0] is None
    assert assess(basis)[2] == ("collateral_link:L1:statutorily_required_lien",)


def test_income_capacity_requires_reference_and_does_not_assume_missing_facts():
    assert assess({"integral_to_primary_repayment": True, "supports_primary_repayment": True})[0] is None
    assert assess({"integral_to_primary_repayment": True, "reference": "DOC"})[0] is None
    assert assess({}, applicable=False)[0] is False


@pytest.mark.parametrize("field", ["rental_market_appeal", "integral_to_agricultural_or_aquatic_operation"])
def test_income_capacity_decisive_negative_makes_other_missing_inputs_irrelevant(field):
    basis = {"integral_to_primary_repayment": False, field: False, "reference": "DOC"}
    assert assess(basis) == (False, "The recorded property facts do not meet either income-capacity condition.", ())
