from datetime import date
from decimal import Decimal

from tests.rules.test_ar15 import context, relation, run


def guarantee_case(
    *,
    amount="500000",
    basis=None,
    control=False,
    extra=None,
    duplicate=None,
    legacy=False,
    duplicate_request="CR-B",
    relationships=(),
):
    rels = [relation("R1", "A", "B", "guarantees")] if legacy else []
    rels.extend(relationships)
    if control:
        rels.append(relation("R2", "A", "B", "owns", ownership_pct="0.60"))
    ctx = context({"A": "10000000", "B": "2000000"}, relationships=rels, requests=("1000000",))
    source = ctx._source
    source._children[("party", "A", "credit_enhancement")] = ["G1"]
    source._parents[("credit_enhancement", "G1", "credit_request")] = "CR-B"
    source._facts[("credit_enhancement", "G1")] = {
        "provider_party_id": "A",
        "protected_party_id": "B",
        "enhancement_type": "guarantee",
        "effective_date": date(2026, 1, 1),
        "covered_amount": Decimal(amount),
        "coverage_base": basis
        if basis is not None
        else {
            "obligation_id": "O1",
            "outstanding_amount": "2000000",
            "as_of": "2027-03-01",
            "provider_exposure_fact_id": "test:party:A:existing_exposure",
            "protected_exposure_fact_id": "test:party:B:existing_exposure",
            "already_in_provider_exposure": False,
            "within_protected_exposure": True,
        },
    }
    source._facts[("credit_enhancement", "G1")].update(extra or {})
    if duplicate is not None:
        source._children[("party", "A", "credit_enhancement")].append("G2")
        source._parents[("credit_enhancement", "G2", "credit_request")] = duplicate_request
        source._facts[("credit_enhancement", "G2")] = {**source._facts[("credit_enhancement", "G1")], **duplicate}
    return run(ctx)


def test_guarantee_partial_liability_is_scoped():
    result = guarantee_case()
    assert result.outcome == "within_limit"
    assert Decimal(result.details["by_party"]["A"]) == Decimal("11500000")
    assert result.details["attributed_party_ids"] == ["B"]


def test_guarantee_stale_provider_exposure_is_indeterminate():
    result = guarantee_case(
        basis={
            "obligation_id": "O1",
            "outstanding_amount": "2000000",
            "as_of": "2027-03-01",
            "provider_exposure_fact_id": "old",
            "already_in_provider_exposure": False,
        }
    )
    assert result.outcome == "indeterminate"


def test_guarantee_independent_control_counts_once():
    result = guarantee_case(control=True)
    assert Decimal(result.details["by_party"]["A"]) == Decimal("13000000")


def test_guarantee_same_terms_requires_scoped_complete_proof():
    basis = {
        "obligation_id": "O1",
        "outstanding_amount": "2000000",
        "as_of": "2027-03-01",
        "provider_exposure_fact_id": "test:party:A:existing_exposure",
        "protected_exposure_fact_id": "test:party:B:existing_exposure",
        "already_in_provider_exposure": False,
        "within_protected_exposure": True,
        "unused": {
            "decision_reference": "D1",
            "terms_reference": "T1",
            "document_id": "DOC1",
            "assessed_without_guarantee": True,
            "same_basic_terms": True,
            "as_of": "2027-03-01",
            "protected_exposure_fact_id": "test:party:B:existing_exposure",
        },
    }
    proof = basis.pop("unused")
    assert Decimal(
        guarantee_case(basis=basis, extra={"same_terms_evidence": proof}).details["by_party"]["A"]
    ) == Decimal("11000000")
    proof["same_basic_terms"] = False
    assert Decimal(
        guarantee_case(basis=basis, extra={"same_terms_evidence": proof}).details["by_party"]["A"]
    ) == Decimal("11500000")


def test_guarantee_federal_exclusion_requires_each_predicate():
    proof = {
        "document_id": "D1",
        "authority_reference": "federal",
        "full_faith_and_credit": True,
        "terms_compliance_established": True,
        "unenforceability_evidence": False,
        "covers_attributable_portion": True,
        "as_of": "2027-03-01",
    }
    assert Decimal(guarantee_case(extra={"federal_exclusion_evidence": proof}).details["by_party"]["A"]) == Decimal(
        "11000000"
    )
    for key, value in [
        ("terms_compliance_established", None),
        ("unenforceability_evidence", True),
        ("as_of", "2026-01-01"),
    ]:
        bad = {**proof, key: value}
        assert Decimal(guarantee_case(extra={"federal_exclusion_evidence": bad}).details["by_party"]["A"]) == Decimal(
            "11500000"
        )


def test_guarantee_duplicate_equal_scope_counts_once_and_conflict_is_review():
    assert Decimal(guarantee_case(duplicate={}).details["by_party"]["A"]) == Decimal("11500000")
    result = guarantee_case(duplicate={"covered_amount": Decimal("400000")})
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("credit_enhancement:G2:overlapping_obligation",)


def test_guarantee_future_and_wrong_provider_do_not_prove_liability():
    assert guarantee_case(extra={"effective_date": date(2028, 1, 1)}, legacy=True).outcome == "indeterminate"
    assert guarantee_case(extra={"provider_party_id": "C"}).outcome == "indeterminate"


