"""AR-09 FCA effective interest rate disclosure. Each test names the case of the rule that it proves.

The disclosure is required when Regulation Z does not apply (AR-03 is exempt). When the application has
more than one credit request, the result names the documented allocation method (12 CFR 617.7125(c)).
"""

import pytest

import los.rules  # noqa: F401
from los.rules.base import RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-09")

EXEMPT_PURPOSE = "exempt_business_or_agricultural_purpose"
EXEMPT_NOT_NATURAL_PERSON = "exempt_not_a_natural_person"


def context(ar03=EXEMPT_PURPOSE, *, credit_requests=("CR1",), new_note=None, method="pro_rata_by_principal"):
    """One application APP1 with the credit requests given. The subject is always CR1.

    ar03: the AR-03 outcome of CR1, or None for no determination.
    new_note: the fact `existing_borrower_new_note` of CR1, or None for an absent fact.
    method: the parameter `eir_allocation_method`, or None for an absent parameter.
    """
    request_facts = {}
    if new_note is not None:
        request_facts["existing_borrower_new_note"] = new_note
    return RuleContext.for_test(
        facts={("credit_request", "CR1"): request_facts},
        children={("application", "APP1", "credit_request"): list(credit_requests)},
        parents={("credit_request", "CR1", "application"): "APP1"},
        params={"eir_allocation_method": method} if method is not None else {},
        outcomes={("AR-03", "CR1"): ar03} if ar03 is not None else {},
    )


def test_exempt_by_purpose_is_required():
    result = evaluate("AR-09", context(EXEMPT_PURPOSE), "CR1")
    assert result.outcome == "required"
    assert result.details["existing_borrower_trigger"] is False
    assert not result.details["allocation_method"]
    assert any("617.7105" in cite for cite in result.cites)


def test_exempt_because_no_borrower_is_a_natural_person_is_required():
    result = evaluate("AR-09", context(EXEMPT_NOT_NATURAL_PERSON), "CR1")
    assert result.outcome == "required"
    assert result.details["existing_borrower_trigger"] is False


def test_covered_is_not_required():
    assert evaluate("AR-09", context("covered"), "CR1").outcome == "not_required"


def test_two_credit_requests_put_the_allocation_method_in_the_details():
    ctx = context(EXEMPT_PURPOSE, credit_requests=("CR1", "CR2"))
    result = evaluate("AR-09", ctx, "CR1")
    assert result.outcome == "required"
    assert result.details["allocation_method"] == "pro_rata_by_principal"
    assert "eir_allocation_method" in ctx.params_read


def test_ar03_indeterminate_is_indeterminate():
    assert evaluate("AR-09", context("indeterminate"), "CR1").outcome == "indeterminate"


def test_no_ar03_determination_is_indeterminate():
    assert evaluate("AR-09", context(None), "CR1").outcome == "indeterminate"


def test_a_missing_allocation_method_with_two_credit_requests_is_indeterminate_and_names_it():
    ctx = context(EXEMPT_PURPOSE, credit_requests=("CR1", "CR2"), method=None)
    result = evaluate("AR-09", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("parameter:eir_allocation_method:value",)


def test_one_credit_request_does_not_read_the_allocation_method():
    ctx = context(EXEMPT_PURPOSE, method=None)
    result = evaluate("AR-09", ctx, "CR1")
    assert result.outcome == "required"
    assert not result.details["allocation_method"]
    assert "eir_allocation_method" not in ctx.params_read


def test_an_existing_borrower_new_note_sets_the_trigger():
    result = evaluate("AR-09", context(EXEMPT_PURPOSE, new_note=True), "CR1")
    assert result.outcome == "required"
    assert result.details["existing_borrower_trigger"] is True


def test_an_existing_borrower_new_note_set_to_false_does_not_set_the_trigger():
    result = evaluate("AR-09", context(EXEMPT_PURPOSE, new_note=False), "CR1")
    assert result.outcome == "required"
    assert result.details["existing_borrower_trigger"] is False


def test_an_existing_borrower_new_note_does_not_make_a_covered_loan_require_the_disclosure():
    assert evaluate("AR-09", context("covered", new_note=True), "CR1").outcome == "not_required"


def test_the_context_records_the_ar03_outcome_that_the_rule_read():
    ctx = context(EXEMPT_PURPOSE)
    evaluate("AR-09", ctx, "CR1")
    assert ctx.outcomes_read == {"AR-03:CR1": EXEMPT_PURPOSE}


EXEMPT = "exempt_business_or_agricultural_purpose"


def separate_requests(*, method=None):
    return RuleContext.for_test(
        facts={
            ("credit_request", "CR1"): {},
            ("credit_request", "CR2"): {},
            ("credit_request", "CR3"): {},
        },
        children={("application", "APP1", "credit_request"): ["CR1", "CR2", "CR3"]},
        parents={("credit_request", "CR1", "application"): "APP1"},
        params={"eir_allocation_method": method} if method is not None else {},
        outcomes={("AR-03", "CR1"): EXEMPT},
    )


def test_shared_sibling_requests_without_group_do_not_claim_an_allocation_method():
    ctx = separate_requests(method="pro_rata_by_principal")
    result = evaluate("AR-09", ctx, "CR1")
    assert result.outcome == "required"
    assert result.details["allocation_method"] == ""
    assert "eir_allocation_method" not in ctx.params_read


def test_closing_group_absent_siblings_do_not_require_allocation_parameter():
    ctx = separate_requests()
    result = evaluate("AR-09", ctx, "CR1")
    assert result.outcome == "required"
    assert result.details["allocation_method"] == ""
    assert "eir_allocation_method" not in ctx.params_read

