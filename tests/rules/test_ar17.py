"""AR-17 FCRA adverse action content. Each test names the case of the rule that it proves.

The rule decides if the notice of action taken must carry the content of 15 U.S.C. 1681m(a). That content
is required when a credit report of a party of the application was used in the decision.
"""

from datetime import date, datetime, timedelta, timezone

import pytest

import los.rules  # noqa: F401
from los.rules.base import RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-17")

CENTRAL = timezone(timedelta(hours=-6))


def context(parties=None, used=None, scores=None, used_in_pricing=None, decisions=None, entries=None):
    """One application APP1. The usual case: party P1 with report CR1, used in the decision, scores S2 and S1.

    parties: {party ID: [credit report ID, ...]}, in the order of the application_party rows.
    used:    {credit report ID: True or False}. A report that is not in this dict has no used_in_decision fact.
    scores:  {credit report ID: [credit score ID, ...]}.
    used_in_pricing: {credit report ID: True or False}. Absent reports get False.
    decisions: {decision ID: (day of March 2027, {credit report ID: [credit score ID, ...]} or None)}.
    """
    parties = {"P1": ["CR1"]} if parties is None else parties
    used = {"CR1": True} if used is None else used
    scores = {"CR1": ["S2", "S1"]} if scores is None else scores
    used_in_pricing = {} if used_in_pricing is None else used_in_pricing

    facts: dict = {}
    children: dict = {}
    parents: dict = {}
    link_ids = []
    for number, (party_id, report_ids) in enumerate(parties.items(), start=1):
        link_id = f"AP{number}"
        link_ids.append(link_id)
        facts[("application_party", link_id)] = {
            "role": "applicant" if number == 1 else "co_applicant",
            "liability": "primary",
        }
        parents[("application_party", link_id, "party")] = party_id
        parents[("application_party", link_id, "application")] = "APP1"
        facts[("party", party_id)] = {"party_kind": "individual", "legal_name": f"Party {party_id}"}
        children[("party", party_id, "credit_report")] = list(report_ids)
        for report_id in report_ids:
            report_facts = {
                "cra_name": "Example Credit Bureau",
                "cra_address": "1 Bureau Way, Springfield, IL 62701",
                "cra_phone": "800-555-0100",
                "pulled_at": datetime(2027, 3, 2, 10, 0, tzinfo=CENTRAL),
                "permissible_purpose": "credit_transaction",
                "used_in_pricing": used_in_pricing.get(report_id, False),
            }
            if report_id in used:
                report_facts["used_in_decision"] = used[report_id]
            facts[("credit_report", report_id)] = report_facts
            parents[("credit_report", report_id, "party")] = party_id
            score_ids = list(scores.get(report_id, []))
            children[("credit_report", report_id, "credit_score")] = score_ids
            for score_id in score_ids:
                facts[("credit_score", score_id)] = {
                    "score": 712,
                    "model_name": "Example Score",
                    "model_version": "8",
                    "score_date": date(2027, 3, 2),
                    "range_low": 300,
                    "range_high": 850,
                    "key_factors": ["Length of credit history", "Number of recent inquiries"],
                }
                parents[("credit_score", score_id, "credit_report")] = report_id
    children[("application", "APP1", "application_party")] = link_ids
    children[("application", "APP1", "credit_decision")] = list(decisions or {})
    for decision_id, (day, named) in (decisions or {}).items():
        decision_facts: dict = {"decided_at": datetime(2027, 3, day, 12, 0, tzinfo=CENTRAL)}
        if named is not None:
            decision_facts["credit_reports_used"] = [
                {"credit_report_id": report_id, "credit_score_ids": ids} for report_id, ids in named.items()
            ]
        if entries is not None:
            decision_facts["credit_reports_used"] = entries
        facts[("credit_decision", decision_id)] = decision_facts
    return RuleContext.for_test(facts=facts, children=children, parents=parents)


def test_legacy_flag_does_not_prove_score_use():
    result = evaluate("AR-17", context(), "APP1")
    assert result.outcome == "indeterminate"
    assert result.details["score_use_unknown_report_ids"] == ["CR1"]


def test_legacy_named_score_list_is_not_provenance():
    result = evaluate("AR-17", context(decisions={"D1": (1, {"CR1": ["S1"]})}), "APP1")
    assert result.outcome == "indeterminate"
    assert result.details["score_disclosure_ids"] == []


def test_named_and_flagged_reports_use_separate_explicit_score_evidence():
    entries = [
        {"credit_report_id": "CR1", "credit_score_ids": ["S1"], "report_use_named": True, "score_use_complete": True},
        {"credit_report_id": "CR2", "credit_score_ids": [], "report_use_named": False, "score_use_complete": True},
    ]
    ctx = context(
        parties={"P1": ["CR1"], "P2": ["CR2"]},
        used={"CR1": True, "CR2": True},
        scores={"CR1": ["S1"], "CR2": ["S2"]},
        decisions={"D1": (1, {})},
        entries=entries,
    )
    result = evaluate("AR-17", ctx, "APP1")
    assert result.outcome == "content_required"
    assert result.details["credit_report_ids"] == ["CR1", "CR2"]
    assert result.details["score_disclosure_ids"] == ["S1"]


def test_one_used_report_with_two_scores_needs_score_use_evidence():
    result = evaluate("AR-17", context(), "APP1")
    assert result.outcome == "indeterminate"
    assert list(result.details["credit_report_ids"]) == ["CR1"]
    assert list(result.details["party_ids"]) == ["P1"]
    assert list(result.details["score_disclosure_ids"]) == []
    assert any("1681m(a)" in cite for cite in result.cites)


