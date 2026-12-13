"""The HPML rate test and the second-appraisal question have separate statuses."""

import pytest


@pytest.mark.spec("AR-05")
@pytest.mark.operation("determinations.run", "determinations.get", "regimes.status")
def test_hpml_pending_second_appraisal_has_named_attention_and_independent_duties(api, db_path):
    from datetime import date

    from tests.api.test_decisions import set_fact

    app, request, user = "s01-app-1", "s01-cr-1", "u-officer"
    set_fact(db_path, "credit_request", request, "expected_closing_date", date(2027, 3, 20))
    priced = api.post(
        f"/credit-requests/{request}/pricing",
        {"terms": {"note_rate": "8.050", "rate_type": "fixed", "rate_set_date": "2027-03-01"}},
        user,
    )
    assert priced.status_code == 200, priced.text
    assert priced.json()["rate_spread"] == "1.500"
    run = api.post(f"/applications/{app}/determinations/run", {}, user)
    assert run.status_code == 200, run.text
    items = api.get(f"/applications/{app}/determinations", user).json()["items"]
    summary = next(item for item in items if item["rule_id"] == "AR-05" and item["subject_id"] == request)
    assert any("seller_acquisition_date" in name for name in summary["missing_facts"]), summary["missing_facts"]
    assert summary["outcome"] == "hpml", summary
    detail = api.get(f"/determinations/{summary['determination_id']}", user).json()
    assert detail["details"]["second_appraisal_status"] == "pending"
    assert detail["details"]["second_appraisal_required"] is None
    assert detail["details"]["appraisal_required"] is True
    assert isinstance(detail["details"]["escrow_required"], bool)
    assert any("seller" in name or "contract" in name for name in detail["missing_facts"])
    regimes = api.get(f"/applications/{app}/regimes", "u-comp").json()["regimes"]
    hpml = next(item for item in regimes if item["regime_id"] == "hpml")
    assert hpml["mark"] == "attention"
    assert any(reason["rule"] == "AR-05" and "second appraisal" in reason["text"].lower() for reason in hpml["reasons"])
    asked = api.post(
        f"/determinations/{summary['determination_id']}/override",
        {"outcome": "not_hpml", "reason": "A reviewer requested a different outcome."},
        user,
    )
    assert asked.status_code == 200, asked.text
    approved = api.post(f"/overrides/{asked.json()['override_id']}/approve", {}, "u-appr1")
    assert approved.status_code == 200, approved.text
    marks = api.get(f"/applications/{app}/regimes", "u-comp").json()["regimes"]
    hpml = next(item for item in marks if item["regime_id"] == "hpml")
    assert hpml["mark"] == "attention"
    assert any(reason["rule"] == "AR-05" and "second appraisal" in reason["text"].lower() for reason in hpml["reasons"])


