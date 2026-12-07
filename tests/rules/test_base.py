"""Tests of the rule contract (`los.rules.base`)."""

import pytest

from los.rules.base import INDETERMINATE, RULES, MissingFact, Result, RuleContext, evaluate, rule


def test_the_context_records_reads():
    ctx = RuleContext.for_test(
        facts={("party", "P1"): {"legal_name": "Ada"}},
        params={"limit": 5},
        outcomes={("AR-X", "P1"): "yes"},
    )
    assert ctx.fact("party", "P1", "legal_name") == "Ada"
    assert ctx.param("limit") == 5
    assert ctx.outcome("AR-X", "P1").outcome == "yes"
    assert ctx.facts_read == {"party:P1:legal_name": "test:party:P1:legal_name"}
    assert ctx.params_read == {"limit": "test:limit"}
    assert ctx.outcomes_read == {"AR-X:P1": "yes"}


def test_a_fact_with_a_default_returns_the_default_when_absent():
    ctx = RuleContext.for_test()
    assert ctx.fact("party", "P1", "legal_name", default=False) is False
    assert ctx.facts_read == {}


def test_a_fact_without_a_default_raises_when_absent():
    with pytest.raises(MissingFact) as raised:
        RuleContext.for_test().fact("party", "P1", "legal_name")
    assert raised.value.reference == "party:P1:legal_name"


def test_an_unknown_fact_raises_without_a_default():
    ctx = RuleContext.for_test(facts={("party", "P1"): {"x": "Unknown"}})
    with pytest.raises(MissingFact):
        ctx.fact("party", "P1", "x")
    assert ctx.fact("party", "P1", "x", default=False) == "Unknown"


def test_a_missing_parent_and_a_missing_param_raise():
    ctx = RuleContext.for_test()
    with pytest.raises(MissingFact):
        ctx.parent("credit_request", "CR1", "application")
    with pytest.raises(MissingFact):
        ctx.param("nothing")


@pytest.mark.spec("DT-1")
def test_an_absent_outcome_counts_as_indeterminate():
    assert RuleContext.for_test().outcome("AR-01", "CR1").outcome == INDETERMINATE


@pytest.mark.spec("DT-1")
def test_evaluate_turns_a_missing_fact_into_indeterminate():
    @rule("TEST-1", subject="party")
    def needs_fact(ctx, party_id):
        return Result(ctx.fact("party", party_id, "legal_name"))

    try:
        result = evaluate("TEST-1", RuleContext.for_test(), "P1")
        assert result.outcome == INDETERMINATE
        assert result.missing_facts == ("party:P1:legal_name",)
    finally:
        RULES.pop("TEST-1", None)


def test_two_functions_for_one_rule_are_refused():
    @rule("TEST-2", subject="party")
    def first(ctx, subject_id):
        return Result("a")

    try:
        with pytest.raises(ValueError):

            @rule("TEST-2", subject="party")
            def second(ctx, subject_id):
                return Result("b")

    finally:
        RULES.pop("TEST-2", None)
