import pytest

from los.db.connection import connect


@pytest.mark.operation("hvcre.reclassify")
def test_reclass_operation_restricts_actor_and_refuses_incomplete_evidence(api):
    body = {
        "collateral_id": "s01-col-1",
        "completion_evidence": {},
        "cash_flow_evidence": {},
        "underwriting_criterion": {},
        "current_exposure": {},
    }
    path = "/credit-requests/s01-cr-1/hvcre-reclassification"
    assert api.post(path, body, "u-officer").status_code == 403
    assert api.post(path, body, "u-appr1").status_code == 422


def test_reclass_generic_child_creation_is_refused(api):
    response = api.post(
        "/entities/credit_request/s01-cr-1/children/hvcre_reclassification",
        {"values": {}, "source": "staff_observed"},
        "u-officer",
    )
    assert response.status_code in (400, 403), response.text


@pytest.mark.operation("hvcre.reclassifications")
def test_reclass_read_is_examiner_accessible_and_scoped(api):
    response = api.get("/credit-requests/s01-cr-1/hvcre-reclassifications", "u-exam")
    assert response.status_code == 200, response.text
    assert response.json()["items"] == []
    assert api.get("/credit-requests/absent/hvcre-reclassifications", "u-exam").status_code == 404
    assert api.get("/credit-requests/s01-cr-1/hvcre-reclassifications", "u-appraiser").status_code == 403


def test_reclass_evidence_cannot_be_read_through_generic_facts_by_unrelated_role(api, user_with):
    conn = connect(api.db)
    try:
        conn.execute(
            "INSERT INTO hvcre_reclassification (id,credit_request_id,created_at,created_by) "
            "VALUES ('SCOPE-ONLY','s01-cr-1','2027-03-01T09:00:00-06:00','u-appr1')"
        )
    finally:
        conn.close()
    base = "/entities/hvcre_reclassification/SCOPE-ONLY/facts"
    assert api.get(base, "u-exam").status_code == 200
    assert api.get(base, user_with("funding_authorizer")).status_code == 404


def test_hvcre_capital_evidence_uses_the_real_document_and_valuation_routes(api):
    import json

    from tests.api.test_valuations import order

    officer = "u-officer"
    app = "s01-app-1"
    request = "s01-cr-1"
    repayment = api.post(
        f"/entities/credit_request/{request}/children/repayment_source",
        {
            "values": {
                "depends_on_collateral_sale": "Y",
                "depends_on_refinancing": "N",
                "depends_on_future_income_of_property": "N",
                "depends_on_real_estate_rental": "N",
            },
            "source": "staff_observed",
        },
        officer,
    )
    assert repayment.status_code == 200, repayment.text
    collateral = api.post(
        "/entities/collateral/s01-col-1/facts",
        {
            "values": {
                "collateral_type": "commercial_real_estate",
                "residential_units": "0",
                "income_producing": "N",
                "agricultural_land": "N",
            },
            "source": "staff_observed",
            "change_reason": "Synthetic commercial project",
        },
        officer,
    )
    assert collateral.status_code == 200, collateral.text
    valuation = order(api)
    completed = api.post(
        f"/valuations/{valuation}/complete",
        {
            "facts": {
                "value": "4000000.00",
                "valuation_kind": "appraisal",
                "value_basis": "as_completed",
                "report_date": "2027-03-01",
                "credential": "state_certified",
                "independence_attestation": "true",
                "no_target_value_certification": "true",
            }
        },
        "u-appraiser",
    )
    assert completed.status_code == 200, completed.text
    assert api.post(f"/valuations/{valuation}/rely-on", {}, "u-uw1").status_code == 200
    document = api.post(
        "/documents", {"document_type": "other", "source": "Synthetic HVCRE review", "application_id": app}, officer
    )
    assert document.status_code == 200, document.text
    document_id = document.json()["document_id"]
    evidence = {
        "application_id": app,
        "credit_request_id": request,
        "collateral_id": "s01-col-1",
        "valuation_id": valuation,
        "appraisal_for_extension": True,
        "project_category": "commercial_construction",
        "lien_basis": "all_senior_and_subject_liens",
        "loan_amount": "2000000",
        "total_liens": "2000000",
        "appraised_value": "4000000",
        "as_of_date": "2027-03-01",
        "attested_by": officer,
        "document_id": document_id,
    }
    facts = {
        "requested_amount": "2000000",
        "adc_for_income_producing_property": "Y",
        "as_completed_value": "4000000",
        "borrower_contributed_capital": "600000",
        "ltv_within_supervisory_limit": "Y",
        "contribution_before_first_advance": "Y",
        "capital_retention_required_by_contract": "Y",
        "hvcre_capital_evidence": json.dumps(evidence),
    }
    saved = api.post(
        f"/entities/credit_request/{request}/facts",
        {
            "values": facts,
            "source": "document",
            "as_of_date": "2027-03-01",
            "supporting_document_id": document_id,
            "change_reason": "Synthetic review",
        },
        officer,
    )
    assert saved.status_code == 200, saved.text
    response = api.post(f"/applications/{app}/determinations/run", {}, officer)
    assert response.status_code == 200, response.text
    rows = api.get(f"/applications/{app}/determinations", officer).json()["items"]
    result = next(row for row in rows if row["rule_id"] == "AR-19" and row["subject_id"] == request)
    assert result["outcome"] == "not_hvcre", result
    assert "borrower contributed" in result["rationale"], result

    other_app = api.post("/applications", {"channel": "in_person"}, officer)
    assert other_app.status_code == 200, other_app.text
    other_doc = api.post(
        "/documents",
        {"document_type": "other", "source": "Other file", "application_id": other_app.json()["application_id"]},
        officer,
    )
    assert other_doc.status_code == 200, other_doc.text
    other_id = other_doc.json()["document_id"]
    evidence["document_id"] = other_id
    saved = api.post(
        f"/entities/credit_request/{request}/facts",
        {
            "values": {"hvcre_capital_evidence": json.dumps(evidence)},
            "source": "document",
            "as_of_date": "2027-03-01",
            "supporting_document_id": other_id,
            "change_reason": "Other file test",
        },
        officer,
    )
    assert saved.status_code == 200, saved.text
    assert api.post(f"/applications/{app}/determinations/run", {}, officer).status_code == 200
    rows = api.get(f"/applications/{app}/determinations", officer).json()["items"]
    result = next(row for row in rows if row["rule_id"] == "AR-19" and row["subject_id"] == request)
    assert result["outcome"] == "indeterminate", result
    assert "hvcre_capital_evidence" in result["rationale"]
