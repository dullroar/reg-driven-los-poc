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


def test_two_requests_joint_borrower_and_no_loan_remain_scoped(seeded_rt, monkeypatch):
    rt = seeded_rt
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    now = rt.clock.now().isoformat()
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("second-request", "s01-app-1", now, "setup"),
    )
    rt.store.set(
        "credit_request",
        "second-request",
        "requested_amount",
        Decimal("74000"),
        source="applicant_stated",
        collected_by="setup",
    )
    rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES (?, ?, ?)", ("joint-party", now, "setup"))
    rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by) VALUES (?, ?, ?, ?, ?)",
        ("joint-link", "s01-app-1", "joint-party", now, "setup"),
    )
    rt.store.set(
        "party", "joint-party", "legal_name", "Sensitive Joint Example", source="applicant_stated", collected_by="setup"
    )
    rt.store.set(
        "application_party", "joint-link", "role", "co_applicant", source="applicant_stated", collected_by="setup"
    )
    first = snapshot(rt, "s01-app-1", "s01-cr-1", "examiner")
    second = snapshot(rt, "s01-app-1", "second-request", "examiner")
    first_brr = next(x for x in first["cases"] if x["domain"] == "brr")
    second_brr = next(x for x in second["cases"] if x["domain"] == "brr")
    assert first_brr["case"]["requested_amount"] == Decimal("250000")
    assert second_brr["case"]["requested_amount"] == Decimal("74000")
    assert first["request_ref"] != second["request_ref"]
    assert all(e["request_ref"] == first["request_ref"] for e in first["evidence"])
    assert all(e["request_ref"] == second["request_ref"] for e in second["evidence"])
    assert "loan_ref" not in first and "loan_ref" not in second
    assert "Sensitive Joint Example" not in repr(first) + repr(second)


def test_late_backfill_is_excluded_at_cutoff_with_precise_provenance(seeded_rt, monkeypatch):
    from datetime import timedelta

    rt = seeded_rt
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    now = rt.clock.now()
    rt.clock.set(now + timedelta(hours=1))
    rt.store.set(
        "credit_request",
        "s01-cr-1",
        "requested_amount",
        Decimal("3"),
        as_of_date=now.date(),
        source="staff_observed",
        collected_by="setup",
        change_reason="Late synthetic backfill",
    )
    future = rt.store.get("credit_request", "s01-cr-1", "requested_amount")
    request = snapshot(rt, "s01-app-1", "s01-cr-1", "examiner", as_of=now)
    brr = next(x for x in request["cases"] if x["domain"] == "brr")
    assert "requested_amount" not in brr["case"]
    assert not any(x["domain"] == "brr" and x["field"] == "/requested_amount" for x in request["evidence"])
    later = snapshot(rt, "s01-app-1", "s01-cr-1", "examiner", as_of=now + timedelta(hours=2))
    proof = next(x for x in later["evidence"] if x["domain"] == "brr" and x["field"] == "/requested_amount")
    assert proof["recorded_at"] == future.collected_at
    assert next(x for x in later["cases"] if x["domain"] == "brr")["case"]["requested_amount"] == Decimal("3")
    assert later["input_digest"] != request["input_digest"]


