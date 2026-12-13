"""AR-15 lending limit and attribution.

The parameters have the units of `data/reference/parameters/base.csv`. The limit and the attribution
thresholds are in percent (15, 10, 50, 25, 50). The facts of a relationship are ratios (0.30).
Amounts in `details` are text. The tests compare them as `Decimal`, so the number of places does not matter.
"""

from datetime import date
from decimal import Decimal

import pytest

import los.rules  # noqa: F401
import los.rules.ar15_lending_limit  # noqa: F401
from los.rules.base import RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-15")

PARAMS = {
    "lending_limit_base": Decimal("200000000.00"),
    "lending_limit_pct": Decimal("15"),
    "internal_hold_limit_pct": Decimal("10"),
    "attribution_control_ownership_pct": Decimal("50"),
    "attribution_control_voting_pct": Decimal("25"),
    "attribution_interdependence_pct": Decimal("50"),
}
DETAIL_KEYS = {
    "borrower_total",
    "limit",
    "available",
    "attributed_party_ids",
    "by_party",
    "over_internal_hold_limit",
    "new_commitment",
}
BORROWER = (("A", "applicant"),)

# The usual case for attribution: A has 10,000,000, B has 5,000,000, the new commitment is 1,000,000.
EXPOSURES = {"A": "10000000.00", "B": "5000000.00"}
NEW = ("1000000.00",)


def relation(relationship_id, from_party, to_party, relationship_type, **attributes):
    """One party_relationship row. A `*_pct` value is a text and becomes a Decimal ratio."""
    facts = {"relationship_type": relationship_type}
    for name, value in attributes.items():
        facts[name] = Decimal(value) if name.endswith("_pct") else value
    return relationship_id, from_party, to_party, facts


def context(
    exposures, *, relationships=(), requests=("3000000.00",), parties=BORROWER, params=None, as_of=date(2027, 3, 1)
):
    """Application APP1.

    exposures:     {party ID: existing exposure as text}
    relationships: rows from `relation(...)`
    requests:      for each credit request, the requested amount as text, or a dict of its facts
    parties:       (party ID, role) for each application_party row
    """
    facts = {}
    children = {}
    parents = {}

    link_ids = []
    for number, (party_id, role) in enumerate(parties, start=1):
        link_id = f"AP{number}"
        link_ids.append(link_id)
        facts[("application_party", link_id)] = {"role": role}
        parents[("application_party", link_id, "party")] = party_id
        parents[("application_party", link_id, "application")] = "APP1"
    children[("application", "APP1", "application_party")] = link_ids

    for party_id, exposure in exposures.items():
        facts.setdefault(("party", party_id), {})["existing_exposure"] = Decimal(exposure)

    for relationship_id, from_party, to_party, relationship_facts in relationships:
        facts[("party_relationship", relationship_id)] = dict(relationship_facts)
        parents[("party_relationship", relationship_id, "from_party")] = from_party
        parents[("party_relationship", relationship_id, "to_party")] = to_party
        # A party sees each relationship in which it is on one of the two sides.
        for side in (from_party, to_party):
            rows = children.setdefault(("party", side, "party_relationship"), [])
            if relationship_id not in rows:
                rows.append(relationship_id)

    request_ids = []
    for number, request in enumerate(requests, start=1):
        request_id = f"CR{number}"
        request_ids.append(request_id)
        request_facts = {"requested_amount": Decimal(request)} if isinstance(request, str) else dict(request)
        facts[("credit_request", request_id)] = request_facts
        parents[("credit_request", request_id, "application")] = "APP1"
    children[("application", "APP1", "credit_request")] = request_ids

    return RuleContext.for_test(
        as_of=as_of, facts=facts, children=children, parents=parents, params={**PARAMS, **(params or {})}
    )


def run(ctx):
    return evaluate("AR-15", ctx, "APP1")


@pytest.mark.parametrize("missing", ["A", "B"])
def test_missing_exposure_cannot_clear_the_lending_limit(missing):
    relationship = relation("R1", "A", "B", "owns", ownership_pct="0.60")
    result = run(context({k: v for k, v in EXPOSURES.items() if k != missing}, relationships=[relationship]))
    assert result.outcome == "indeterminate"
    assert f"party:{missing}:existing_exposure" in result.missing_facts