@pytest.mark.parametrize("used_in_pricing", [False, True])
def test_a_report_that_was_pulled_and_not_used_requires_nothing(used_in_pricing):
    ctx = context(used={"CR1": False}, used_in_pricing={"CR1": used_in_pricing})
    result = evaluate("AR-17", ctx, "APP1")
    assert result.outcome == "not_required"
    assert list(result.details.get("credit_report_ids", [])) == []


def test_no_report_requires_nothing():
    result = evaluate("AR-17", context(parties={"P1": []}, used={}, scores={}), "APP1")
    assert result.outcome == "not_required"
    assert list(result.details.get("credit_report_ids", [])) == []


def test_two_parties_with_no_report_require_nothing():
    result = evaluate("AR-17", context(parties={"P1": [], "P2": []}, used={}, scores={}), "APP1")
    assert result.outcome == "not_required"


def test_two_parties_and_one_used_report_list_only_that_party():
    ctx = context(
        parties={"P1": ["CR1"], "P2": ["CR2"]},
        used={"CR1": False, "CR2": True},
        scores={"CR1": ["S1"], "CR2": ["S3"]},
    )
    result = evaluate("AR-17", ctx, "APP1")
    assert result.outcome == "indeterminate"
    assert list(result.details["party_ids"]) == ["P2"]
    assert list(result.details["credit_report_ids"]) == ["CR2"]
    assert list(result.details["score_disclosure_ids"]) == []


def test_an_unused_report_of_the_same_party_is_not_listed():
    ctx = context(
        parties={"P1": ["CR1", "CR2"]},
        used={"CR1": True, "CR2": False},
        scores={"CR1": ["S1"], "CR2": ["S2"]},
    )
    result = evaluate("AR-17", ctx, "APP1")
    assert result.outcome == "indeterminate"
    assert list(result.details["credit_report_ids"]) == ["CR1"]
    assert list(result.details["score_disclosure_ids"]) == []


def test_the_lists_are_sorted():
    ctx = context(
        parties={"P2": ["CR2"], "P1": ["CR1"]},
        used={"CR1": True, "CR2": True},
        scores={"CR1": ["S4"], "CR2": ["S3"]},
    )
    result = evaluate("AR-17", ctx, "APP1")
    assert result.outcome == "indeterminate"
    assert list(result.details["party_ids"]) == ["P1", "P2"]
    assert list(result.details["credit_report_ids"]) == ["CR1", "CR2"]
    assert list(result.details["score_disclosure_ids"]) == []


def test_an_absent_used_in_decision_fact_is_indeterminate():
    result = evaluate("AR-17", context(used={}), "APP1")
    assert result.outcome == "indeterminate"


def test_a_missing_required_fact_is_named():
    result = evaluate("AR-17", context(used={}), "APP1")
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("credit_report:CR1:used_in_decision",)


def test_the_context_records_the_used_in_decision_fact():
    ctx = context()
    evaluate("AR-17", ctx, "APP1")
    assert "credit_report:CR1:used_in_decision" in ctx.facts_read


def two_reports(decisions, used=None):
    """Party P1 with the reports CR1 (score S1) and CR2 (score S2), and the given decisions."""
    return context(
        parties={"P1": ["CR1", "CR2"]},
        used=used or {},
        scores={"CR1": ["S1"], "CR2": ["S2"]},
        decisions=decisions,
    )


@pytest.mark.spec("173")
def test_the_reports_named_by_the_decision_and_flagged_are_both_read():
    ctx = two_reports({"D1": (1, {"CR2": ["S2"]})}, used={"CR1": True, "CR2": True})
    result = evaluate("AR-17", ctx, "APP1")
    assert result.outcome == "indeterminate"
    assert list(result.details["credit_report_ids"]) == ["CR1", "CR2"]
    assert list(result.details["score_disclosure_ids"]) == []
    assert list(result.details["party_ids"]) == ["P1"]
    assert list(result.details["decision_ids"]) == ["D1"]
    assert "credit_decision:D1:credit_reports_used" in ctx.facts_read


def test_a_decision_that_names_its_reports_needs_no_use_flag():
    result = evaluate("AR-17", two_reports({"D1": (1, {"CR1": ["S1"]})}, used={"CR2": False}), "APP1")
    assert result.outcome == "indeterminate"
    assert list(result.details["credit_report_ids"]) == ["CR1"]


@pytest.mark.parametrize("named", [None, {}])
def test_a_decision_that_names_no_report_keeps_the_flag_reading(named):
    result = evaluate("AR-17", two_reports({"D1": (1, named)}, used={"CR1": True}), "APP1")
    assert result.outcome == "indeterminate"  # the flag of CR2 is not known
    assert result.missing_facts == ("credit_report:CR2:used_in_decision",)


def test_the_latest_decision_counts():
    decisions = {"D2": (2, {"CR2": ["S2"]}), "D1": (1, {"CR1": ["S1"]})}
    result = evaluate("AR-17", two_reports(decisions, used={"CR1": False}), "APP1")
    assert list(result.details["credit_report_ids"]) == ["CR2"]


def test_a_later_decision_that_names_none_goes_back_to_the_flags():
    decisions = {"D1": (1, {"CR1": ["S1"]}), "D2": (2, None)}
    result = evaluate("AR-17", two_reports(decisions, used={"CR1": True, "CR2": True}), "APP1")
    assert list(result.details["credit_report_ids"]) == ["CR1", "CR2"]
    assert result.details["decision_ids"] == ["D2"]


def test_two_decisions_at_the_same_time_count_both():
    decisions = {"D1": (1, {"CR1": ["S1"]}), "D2": (1, {"CR2": ["S2"]})}
    result = evaluate("AR-17", two_reports(decisions), "APP1")
    assert list(result.details["credit_report_ids"]) == ["CR1", "CR2"]