def test_snapshot_rejects_mismatched_release_binding(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    import json

    original = seeded_rt.conn.execute("SELECT lock_json, parameters_json FROM rdd_release LIMIT 1").fetchone()
    alternate = json.loads(original["lock_json"])
    alternate["bundle_id"] = "0" * 64
    seeded_rt.conn.execute(
        "INSERT INTO rdd_release VALUES (?, ?, ?)",
        (alternate["bundle_id"], json.dumps(alternate), original["parameters_json"]),
    )
    seeded_rt.conn.execute("UPDATE rdd_binding SET bundle_id = ?", (alternate["bundle_id"],))
    with pytest.raises(SnapshotUnavailable, match="release binding unavailable"):
        snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    seeded_rt.conn.execute("DELETE FROM rdd_binding")
    with pytest.raises(SnapshotUnavailable, match="release binding unavailable"):
        snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")


def test_repeat_snapshot_does_not_write_database_or_reveal_seed_identity(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    before = seeded_rt.conn.serialize()
    changes = seeded_rt.conn.total_changes
    first = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    second = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "loan_officer")
    assert seeded_rt.conn.serialize() == before
    assert seeded_rt.conn.total_changes == changes
    assert first["input_digest"] == second["input_digest"]
    assert "Rowan Meadowbrook" not in repr(first) + repr(second)
    assert "000-00-0001" not in repr(first) + repr(second)


def test_poisoned_domain_output_is_rejected_before_transport(seeded_rt, monkeypatch):
    from los.review import elig

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    monkeypatch.setattr(
        elig,
        "eligibility_case",
        lambda *_: ({"domain": "elig", "state": "ready", "case": {"tax_id": "POISON-PRIVATE"}}, []),
    )
    with pytest.raises(SnapshotUnavailable, match="snapshot validation unavailable"):
        snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")


def test_changed_pricing_changes_source_version_and_snapshot(seeded_rt, monkeypatch, tmp_path):
    from tests.review import test_hpml_mapping

    test_hpml_mapping.test_independent_apor_source_and_native_facts(seeded_rt, monkeypatch, tmp_path)
    source = tmp_path / "data/review/rdd-apor-benchmarks.json"
    source.write_text(source.read_text().replace("2.629", "2.630"))
    before = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    prior = next(e for e in before["evidence"] if e["domain"] == "hpml" and e["field"] == "/apr")
    seeded_rt.store.set(
        "pricing_terms",
        "synthetic-pricing",
        "apr",
        Decimal("9.100"),
        source="system_derived",
        collected_by="u-officer",
        change_reason="Synthetic reprice",
    )
    after = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    current = next(e for e in after["evidence"] if e["domain"] == "hpml" and e["field"] == "/apr")
    assert next(x for x in after["cases"] if x["domain"] == "hpml")["case"]["apr"] == Decimal("9.100")
    assert prior["source_version"] != current["source_version"]
    assert before["input_digest"] != after["input_digest"]


def test_frozen_register_lineage_is_scoped_in_snapshot(seeded_rt, monkeypatch):
    from los.review import hmda
    from tests.review import test_hmda_mapping

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, facts, locked, mortgage = test_hmda_mapping.sample(monkeypatch)
    mapper = hmda.mortgage_case

    def selected(_rt, _app, _request, request_ref, _now, secret, _trid, _hpml, _brr):
        trid, scoped_mortgage = test_hmda_mapping.scoped_inputs(mortgage, request_ref)
        result = mapper(fake, "a", "r", request_ref, test_hmda_mapping.NOW, secret, trid, scoped_mortgage, None)
        for item in result[1]:
            item["request_ref"] = request_ref
        return result

    monkeypatch.setattr(hmda, "mortgage_case", selected)
    first = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=test_hmda_mapping.NOW)
    case = next(x for x in first["cases"] if x["domain"] == "hmda")
    assert case["case"]["reported_rate_spread"] == Decimal("1.720")
    assert any(e["domain"] == "hmda" and e["field"] == "/reported_rate_spread" for e in first["evidence"])
    facts[("pricing_terms", "p", "apr")].collected_at = test_hmda_mapping.NOW.isoformat()
    changed = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=test_hmda_mapping.NOW)
    assert "reported_rate_spread" not in next(x for x in changed["cases"] if x["domain"] == "hmda")["case"]
    assert not any(e["domain"] == "hmda" and e["field"] == "/reported_rate_spread" for e in changed["evidence"])
    assert first["input_digest"] != changed["input_digest"]
    assert len(locked) == 1


