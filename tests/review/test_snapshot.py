"""Prove selected scope, provenance and limited domain states."""

from decimal import Decimal

import pytest

from los.operations.registry import NotFound
from los.review.contract import DOMAINS, input_digest
from los.review.snapshot import SnapshotUnavailable, snapshot


def test_scoped_snapshot_has_actual_brr_amount_and_opaque_refs(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    officer = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "loan_officer")
    examiner = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    assert officer["input_digest"] == examiner["input_digest"] == input_digest(officer)
    assert [entry["domain"] for entry in officer["cases"]] == list(DOMAINS)
    brr = next(entry for entry in officer["cases"] if entry["domain"] == "brr")
    assert brr["case"]["requested_amount"] == Decimal("250000.00")
    assert brr["case"]["application_date"] == "2027-02-26"
    assert all(entry["state"] == "not_run" for entry in officer["cases"] if entry["domain"] != "brr")
    assert "s01-app-1" not in repr(officer) and "s01-cr-1" not in repr(officer)
    assert any(item["field"] == "/requested_amount" and item["unit"] == "USD" for item in officer["evidence"])
    assert not seeded_rt.conn.in_transaction
    from los.review.contract import _request, _wire

    lock, docs, _ = _wire()
    _request(
        officer,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )


def test_scope_and_reference_key_are_required(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "short")
    with pytest.raises(SnapshotUnavailable):
        snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    with pytest.raises(NotFound):
        snapshot(seeded_rt, "s01-app-1", "s06-cr-1", "examiner")


def test_snapshot_will_not_inherit_a_caller_transaction(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    seeded_rt.conn.execute("BEGIN")
    try:
        with pytest.raises(SnapshotUnavailable, match="independent read transaction"):
            snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    finally:
        seeded_rt.conn.rollback()


def test_counteroffer_has_reached_decision_stage():
    from los.review.snapshot import _stage

    assert _stage("counter_offered") == "decision"