def test_an_ended_relationship_does_not_attribute_exposure():
    relationship = relation("R1", "A", "B", "owns", ownership_pct="0.60", effective_to=date(2027, 2, 28))
    result = run(context(EXPOSURES, relationships=[relationship], as_of=date(2027, 3, 1)))
    assert result.details["attributed_party_ids"] == []


def test_control_condition_without_voting_share_is_indeterminate():
    relationship = relation("R1", "A", "B", "owns", ownership_pct="0.30", control_condition_met="Y")
    result = run(context(EXPOSURES, relationships=[relationship]))
    assert result.outcome == "indeterminate"
    assert "party_relationship:R1:voting_pct" in result.missing_facts


def amount(result, key):
    return Decimal(result.details[key])


def party_total(result, party_id):
    return Decimal(result.details["by_party"][party_id])


def attributed_case(*relationships):
    return run(context(EXPOSURES, relationships=relationships, requests=NEW))


def assert_attributed(result, attributed):
    assert result.outcome == "within_limit"
    assert list(result.details["attributed_party_ids"]) == (["B"] if attributed else [])
    expected = Decimal("16000000.00") if attributed else Decimal("11000000.00")
    assert party_total(result, "A") == expected


# (1) The values of acceptance test AT-12.


def test_a_commitment_of_3_000_000_takes_the_total_over_the_limit():
    result = run(context({"A": "27500000.00"}, requests=("3000000.00",)))
    assert result.outcome == "over_limit"
    assert amount(result, "borrower_total") == Decimal("30500000.00")
    assert amount(result, "limit") == Decimal("30000000.00")
    assert amount(result, "available") == Decimal("-500000.00")
    assert amount(result, "new_commitment") == Decimal("3000000.00")
    assert party_total(result, "A") == Decimal("30500000.00")
    assert list(result.details["attributed_party_ids"]) == []


def test_a_commitment_of_2_500_000_reaches_the_limit_exactly_and_passes():
    result = run(context({"A": "27500000.00"}, requests=("2500000.00",)))
    assert result.outcome == "within_limit"
    assert amount(result, "borrower_total") == Decimal("30000000.00")
    assert amount(result, "available") == Decimal("0")


def test_a_total_one_cent_over_the_limit_is_over_limit():
    result = run(context({"A": "27500000.01"}, requests=("2500000.00",)))
    assert result.outcome == "over_limit"
    assert amount(result, "available") == Decimal("-0.01")


def test_the_details_have_the_fixed_keys_and_the_cites_name_the_limit():
    result = run(context({"A": "27500000.00"}))
    assert set(result.details) == DETAIL_KEYS
    assert any("614.4353" in cite for cite in result.cites)
    assert any("614.4359" in cite for cite in result.cites)


# (2) The values of acceptance test AT-13.


def test_a_voting_share_of_30_percent_with_a_control_condition_attributes():
    relationship = relation("R1", "A", "B", "owns", ownership_pct="0.30", voting_pct="0.30", control_condition_met="Y")
    assert_attributed(attributed_case(relationship), True)


def test_a_voting_share_of_30_percent_without_a_control_condition_does_not_attribute():
    relationship = relation("R1", "A", "B", "owns", ownership_pct="0.30", voting_pct="0.30", control_condition_met="N")
    assert_attributed(attributed_case(relationship), False)


@pytest.mark.parametrize(("share", "attributed"), [("0.24", False), ("0.25", True), ("0.26", True)])
def test_controlled_votes_at_or_above_the_voting_parameter_attribute(share, attributed):
    relationship = relation("R1", "A", "B", "controls_votes", voting_pct=share, control_condition_met="Y")
    assert_attributed(attributed_case(relationship), attributed)


def test_controlled_votes_without_a_control_condition_do_not_attribute():
    relationship = relation("R1", "A", "B", "controls_votes", voting_pct="0.40", control_condition_met="N")
    assert_attributed(attributed_case(relationship), False)


# (3) Ownership.


@pytest.mark.parametrize(("share", "attributed"), [("0.49", False), ("0.50", True), ("0.51", True)])
def test_ownership_at_or_above_the_ownership_parameter_attributes(share, attributed):
    relationship = relation("R1", "A", "B", "owns", ownership_pct=share, control_condition_met="N")
    assert_attributed(attributed_case(relationship), attributed)


# (4) Financial interdependence.


@pytest.mark.parametrize(("share", "attributed"), [("0.49", False), ("0.50", True), ("0.51", True)])
def test_a_receipts_share_at_or_above_the_interdependence_parameter_attributes(share, attributed):
    relationship = relation("R1", "A", "B", "supplies_receipts_to", receipts_share_pct=share)
    assert_attributed(attributed_case(relationship), attributed)