def test_ambiguous_prior_sale_document_does_not_poison_other_domains(seeded_rt, monkeypatch, tmp_path):
    from datetime import timedelta

    from tests.review import test_d10_resale_scope, test_hpml_mapping

    rt = seeded_rt
    test_hpml_mapping.test_independent_apor_source_and_native_facts(rt, monkeypatch, tmp_path)
    source = tmp_path / "data/review/rdd-apor-benchmarks.json"
    source.write_text(source.read_text().replace("2.629", "2.630"))
    test_d10_resale_scope.setup_review(rt)
    rt.clock.set(rt.clock.now() + timedelta(minutes=1))
    rt.store.set(
        "loan",
        "synthetic-loan",
        "consummated_at",
        rt.clock.now(),
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Synthetic consummation time",
    )
    before = snapshot(rt, "s01-app-1", "s01-cr-1", "examiner")
    hpml = next(x for x in before["cases"] if x["domain"] == "hpml")
    assert hpml["state"] == "ready" and "second_appraisal" in hpml["case"]
    review = rt.store.get("credit_request", "s01-cr-1", "hpml_prior_sale_evidence")
    rt.store.set(
        "credit_request",
        "s01-cr-1",
        "hpml_prior_sale_evidence",
        {**review.value, "conflicting_information": True},
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Conflicting synthetic document",
    )
    after = snapshot(rt, "s01-app-1", "s01-cr-1", "examiner")
    hpml = next(x for x in after["cases"] if x["domain"] == "hpml")
    assert hpml["state"] == "ready" and "second_appraisal" not in hpml["case"]
    assert not any(e["domain"] == "hpml" and e["field"].startswith("/second_appraisal") for e in after["evidence"])
    assert next(x for x in after["cases"] if x["domain"] == "brr")["state"] == "ready"


def test_oversized_mapper_value_fails_without_exposing_payload(seeded_rt, monkeypatch):
    from los.review import elig

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    poison = "PRIVATE-MARKER-" + "x" * 5000
    monkeypatch.setattr(
        elig, "eligibility_case", lambda *_: ({"domain": "elig", "state": "ready", "case": {"case_id": poison}}, [])
    )
    with pytest.raises(SnapshotUnavailable, match="snapshot validation unavailable") as error:
        snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    assert "PRIVATE-MARKER" not in str(error.value)


def test_private_field_with_plausible_evidence_is_rejected(seeded_rt, monkeypatch):
    from los.review import elig

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")

    def poisoned(rt, app, req, request_ref, now, secret):
        proof = {
            "domain": "elig",
            "field": "/tax_id",
            "subject_ref": request_ref,
            "request_ref": request_ref,
            "source_type": "record",
            "source_ref": "ref-source",
            "source_version": "ref-version",
            "effective_at": now.isoformat(),
            "recorded_at": now.isoformat(),
            "event": "other",
            "purpose": "other",
            "meaning": "other",
            "unit": "none",
        }
        return {"domain": "elig", "state": "ready", "case": {"tax_id": "PRIVATE-SYNTHETIC"}}, [proof]

    monkeypatch.setattr(elig, "eligibility_case", poisoned)
    with pytest.raises(SnapshotUnavailable, match="snapshot validation unavailable") as error:
        snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    assert "PRIVATE-SYNTHETIC" not in str(error.value)


