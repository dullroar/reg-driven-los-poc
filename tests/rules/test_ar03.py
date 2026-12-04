"""AR-03 Regulation Z coverage. Each test names the row of the specification table that it proves."""

import pytest

from los.rules.ar03_reg_z_coverage import COVERED, EXEMPT_NOT_NATURAL_PERSON, EXEMPT_PURPOSE, reg_z_coverage
from los.rules.base import INDETERMINATE, RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-03")


def context(purpose, party_kind="individual", role="applicant"):
    """One application APP1 with one credit request CR1 and one party P1."""
    facts = {("application_party", "AP1"): {"role": role}, ("party", "P1"): {}}
    if party_kind is not None:
        facts[("party", "P1")] = {"party_kind": party_kind}
    return RuleContext.for_test(
        facts=facts,
        children={("application", "APP1", "application_party"): ["AP1"]},
        parents={("credit_request", "CR1", "application"): "APP1", ("application_party", "AP1", "party"): "P1"},
        outcomes={("AR-01", "CR1"): purpose} if purpose else {},
    )


@pytest.mark.parametrize("purpose", ["agricultural", "business_commercial"])
def test_business_or_agricultural_purpose_is_exempt(purpose):
    result = reg_z_coverage(context(purpose), "CR1")
    assert result.outcome == EXEMPT_PURPOSE
    assert "1026.3(a)(1)" in result.cites[0]


def test_consumer_purpose_with_an_entity_borrower_is_exempt():
    assert reg_z_coverage(context("consumer", party_kind="legal_entity"), "CR1").outcome == EXEMPT_NOT_NATURAL_PERSON


def test_consumer_purpose_with_a_natural_person_is_covered():
    assert reg_z_coverage(context("consumer"), "CR1").outcome == COVERED


def test_consumer_purpose_without_a_borrower_is_indeterminate():
    result = evaluate("AR-03", context("consumer", role="guarantor"), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.missing_facts == ("application:APP1:application_party",)


def test_a_guarantor_who_is_a_person_does_not_make_an_entity_loan_covered():
    ctx = RuleContext.for_test(
        facts={
            ("application_party", "AP1"): {"role": "borrower"},
            ("application_party", "AP2"): {"role": "guarantor"},
            ("party", "P1"): {"party_kind": "legal_entity"},
            ("party", "P2"): {"party_kind": "individual"},
        },
        children={("application", "APP1", "application_party"): ["AP1", "AP2"]},
        parents={
            ("credit_request", "CR1", "application"): "APP1",
            ("application_party", "AP1", "party"): "P1",
            ("application_party", "AP2", "party"): "P2",
        },
        outcomes={("AR-01", "CR1"): "consumer"},
    )
    assert reg_z_coverage(ctx, "CR1").outcome == EXEMPT_NOT_NATURAL_PERSON


def test_an_undecided_purpose_is_indeterminate_for_a_natural_person():
    result = reg_z_coverage(context(None), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.missing_facts == ("determination:AR-01:CR1",)


def test_an_undecided_purpose_does_not_matter_for_an_entity_borrower():
    assert reg_z_coverage(context(None, party_kind="legal_entity"), "CR1").outcome == EXEMPT_NOT_NATURAL_PERSON


def test_a_missing_party_kind_is_indeterminate_and_names_the_fact():
    result = evaluate("AR-03", context("consumer", party_kind=None), "CR1")
    assert result.outcome == INDETERMINATE
    assert result.missing_facts == ("party:P1:party_kind",)


def test_the_context_records_what_the_rule_read():
    ctx = context("consumer")
    reg_z_coverage(ctx, "CR1")
    assert ctx.outcomes_read == {"AR-01:CR1": "consumer"}
    assert set(ctx.facts_read) == {"application_party:AP1:role", "party:P1:party_kind"}
