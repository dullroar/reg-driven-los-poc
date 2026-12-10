import pytest


@pytest.mark.operation("reports.classification")
def test_classification_report_is_readable_by_examiner(api):
    response = api.get("/reports/classification", "u-exam")
    assert response.status_code == 200, response.text
    assert {"classes", "unclassified", "total", "missing_principal", "reconciled"} <= response.json().keys()
    assert api.get("/reports/classification", "u-appraiser").status_code == 403


@pytest.mark.operation("classification.record")
def test_classification_record_api_role_and_validation(api):
    body = {
        "classifications": {
            "business_activity_class": {"code": "farm_operation", "source": "farm plan", "effective_date": "2027-03-01"}
        }
    }
    result = api.post("/credit-requests/s01-cr-1/classifications", body, "u-officer")
    assert result.status_code == 200, result.text
    assert api.post("/credit-requests/s01-cr-1/classifications", body, "u-exam").status_code == 403


@pytest.mark.operation("classification.record")
def test_classification_write_history_uses_authenticated_actor(api):
    path = "/credit-requests/s01-cr-1/classifications"
    values = {
        "business_activity_class": {"code": "farm_operation", "source": "farm plan", "effective_date": "2027-03-01"}
    }
    assert api.post(path, {"classifications": values}, "u-officer").status_code == 200
    values["business_activity_class"] = {
        "code": "other_identified",
        "source": "revised plan",
        "effective_date": "2027-03-01",
    }
    assert api.post(path, {"classifications": values, "change_reason": "Revised plan"}, "u-uw1").status_code == 200
    current = api.get("/entities/credit_request/s01-cr-1/facts", "u-uw1").json()["facts"]
    assert current["business_activity_class"]["value"] == "other_identified"
    assert current["business_activity_class"]["collected_by"] == "u-uw1"
    history = api.get("/entities/credit_request/s01-cr-1/facts/business_activity_class/history", "u-uw1").json()[
        "items"
    ]
    assert len(history) == 2
    assert {item["value"] for item in history} == {"farm_operation", "other_identified"}


@pytest.mark.operation("classification.record")
def test_classification_generic_paths_refuse_unsourced_class(api):
    response = api.post(
        "/entities/credit_request/s01-cr-1/facts",
        {"values": {"business_activity_class": "farm_operation"}, "source": "staff_observed"},
        "u-officer",
    )
    assert response.status_code == 422, response.text
    response = api.post(
        "/applications/s01-app-1/credit-requests",
        {
            "facts": {"requested_amount": "1000", "business_activity_class": "farm_operation"},
            "purposes": [{"amount": "1000", "purpose_class": "business_commercial"}],
        },
        "u-officer",
    )
    assert response.status_code == 422, response.text


@pytest.mark.operation("classification.record")
def test_classification_revision_requires_specific_reason(api):
    path = "/credit-requests/s01-cr-1/classifications"
    first = {"business_activity_class": {"code": "farm_operation", "source": "plan", "effective_date": "2027-03-01"}}
    later = {
        "business_activity_class": {"code": "other_identified", "source": "new plan", "effective_date": "2027-03-01"}
    }
    assert api.post(path, {"classifications": first}, "u-officer").status_code == 200
    assert api.post(path, {"classifications": later}, "u-officer").status_code == 422
    assert (
        api.post(path, {"classifications": later, "change_reason": "Revised business plan"}, "u-officer").status_code
        == 200
    )
