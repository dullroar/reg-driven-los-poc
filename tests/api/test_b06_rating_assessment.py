"""B06 request-scoped assessments: staff attestation, no assumed LGD or class."""

import pytest

from los.db.connection import connect
from tests.api.test_reports import COMPLIANCE, OFFICER

PATH = "/credit-requests/s01-cr-1/risk-assessments"
UW = "u-uw1"
EXAM = "u-exam"


def body(api):
    doc = api.post("/documents", {"document_type": "other", "source": "Fictional signed analysis"}, OFFICER)
    assert doc.status_code == 200
    document_id = doc.json()["document_id"]
    return {
        "rated_party_id": "s01-party-1",
        "pd_grade": 11,
        "analysis": {
            "source": "Fictional signed analysis",
            "document_id": document_id,
            "assessed_on": "2027-02-25",
            "credit_request_id": "s01-cr-1",
            "rated_party_id": "s01-party-1",
        },
    }


@pytest.mark.spec("042", "AT-46")
@pytest.mark.operation("risk_assessments.record", "risk_assessments.list")
def test_rating_assessment_separate_actual_class_and_unknown_lgd(api):
    value = body(api)
    value["ucs_class"] = "acceptable"
    value["ucs_basis"] = {"source": "Fictional exposure review", "reason": "Supported collection protection"}
    result = api.post(PATH, value, UW)
    assert result.status_code == 200, result.text
    item = api.get(PATH, EXAM).json()["items"][0]
    assert (item["pd_grade"], item["ucs_class"], item["facility_lgd_tier"]) == (11, "acceptable", None)
    assert item["assessment_status"] == "recorded"
    assert item["recorded_by"] == UW and item["analysis"]["source"] == "Fictional signed analysis"
    assert item["ucs_basis"]["reason"] == "Supported collection protection"
    assert "nominal" not in item
    assert api.post(PATH, value, EXAM).status_code == 403
    assert api.post(PATH, value, OFFICER).status_code == 403


def test_rating_assessment_history_and_scope(api):
    first = api.post(PATH, body(api), UW)
    assert first.status_code == 200, first.text
    changed = body(api)
    changed["pd_grade"] = 12
    changed["analysis"]["source"] = "New fictional signed analysis"
    second = api.post(PATH, changed, UW)
    assert second.status_code == 200 and first.json()["assessment_id"] != second.json()["assessment_id"]
    items = api.get(PATH, COMPLIANCE).json()["items"]
    assert [x["pd_grade"] for x in items] == [11, 12]
    invalid = body(api)
    invalid["rated_party_id"] = "no-such-borrower"
    assert api.post(PATH, invalid, UW).status_code in (404, 422)
    assert api.post("/credit-requests/not-a-request/risk-assessments", body(api), UW).status_code == 404
    assert len(api.get(PATH, COMPLIANCE).json()["items"]) == 2


@pytest.mark.parametrize(
    "change",
    [
        "grade_bool",
        "grade_float",
        "grade_15",
        "missing_source",
        "missing_document",
        "missing_date",
        "class_no_basis",
        "tier_no_basis",
    ],
)
def test_rating_assessment_rejects_missing_or_invalid_evidence(api, change):
    value = body(api)
    if change == "grade_bool":
        value["pd_grade"] = True
    if change == "grade_float":
        value["pd_grade"] = 11.0
    if change == "grade_15":
        value["pd_grade"] = 15
    if change == "missing_source":
        value["analysis"].pop("source")
    if change == "missing_document":
        value["analysis"].pop("document_id")
    if change == "missing_date":
        value["analysis"].pop("assessed_on")
    if change == "class_no_basis":
        value["ucs_class"] = "acceptable"
    if change == "tier_no_basis":
        value["facility_lgd_tier"] = "tier_1"
    assert api.post(PATH, value, UW).status_code in (400, 422)


def test_rating_assessment_cannot_be_written_by_generic_fact_or_child(api):
    made = api.post(PATH, body(api), UW)
    assert made.status_code == 200
    key = made.json()["assessment_id"]
    facts = {"values": {"pd_grade": "1"}, "source": "document", "change_reason": "test"}
    assert api.post(f"/entities/credit_risk_assessment/{key}/facts", facts, UW).status_code in (403, 404, 422)
    assert api.post("/entities/credit_request/s01-cr-1/children/credit_risk_assessment", facts, UW).status_code in (
        400,
        403,
        404,
        422,
    )