def test_guarantee_database_reverse_lookup_is_provider_scoped():
    import sqlite3

    from los.rules.sources import DatabaseSource

    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE credit_guarantee_scope (enhancement_id TEXT PRIMARY KEY, credit_request_id TEXT, "
        "provider_party_id TEXT, protected_party_id TEXT)"
    )
    conn.executemany(
        "INSERT INTO credit_guarantee_scope VALUES (?, ?, ?, ?)",
        [
            ("G2", "CR2", "A", "B"),
            ("G1", "CR1", "A", "C"),
            ("G3", "CR3", "OTHER", "B"),
        ],
    )
    source = object.__new__(DatabaseSource)
    source.conn = conn
    source._check = lambda entity: None
    identities = {"G1": ("CR1", "A", "C"), "G2": ("CR2", "A", "B"), "G3": ("CR3", "OTHER", "B")}
    source.parent = lambda entity, eid, parent: identities[eid][0]
    source.fact = lambda entity, eid, field: (identities[eid][1 if field == "provider_party_id" else 2], "F")
    assert source.children("party", "A", "credit_enhancement") == ["G1", "G2"]
    assert source.children("party", "OTHER", "credit_enhancement") == ["G3"]
    assert source.children("party", "UNKNOWN", "credit_enhancement") == []
    import pytest

    from los.rules.base import MissingFact

    identities["G2"] = ("WRONG", "A", "B")
    with pytest.raises(MissingFact, match="scope"):
        source.children("party", "A", "credit_enhancement")


def test_guarantee_partial_does_not_resolve_unlinked_legacy_edge():
    result = guarantee_case(legacy=True)
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("party:B:guarantee_liability",)


def test_guarantee_full_proven_aggregate_resolves_legacy_edge():
    result = guarantee_case(amount="2000000", legacy=True)
    assert result.outcome == "within_limit"
    assert result.details["attributed_party_ids"] == ["B"]


def test_guarantee_end_date_excludes_that_day_and_prior_day_is_active():
    active = guarantee_case(extra={"end_date": date(2027, 3, 2)})
    assert active.outcome == "within_limit"
    assert Decimal(active.details["by_party"]["A"]) == Decimal("11500000")
    ended = guarantee_case(extra={"end_date": date(2027, 3, 1)})
    assert ended.outcome == "within_limit"
    assert Decimal(ended.details["by_party"]["A"]) == Decimal("11000000")
    assert ended.details["attributed_party_ids"] == []
    assert guarantee_case(extra={"end_date": date(2027, 3, 1)}, legacy=True).outcome == "indeterminate"


def test_guarantee_future_start_does_not_carry_current_attribution():
    result = guarantee_case(extra={"effective_date": date(2027, 3, 2)})
    assert result.outcome == "within_limit"
    assert result.details["attributed_party_ids"] == []
    assert Decimal(result.details["by_party"]["A"]) == Decimal("11000000")


def test_guarantee_stale_protected_exposure_version_is_indeterminate():
    basis = {
        "obligation_id": "O1",
        "outstanding_amount": "2000000",
        "as_of": "2027-03-01",
        "provider_exposure_fact_id": "test:party:A:existing_exposure",
        "protected_exposure_fact_id": "stale",
        "already_in_provider_exposure": False,
        "within_protected_exposure": True,
    }
    assert guarantee_case(basis=basis).outcome == "indeterminate"


def test_guarantee_request_and_booked_loan_same_scope_count_once():
    basis = {
        "obligation_id": "CR-B",
        "outstanding_amount": "2000000",
        "as_of": "2027-03-01",
        "provider_exposure_fact_id": "test:party:A:existing_exposure",
        "already_in_provider_exposure": False,
    }
    second = {**basis, "obligation_id": "LOAN-B"}
    result = guarantee_case(basis=basis, duplicate={"coverage_base": second})
    assert result.outcome == "within_limit"
    assert Decimal(result.details["by_party"]["A"]) == Decimal("11500000")


def test_guarantee_distinct_requests_count_independently():
    basis = {
        "obligation_id": "CR-B",
        "outstanding_amount": "2000000",
        "as_of": "2027-03-01",
        "provider_exposure_fact_id": "test:party:A:existing_exposure",
        "already_in_provider_exposure": False,
    }
    second = {**basis, "obligation_id": "CR-C"}
    result = guarantee_case(basis=basis, duplicate={"coverage_base": second}, duplicate_request="CR-C")
    assert result.outcome == "within_limit"
    assert Decimal(result.details["by_party"]["A"]) == Decimal("12000000")


def test_guarantee_unproved_interdependence_same_target_requires_review():
    ctx = context(
        {"A": "10000000", "B": "2000000"},
        relationships=[
            relation("R1", "A", "B", "guarantees"),
            relation("R2", "A", "B", "supplies_receipts_to", receipts_share_pct="0.50"),
        ],
        requests=("1000000",),
    )
    result = run(ctx)
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("party_relationship:R2:interdependence_evidence",)


def test_guarantee_independent_control_precedes_unproved_interdependence():
    ctx = context(
        {"A": "10000000", "B": "2000000"},
        relationships=[
            relation("R1", "A", "B", "guarantees"),
            relation("R2", "A", "B", "commingled_with"),
            relation("R3", "A", "B", "owns", ownership_pct="0.60"),
        ],
        requests=("1000000",),
    )
    result = run(ctx)
    assert result.outcome == "within_limit"
    assert Decimal(result.details["by_party"]["A"]) == Decimal("13000000")


def test_guarantee_typed_interdependence_requires_review_below_threshold_does_not():
    high = relation("R4", "A", "B", "supplies_receipts_to", receipts_share_pct="0.50")
    result = guarantee_case(relationships=[high])
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("party_relationship:R4:interdependence_evidence",)
    low = relation("R4", "A", "B", "supplies_receipts_to", receipts_share_pct="0.49")
    assert Decimal(guarantee_case(relationships=[low]).details["by_party"]["A"]) == Decimal("11500000")