def test_electronic_appraisal_copy_requires_scoped_delivery_evidence(api):
    from los.operations import open_session
    from los.workflow.events import events_of
    from tests.api.test_valuations import order

    valuation = order(api)
    facts = {
        "value": "275000.00",
        "valuation_kind": "appraisal",
        "report_date": "2027-03-01",
        "credential": "state_certified",
        "independence_attestation": "true",
        "no_target_value_certification": "true",
    }
    assert api.post(f"/valuations/{valuation}/complete", {"facts": facts}, "u-appraiser").status_code == 200
    with open_session(api.db) as rt:
        version = next(
            e.event_id for e in events_of(rt, "s01-app-1", "EV-08") if e.payload.get("valuation_id") == valuation
        )
    body = {
        "valuation_id": valuation,
        "version_event_id": version,
        "recipient_party_id": "s01-party-1",
        "method": "electronic",
        "delivered_at": "2027-03-01T10:00:00-07:00",
        "received_at": "2027-03-01T10:00:00-07:00",
        "receipt_evidence": "Synthetic receipt",
    }
    response = api.post("/applications/s01-app-1/valuation-copies", body, "u-officer")
    assert response.status_code == 403, response.text
    path = "/applications/s01-app-1/electronic-delivery-evidence"
    entries = [
        ("agreement", "2027-02-20T10:00:00-07:00", {}),
        (
            "consumer_consent",
            "2027-02-23T10:00:00-07:00",
            {
                "disclosures_at": "2027-02-21T09:00:00-07:00",
                "hardware_statement_at": "2027-02-22T09:00:00-07:00",
                "confirmation_at": "2027-02-24T10:00:00-07:00",
                "affirmative": True,
                "electronic_confirmation": True,
                "access_demonstrated": True,
                "required_statement_complete": True,
                "hardware_statement_complete": True,
                "notice_ids": ["appraisal_copy"],
                "form": "pdf",
            },
        ),
        (
            "delivery",
            "2027-02-25T10:00:00-07:00",
            {
                "notice_id": "appraisal_copy",
                "retainable": True,
                "form": "pdf",
                "valuation_id": valuation,
                "version_event_id": version + 1,
            },
        ),
    ]
    for kind, when, evidence in entries:
        saved = api.post(
            path,
            {
                "party_id": "s01-party-1",
                "kind": kind,
                "occurred_at": when,
                "evidence": {"reference": "Synthetic", **evidence},
            },
            "u-officer",
        )
        assert saved.status_code == 200, saved.text
    assert api.post("/applications/s01-app-1/valuation-copies", body, "u-officer").status_code == 403
    kind, _, evidence = entries[-1]
    evidence["version_event_id"] = version
    saved = api.post(
        path,
        {
            "party_id": "s01-party-1",
            "kind": kind,
            "occurred_at": "2027-02-26T10:00:00-07:00",
            "evidence": {"reference": "Synthetic", **evidence},
        },
        "u-officer",
    )
    assert saved.status_code == 200, saved.text
    supported = api.post("/applications/s01-app-1/valuation-copies", body, "u-officer")
    assert supported.status_code == 200, supported.text
    from los.workflow.events import record_event

    with open_session(api.db) as rt:
        version2 = record_event(rt, "s01-app-1", "EV-08", by="u-officer", payload={"valuation_id": valuation}).event_id
    evidence["version_event_id"] = version2
    saved = api.post(
        path,
        {
            "party_id": "s01-party-1",
            "kind": "delivery",
            "occurred_at": "2027-02-27T10:00:00-07:00",
            "evidence": {"reference": "Synthetic", **evidence},
        },
        "u-officer",
    )
    assert saved.status_code == 200, saved.text
    assert api.post("/applications/s01-app-1/valuation-copies", body, "u-officer").status_code == 200
    assert (
        api.post(
            "/applications/s01-app-1/valuation-copies", {**body, "version_event_id": version2}, "u-officer"
        ).status_code
        == 200
    )