@pytest.mark.parametrize(("from_party", "to_party"), [("A", "B"), ("B", "A")])
def test_commingled_operations_attribute_in_either_direction(from_party, to_party):
    relationship = relation("R1", from_party, to_party, "commingled_with")
    assert_attributed(attributed_case(relationship), True)


# (5) Liability.


def test_a_guarantee_attributes_the_guaranteed_party_in_full():
    ctx = context(EXPOSURES, relationships=[relation("R1", "A", "B", "guarantees")], requests=NEW)
    source = ctx._source
    source._children[("party", "A", "credit_enhancement")] = ["G1"]
    source._parents[("credit_enhancement", "G1", "credit_request")] = "B-REQUEST"
    source._facts[("credit_enhancement", "G1")] = {
        "provider_party_id": "A",
        "protected_party_id": "B",
        "enhancement_type": "guarantee",
        "effective_date": date(2027, 2, 28),
        "covered_amount": Decimal("5000000.00"),
        "document_id": "FULL-LIABILITY-AGREEMENT",
        "coverage_base": {
            "obligation_id": "B-REQUEST",
            "outstanding_amount": "5000000.00",
            "as_of": "2027-03-01",
            "provider_exposure_fact_id": "test:party:A:existing_exposure",
            "protected_exposure_fact_id": "test:party:B:existing_exposure",
            "already_in_provider_exposure": False,
            "within_protected_exposure": True,
        },
    }
    assert_attributed(run(ctx), True)


# (6) A party that is related in two ways.


def test_a_party_related_in_two_ways_counts_once():
    guarantee = relation("R1", "A", "B", "guarantees")
    ownership = relation("R2", "A", "B", "owns", ownership_pct="0.60")
    assert_attributed(attributed_case(guarantee, ownership), True)


# (7) The internal hold limit: 10 percent of 200,000,000 is 20,000,000.


@pytest.mark.parametrize(("exposure", "flag"), [("17000000.00", False), ("17000000.01", True)])
def test_the_internal_hold_flag_is_set_only_over_the_hold_limit(exposure, flag):
    result = run(context({"A": exposure}, requests=("3000000.00",)))
    assert result.outcome == "within_limit"
    assert result.details["over_internal_hold_limit"] is flag


# Facts that are missing or Unknown. With B the total is 31,000,000 (over); without B it is 21,000,000.


def test_a_missing_control_condition_at_the_voting_threshold_is_indeterminate():
    relationship = relation("R1", "A", "B", "controls_votes", voting_pct="0.25")
    result = run(context({"A": "20000000.00", "B": "10000000.00"}, relationships=[relationship], requests=NEW))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("party_relationship:R1:control_condition_met",)


def test_an_unknown_control_condition_at_the_voting_threshold_is_indeterminate():
    relationship = relation("R1", "A", "B", "controls_votes", voting_pct="0.25", control_condition_met="Unknown")
    result = run(context({"A": "20000000.00", "B": "10000000.00"}, relationships=[relationship], requests=NEW))
    assert result.outcome == "indeterminate"


def test_an_unknown_control_condition_below_the_voting_threshold_does_not_matter():
    relationship = relation("R1", "A", "B", "controls_votes", voting_pct="0.24", control_condition_met="Unknown")
    assert_attributed(attributed_case(relationship), False)


# Borrowers, exposure and the new commitment.


def test_the_largest_borrower_total_decides():
    parties = (("A", "applicant"), ("C", "co_applicant"))
    result = run(context({"A": "20000000.00", "C": "27500000.00"}, parties=parties, requests=("3000000.00",)))
    assert result.outcome == "over_limit"
    assert amount(result, "borrower_total") == Decimal("30500000.00")
    assert party_total(result, "A") == Decimal("23000000.00")
    assert party_total(result, "C") == Decimal("30500000.00")


def test_a_guarantor_on_the_application_is_not_a_borrower():
    parties = (("A", "applicant"), ("G", "guarantor"))
    result = run(context({"A": "1000000.00", "G": "50000000.00"}, parties=parties, requests=("3000000.00",)))
    assert result.outcome == "within_limit"
    assert amount(result, "borrower_total") == Decimal("4000000.00")
    assert "G" not in result.details["by_party"]