def test_rating_assessment_wrong_document_scope_rejected(api):
    value = body(api)
    value["analysis"]["credit_request_id"] = "other-request"
    assert api.post(PATH, value, UW).status_code == 422
    value = body(api)
    value["analysis"]["rated_party_id"] = "other-person"
    assert api.post(PATH, value, UW).status_code == 422


def test_rating_assessment_tier_needs_separate_uncalibrated_evidence(api):
    value = body(api)
    value["facility_lgd_tier"] = "tier_2"
    value["lgd_basis"] = {"source": "Fictional facility review", "reason": "Local uncalibrated tier"}
    response = api.post(PATH, value, UW)
    assert response.status_code == 200, response.text
    item = api.get(PATH, EXAM).json()["items"][0]
    assert item["facility_lgd_tier"] == "tier_2" and item["ucs_class"] is None
    assert item["lgd_basis"]["reason"] == "Local uncalibrated tier"


def test_rating_assessment_unknown_document_does_not_prove_analysis(api):
    value = body(api)
    value["analysis"]["document_id"] = "not-a-recorded-document"
    assert api.post(PATH, value, UW).status_code == 422


def test_rating_assessment_analysis_is_not_recorded_as_ucs_or_lgd_evidence(api):
    made = api.post(PATH, body(api), UW)
    assert made.status_code == 200
    key = made.json()["assessment_id"]
    data = api.get(f"/entities/credit_risk_assessment/{key}/facts", EXAM).json()["facts"]
    assert data["analysis_basis"]["value"]["source"] == "Fictional signed analysis"
    assert data["pd_grade"]["supporting_document_id"] == data["analysis_document_id"]["value"]
    assert data["pd_grade"]["as_of_date"] == "2027-02-25"
    assert "ucs_classification_basis" not in data
    assert "facility_lgd_basis" not in data


def test_rating_incomplete_preexisting_assessment_needs_review_without_inventing_grade(api):
    conn = connect(api.db)
    try:
        conn.execute(
            "INSERT INTO credit_risk_assessment (id, credit_request_id, created_by, created_at) "
            "VALUES ('LEGACY-REVIEW','s01-cr-1','u-uw1','2027-02-01T08:00:00-06:00')"
        )
    finally:
        conn.close()
    response = api.get(PATH, EXAM)
    assert response.status_code == 200, response.text
    item = response.json()["items"][0]
    assert item["assessment_id"] == "LEGACY-REVIEW"
    assert item["assessment_status"] == "needs_review"
    assert item["pd_grade"] is item["ucs_class"] is item["facility_lgd_tier"] is None


def test_rating_assessment_reader_role_also_applies_to_generic_fact_route(api, user_with):
    made = api.post(PATH, body(api), UW)
    assert made.status_code == 200, made.text
    key = made.json()["assessment_id"]
    assert api.get(f"/entities/credit_risk_assessment/{key}/facts", EXAM).status_code == 200
    assert api.get(f"/entities/credit_risk_assessment/{key}/facts", user_with("funding_authorizer")).status_code == 404


def test_rating_assessment_each_supported_basis_has_own_fact(api):
    value = body(api)
    value["ucs_class"] = "acceptable"
    value["ucs_basis"] = {"source": "Exposure analysis", "reason": "Collection protection"}
    value["facility_lgd_tier"] = "tier_2"
    value["lgd_basis"] = {"source": "Facility analysis", "reason": "Uncalibrated tier"}
    made = api.post(PATH, value, UW)
    assert made.status_code == 200
    data = api.get(f"/entities/credit_risk_assessment/{made.json()['assessment_id']}/facts", EXAM).json()["facts"]
    assert data["analysis_basis"]["value"] == value["analysis"]
    assert data["ucs_classification_basis"]["value"] == value["ucs_basis"]
    assert data["facility_lgd_basis"]["value"] == value["lgd_basis"]
    assert all(
        data[key]["collected_by"] == UW for key in ("analysis_basis", "ucs_classification_basis", "facility_lgd_basis")
    )