@pytest.mark.operation("valuations.record_hpml_prior_sale_review")
def test_unproven_prior_sale_cannot_waive_second_appraisal(api, db_path):
    from datetime import date
    from decimal import Decimal

    from tests.api.test_decisions import set_fact

    app, request, collateral, user = "s01-app-1", "s01-cr-1", "s01-col-1", "u-officer"
    set_fact(db_path, "credit_request", request, "expected_closing_date", date(2027, 3, 20))
    for name, value in {
        "seller_acquisition_date": date(2027, 1, 1),
        "contract_date": date(2027, 3, 1),
        "seller_acquisition_price": Decimal("250000.00"),
        "contract_price": Decimal("255000.00"),
    }.items():
        set_fact(db_path, "collateral", collateral, name, value, "applicant_stated")
    priced = api.post(
        f"/credit-requests/{request}/pricing",
        {"terms": {"note_rate": "8.050", "rate_type": "fixed", "rate_set_date": "2027-03-01"}},
        user,
    )
    assert priced.status_code == 200, priced.text
    assert api.post(f"/applications/{app}/determinations/run", {}, user).status_code == 200
    items = api.get(f"/applications/{app}/determinations", user).json()["items"]
    summary = next(item for item in items if item["rule_id"] == "AR-05" and item["subject_id"] == request)
    detail = api.get(f"/determinations/{summary['determination_id']}", user).json()
    assert detail["details"]["second_appraisal_status"] == "pending", detail
    path = f"/credit-requests/{request}/hpml-prior-sale-review"
    fake = {
        "collateral_id": collateral,
        "sale_document_id": "missing",
        "contract_document_id": "missing",
        "rationale": "Reviewed written records.",
        "written_sources_reviewed": True,
        "conflicting_information": False,
        "sale_price_is_actual": True,
    }
    assert api.post(path, {"evidence": fake}, "u-uw1").status_code == 422
    document_ids = []
    for _ in range(2):
        saved = api.post(
            "/documents", {"document_type": "other", "source": "Synthetic evidence", "application_id": app}, user
        )
        assert saved.status_code == 200, saved.text
        document_ids.append(saved.json()["document_id"])
    evidence = {**fake, "sale_document_id": document_ids[0], "contract_document_id": document_ids[1]}
    assert api.post(path, {"evidence": {**evidence, "conflicting_information": True}}, "u-uw1").status_code == 200
    assert api.post(path, {"evidence": {**evidence, "sale_price_is_actual": False}}, "u-uw1").status_code == 200
    generic = api.post(
        f"/entities/credit_request/{request}/facts",
        {"values": {"hpml_prior_sale_evidence": "{}"}, "source": "document"},
        "u-uw1",
    )
    assert generic.status_code == 422
    result = api.post(path, {"evidence": evidence}, "u-uw1")
    assert result.status_code == 200, result.text
    items = api.get(f"/applications/{app}/determinations", user).json()["items"]
    current = next(item for item in items if item["rule_id"] == "AR-05" and item["subject_id"] == request)
    detail = api.get(f"/determinations/{current['determination_id']}", user).json()
    assert detail["details"]["second_appraisal_status"] == "not_required"
    from los.runtime import close_runtime
    from los.workflow.gates import check
    from tests.api.test_decisions import runtime

    rt = runtime(db_path)
    try:
        assert not any(
            b.code in {"G05_HPML_SECOND_APPRAISAL_PENDING", "G05_HPML_SECOND_APPRAISAL_REQUIRED"}
            for b in check(rt, "G-05", app).blockers
        )
    finally:
        close_runtime(rt)
    set_fact(db_path, "document", document_ids[0], "hash", "synthetic-revised-hash", "document")
    rt = runtime(db_path)
    try:
        assert any(b.code == "G05_HPML_SECOND_APPRAISAL_PENDING" for b in check(rt, "G-05", app).blockers)
    finally:
        close_runtime(rt)
    assert api.post(path, {"evidence": evidence}, "u-uw1").status_code == 200
    conflicted = api.post(path, {"evidence": {**evidence, "conflicting_information": True}}, "u-uw1")
    assert conflicted.status_code == 200, conflicted.text
    rt = runtime(db_path)
    try:
        assert any(b.code == "G05_HPML_SECOND_APPRAISAL_PENDING" for b in check(rt, "G-05", app).blockers)
    finally:
        close_runtime(rt)
    set_fact(db_path, "collateral", collateral, "contract_price", Decimal("300000.00"), "applicant_stated")
    assert api.post(f"/applications/{app}/determinations/run", {}, user).status_code == 200
    items = api.get(f"/applications/{app}/determinations", user).json()["items"]
    current = next(item for item in items if item["rule_id"] == "AR-05" and item["subject_id"] == request)
    detail = api.get(f"/determinations/{current['determination_id']}", user).json()
    assert detail["details"]["second_appraisal_status"] == "pending"
    set_fact(db_path, "collateral", collateral, "contract_price", Decimal("255000.00"), "applicant_stated")
    assert api.post(path, {"evidence": evidence}, "u-uw1").status_code == 200
    set_fact(db_path, "collateral", collateral, "contract_price", Decimal("256000.00"), "applicant_stated")
    rt = runtime(db_path)
    try:
        assert any(b.code == "G05_HPML_SECOND_APPRAISAL_PENDING" for b in check(rt, "G-05", app).blockers)
    finally:
        close_runtime(rt)
    assert api.post(f"/applications/{app}/determinations/run", {}, user).status_code == 200
    items = api.get(f"/applications/{app}/determinations", user).json()["items"]
    current = next(item for item in items if item["rule_id"] == "AR-05" and item["subject_id"] == request)
    detail = api.get(f"/determinations/{current['determination_id']}", user).json()
    assert detail["details"]["second_appraisal_status"] == "pending"
    set_fact(db_path, "collateral", collateral, "contract_price", Decimal("300000.00"), "applicant_stated")
    assert api.post(f"/applications/{app}/determinations/run", {}, user).status_code == 200
    items = api.get(f"/applications/{app}/determinations", user).json()["items"]
    current = next(item for item in items if item["rule_id"] == "AR-05" and item["subject_id"] == request)
    detail = api.get(f"/determinations/{current['determination_id']}", user).json()
    assert detail["details"]["second_appraisal_status"] == "required"
