"""Test the narrow YBS experience mapping with synthetic stored records."""

import os
from datetime import date

from los.review.contract import _request, _wire
from los.review.snapshot import snapshot
from los.suite_data import read_los_policy_adoption


def test_experience_requires_actual_loan_and_current_evidence(seeded_rt, monkeypatch):
    rt = seeded_rt
    rt.clock.advance(days=2)
    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    monkeypatch.setattr("los.review.ybs._escrow_document", lambda *args: {"version": "synthetic"})
    app, req, link, party = "s01-app-1", "s01-cr-1", "s01-ap-1", "s01-party-1"
    plan = rt.store.set(
        "credit_request",
        req,
        "expected_closing_date",
        date(2027, 3, 3),
        source="staff_observed",
        collected_by="u-officer",
    )
    selected = read_los_policy_adoption(
        rt.conn,
        "lender.d06.experience_range_review",
        date(2027, 3, 3),
        unit="none",
        selector="origination_date",
        value_type="text",
    ).selected
    policy = {
        name: getattr(selected, name) for name in ("bundle_id", "key", "row_id", "source", "as_of", "start", "end")
    }

    def fact_id(entity, identity, field):
        return rt.store.get(entity, identity, field).fact_id

    evidence = {
        "application_id": app,
        "request_id": req,
        "application_party_id": link,
        "subject_id": party,
        "earliest_start": "2017-01-01",
        "latest_start": "2017-02-01",
        "planned_origination_date": "2027-03-03",
        "observed_at": rt.clock.now().isoformat(),
        "document_id": "synthetic-document",
        "role_fact_id": fact_id("application_party", link, "role"),
        "liability_fact_id": fact_id("application_party", link, "liability"),
        "signs_note_fact_id": fact_id("application_party", link, "signs_note"),
        "party_kind_fact_id": fact_id("party", party, "party_kind"),
        "planned_date_fact_id": plan.fact_id,
        "previous_fact_id": None,
        "evidence_status": "attested_only",
        "policy_date_status": "planned_only",
        "document_versions": {"version": "synthetic"},
        "policy_selection": policy,
    }
    rt.conn.execute(
        "INSERT INTO document (id, created_at, created_by) VALUES (?, ?, ?)",
        ("synthetic-document", rt.clock.now().isoformat(), "u-officer"),
    )
    rt.store.set(
        "party",
        party,
        "produces_agricultural_products",
        "Y",
        source="document",
        collected_by="u-officer",
        supporting_document_id="synthetic-document",
        verification_status="stated",
    )
    rt.store.set(
        "credit_request",
        req,
        "ybs_experience_evidence",
        evidence,
        source="document",
        collected_by="u-officer",
        supporting_document_id="synthetic-document",
        verification_status="stated",
    )
    first = snapshot(rt, app, req, "examiner")
    assert next(item for item in first["cases"] if item["domain"] == "ybs")["state"] == "not_run"
    rt.conn.execute(
        "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("synthetic-loan", req, rt.clock.now().isoformat(), "u-officer"),
    )
    rt.store.set(
        "loan", "synthetic-loan", "consummated_at", rt.clock.now(), source="staff_observed", collected_by="u-officer"
    )
    selected = snapshot(rt, app, req, "examiner")
    case = next(item for item in selected["cases"] if item["domain"] == "ybs")
    assert case["state"] == "ready"
    assert case["case"]["loan_origination_date"] == "2027-03-03"
    assert case["case"]["subjects"][0]["is_agricultural_producer"] is True
    assert case["supplement"]["experience"][0]["earliest_start"] == "2017-01-01"
    assert "s01-party-1" not in repr(selected)
    lock, docs, _ = _wire()
    _request(
        selected,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )
    if os.environ.get("RDD_REVIEW_PYTHON") and os.environ.get("RDD_REVIEW_ROOT"):
        from los.review.client import review

        response = review(rt, app, req, "examiner")
        assert response["availability"] == "available"
        reviewed = next(item for item in response["review"]["domains"] if item["domain"] == "ybs")
        assert reviewed["state"] not in {"not_run", "unavailable"}
    rt.store.set(
        "application_party",
        link,
        "signs_note",
        False,
        source="staff_observed",
        collected_by="u-officer",
        change_reason="Synthetic correction",
    )
    stale = snapshot(rt, app, req, "examiner")
    assert next(item for item in stale["cases"] if item["domain"] == "ybs")["state"] == "not_run"