def test_missing_receipt_is_explicit_and_does_not_invent_a_date(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    original = seeded_rt.store.get
    monkeypatch.setattr(
        seeded_rt.store,
        "get",
        lambda entity, ident, name: (
            None
            if (entity, ident, name) == ("application", "s01-app-1", "received_at")
            else original(entity, ident, name)
        ),
    )
    result = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    brr = next(x for x in result["cases"] if x["domain"] == "brr")
    assert brr == {"domain": "brr", "state": "missing", "reason": "not_recorded"}
    assert not any(e["domain"] == "brr" for e in result["evidence"])


def test_locked_register_cannot_supply_an_unbooked_action_or_leak_row(seeded_rt, monkeypatch):
    import json

    rt = seeded_rt
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    now = rt.clock.now().isoformat()
    rt.conn.execute(
        'INSERT INTO hmda_register_row (application_id, credit_request_id, quarter, "row", '
        "validated, problems, built_at) VALUES (?, ?, ?, ?, 1, ?, ?)",
        ("s01-app-1", "s01-cr-1", "2027Q1", json.dumps({"sensitive_note": "FROZEN-PRIVATE-EXAMPLE"}), "[]", now),
    )
    rt.conn.execute("INSERT INTO hmda_register_lineage VALUES (?, ?, ?)", ("s01-cr-1", "2027Q1", "{}"))
    rt.conn.execute("INSERT INTO hmda_quarter_lock VALUES (?, ?, ?)", ("2027Q1", now, "setup"))
    before = rt.conn.serialize()
    result = snapshot(rt, "s01-app-1", "s01-cr-1", "examiner")
    assert rt.conn.serialize() == before
    assert "FROZEN-PRIVATE-EXAMPLE" not in repr(result)
    hmda = next(x for x in result["cases"] if x["domain"] == "hmda")
    assert hmda["state"] != "ready"
    assert not any(e["domain"] == "hmda" and e["field"] == "/action_taken_date" for e in result["evidence"])


def test_review_rechecks_freshness_after_child_without_read_lock(seeded_rt, monkeypatch):
    from los.review import client

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    observed = []

    def exchange(_payload):
        observed.append(seeded_rt.conn.in_transaction)
        seeded_rt.conn.execute("INSERT INTO app_setting (key, value) VALUES (?, ?)", ("snapshot-change", "changed"))
        return b"synthetic response"

    monkeypatch.setattr(client, "exchange", exchange)
    monkeypatch.setattr(client, "validate_response", lambda *args, **kwargs: {"synthetic": True})
    assert client.review(seeded_rt, "s01-app-1", "s01-cr-1", "examiner") == {
        "availability": "stale",
        "policy_alignment": "not_verified",
    }
    assert observed == [False]


def test_snapshot_with_approved_local_policy_mismatch_holds_only_affected_domain(seeded_rt, monkeypatch):
    from tests.review.test_llim_mapping import test_approved_local_base_is_held_on_sealed_wire

    test_approved_local_base_is_held_on_sealed_wire(seeded_rt, monkeypatch)
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    assert next(case for case in request["cases"] if case["domain"] == "llim") == {
        "domain": "llim",
        "state": "stale",
        "reason": "stale",
    }
    assert next(case for case in request["cases"] if case["domain"] == "brr")["state"] == "ready"


@pytest.mark.parametrize("field, value", [("invented_field", "synthetic"), ("owns_agricultural_land", "yes")])
def test_unknown_native_field_with_matching_evidence_is_rejected(seeded_rt, monkeypatch, field, value):
    from los.review import elig

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")

    def poisoned(rt, app, req, request_ref, now, secret):
        proof = {
            "domain": "elig",
            "field": "/" + field,
            "subject_ref": request_ref,
            "request_ref": request_ref,
            "source_type": "record",
            "source_ref": "ref-source",
            "source_version": "ref-version",
            "effective_at": now.isoformat(),
            "recorded_at": now.isoformat(),
            "event": "other",
            "purpose": "other",
            "meaning": "other",
            "unit": "none",
        }
        return {"domain": "elig", "state": "ready", "case": {field: value}}, [proof]

    monkeypatch.setattr(elig, "eligibility_case", poisoned)
    with pytest.raises(SnapshotUnavailable, match="snapshot validation unavailable"):
        snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")


def test_native_nested_unknown_property_is_rejected():
    import json
    from pathlib import Path

    from los.review.snapshot import _native_property_keys

    path = Path(__file__).resolve().parents[2] / "suite_data/contracts/native/brr.json"
    schema = json.loads(path.read_bytes())
    _native_property_keys({"transaction": {"new_note": True}}, schema, schema)
    with pytest.raises(SnapshotUnavailable, match="snapshot validation unavailable"):
        _native_property_keys({"transaction": {"new_note": True, "invented_nested": "synthetic"}}, schema, schema)


def test_malformed_binding_is_reported_as_unavailable(seeded_rt, monkeypatch):
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    from types import SimpleNamespace

    connection = seeded_rt.conn

    class MalformedBinding:
        def __getattr__(self, name):
            return getattr(connection, name)

        def execute(self, sql, *args):
            if "SELECT r.lock_json FROM rdd_binding" in sql:
                return SimpleNamespace(fetchone=lambda: {"lock_json": "{bad json"})
            return connection.execute(sql, *args)

    monkeypatch.setattr(seeded_rt, "conn", MalformedBinding())
    with pytest.raises(SnapshotUnavailable, match="release binding unavailable") as error:
        snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    assert "bad json" not in str(error.value)


def test_native_schema_read_error_is_reported_without_path(seeded_rt, monkeypatch):
    from pathlib import Path

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    read = Path.read_bytes

    def broken(path):
        if path.name == "brr.json" and path.parent.name == "native":
            raise OSError("PRIVATE-LOCAL-PATH")
        return read(path)

    monkeypatch.setattr(Path, "read_bytes", broken)
    with pytest.raises(SnapshotUnavailable, match="snapshot validation unavailable") as error:
        snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    assert "PRIVATE-LOCAL-PATH" not in str(error.value)