def test_an_explicit_zero_exposure_counts_as_zero():
    result = run(context({"A": "0.00"}, requests=("3000000.00",)))
    assert result.outcome == "within_limit"
    assert amount(result, "borrower_total") == Decimal("3000000.00")


def test_the_new_commitment_is_the_sum_of_the_credit_requests():
    result = run(context({"A": "27500000.00"}, requests=("1500000.00", "1500000.00")))
    assert result.outcome == "over_limit"
    assert amount(result, "new_commitment") == Decimal("3000000.00")


def test_the_note_amount_comes_before_the_requested_amount():
    request = {"requested_amount": Decimal("3000000.00"), "note_amount": Decimal("2500000.00")}
    result = run(context({"A": "27500000.00"}, requests=(request,)))
    assert result.outcome == "within_limit"
    assert amount(result, "new_commitment") == Decimal("2500000.00")


def test_included_guarantee_cannot_exceed_recorded_provider_exposure():
    from tests.rules.test_b02_guarantee_attribution import guarantee_case

    basis = {
        "obligation_id": "O1",
        "outstanding_amount": "20000000",
        "as_of": "2027-03-01",
        "provider_exposure_fact_id": "test:party:A:existing_exposure",
        "already_in_provider_exposure": True,
    }
    result = guarantee_case(amount="15000000", basis=basis)
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ()
    assert "15000000" in result.rationale and "10000000" in result.rationale


def included_guarantee_context(provider="10000000.00", amounts=("6000000", "6000000"), *, duplicate=False):
    ctx = context({"A": provider, "B": "20000000"}, requests=("1000000",))
    source = ctx._source
    source._children[("party", "A", "credit_enhancement")] = [f"G{i}" for i in range(len(amounts))]
    for i, amount in enumerate(amounts):
        guarantee = f"G{i}"
        request = "B-REQUEST" if duplicate else f"B-REQUEST-{i}"
        source._parents[("credit_enhancement", guarantee, "credit_request")] = request
        source._facts[("credit_enhancement", guarantee)] = {
            "provider_party_id": "A",
            "protected_party_id": "B",
            "enhancement_type": "guarantee",
            "effective_date": date(2026, 1, 1),
            "covered_amount": Decimal(amount),
            "coverage_base": {
                "obligation_id": request,
                "outstanding_amount": "20000000",
                "as_of": "2027-03-01",
                "provider_exposure_fact_id": "test:party:A:existing_exposure",
                "already_in_provider_exposure": True,
            },
        }
    return ctx


def test_distinct_included_guarantees_cannot_exceed_exposure_in_aggregate():
    result = run(included_guarantee_context())
    assert result.outcome == "indeterminate"
    assert "12000000" in result.rationale and "10000000" in result.rationale


def test_duplicate_included_guarantee_scope_is_not_counted_twice():
    result = run(included_guarantee_context(duplicate=True))
    assert result.outcome == "within_limit"
    assert Decimal(result.details["borrower_total"]) == Decimal("11000000")


def test_conflict_does_not_hide_proven_exposure_over_limit():
    result = run(included_guarantee_context(provider="31000000.00", amounts=("16000000", "16000000")))
    assert result.outcome == "over_limit"
    assert "31000000" in result.rationale and "32000000" in result.rationale


def test_valid_same_terms_exception_is_not_an_included_exposure_conflict():
    ctx = included_guarantee_context(amounts=("15000000",))
    ctx._source._facts[("credit_enhancement", "G0")]["same_terms_evidence"] = {
        "decision_reference": "D1",
        "terms_reference": "T1",
        "document_id": "DOC1",
        "assessed_without_guarantee": True,
        "same_basic_terms": True,
        "as_of": "2027-03-01",
        "protected_exposure_fact_id": "test:party:B:existing_exposure",
    }
    result = run(ctx)
    assert result.outcome == "within_limit"
    assert Decimal(result.details["borrower_total"]) == Decimal("11000000")


@pytest.mark.parametrize("parties", [(("B", "borrower"), ("A", "borrower")), (("A", "borrower"), ("B", "borrower"))])
def test_known_borrower_over_limit_is_not_hidden_by_other_missing_borrower(parties):
    result = run(context({"A": "31000000"}, parties=parties, requests=("1000000",)))
    assert result.outcome == "over_limit"
    assert result.details["total_is_lower_bound"] is True
    assert "31000000" in result.rationale
    assert result.missing_facts == ("party:B:existing_exposure",)
