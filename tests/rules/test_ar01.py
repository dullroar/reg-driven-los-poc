"""AR-01 primary purpose."""

from decimal import Decimal

import pytest

from los.rules.ar01_primary_purpose import AGRICULTURAL, BUSINESS_COMMERCIAL, CONSUMER, primary_purpose
from los.rules.base import INDETERMINATE, RuleContext

pytestmark = pytest.mark.spec("AR-01")


def context(*rows, analysis=None):
    """One credit request CR1. Each row is (purpose class, amount)."""
    facts = {}
    ids = []
    for number, (purpose_class, amount) in enumerate(rows, start=1):
        ids.append(f"PA{number}")
        facts[("purpose_allocation", f"PA{number}")] = {"purpose_class": purpose_class, "amount": Decimal(amount)}
    if analysis is not None:
        facts[("credit_request", "CR1")] = {"primary_purpose_analysis": analysis}
    return RuleContext.for_test(facts=facts, children={("credit_request", "CR1", "purpose_allocation"): ids})


def analysis(conclusion):
    return {"conclusion": conclusion, "reasons": "Reasons.", "analyst_user_id": "u-1"}


def test_a_single_class():
    result = primary_purpose(context(("agricultural", "100000")), "CR1")
    assert result.outcome == AGRICULTURAL
    assert result.details["method"] == "majority"


def test_personal_family_household_gives_consumer():
    assert primary_purpose(context(("personal_family_household", "5000")), "CR1").outcome == CONSUMER


def test_a_60_40_split_without_a_named_analysis_is_indeterminate():
    result = primary_purpose(context(("agricultural", "60"), ("personal_family_household", "40")), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.missing_facts == ("credit_request:CR1:primary_purpose_analysis",)
    assert result.details["shares"] == {"agricultural": "0.6", "personal_family_household": "0.4"}


def test_a_documented_majority_decides_a_60_40_split():
    ctx = context(("agricultural", "60"), ("personal_family_household", "40"), analysis=analysis("agricultural"))
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == AGRICULTURAL
    assert result.details["shares"] == {"agricultural": "0.6", "personal_family_household": "0.4"}


def test_an_exact_50_50_split_without_analysis_is_indeterminate():
    result = primary_purpose(context(("agricultural", "50"), ("personal_family_household", "50")), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.missing_facts == ("credit_request:CR1:primary_purpose_analysis",)


def test_an_exact_50_50_split_with_analysis_follows_the_analysis():
    ctx = context(("agricultural", "50"), ("personal_family_household", "50"), analysis=analysis("consumer"))
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == CONSUMER
    assert result.details["method"] == "documented_analysis"


def test_an_analysis_that_differs_from_the_majority_decides():
    ctx = context(("agricultural", "80"), ("business_commercial", "20"), analysis=analysis("business_commercial"))
    result = primary_purpose(ctx, "CR1")
    assert result.outcome == BUSINESS_COMMERCIAL
    assert result.details["method"] == "documented_analysis"


def test_no_allocation_rows_is_indeterminate():
    assert primary_purpose(context(), "CR1").outcome == INDETERMINATE


def test_an_analysis_without_a_valid_conclusion_does_not_decide():
    ctx = context(("agricultural", "50"), ("business_commercial", "50"), analysis={"conclusion": "other"})
    assert primary_purpose(ctx, "CR1").outcome == INDETERMINATE


@pytest.mark.parametrize("field", ["reasons", "analyst_user_id"])
def test_an_analysis_with_no_reasons_or_analyst_does_not_decide(field):
    record = analysis("consumer")
    record[field] = " "
    ctx = context(("agricultural", "60"), ("personal_family_household", "40"), analysis=record)
    assert primary_purpose(ctx, "CR1").outcome == INDETERMINATE
