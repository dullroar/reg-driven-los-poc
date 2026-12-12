"""Retained staff checks show timing issues without claiming a statutory source."""

from tests.api.test_mla_coverage_draft import OFFICER, PARTY, PATH, doc


def _check(api, checked):
    data = {
        "party_id": PARTY,
        "method": "dmdc",
        "result": "not_covered",
        "checked_at": checked,
        "source_document_id": doc(api),
        "source_reference": "fictional staff-reviewed source",
    }
    response = api.post(PATH + "/checks", data, OFFICER)
    assert response.status_code == 200, response.text
    event_id = response.json()["check_event_id"]
    items = api.get(PATH, "u-exam").json()["checks"]
    return next(item for item in items if item["event_id"] == event_id)


def test_mla_old_staff_check_is_visible_as_timing_review(api):
    result = _check(api, "2027-01-12T10:00:00-06:00")
    assert result["timing"]["problem"] == "outside_30_days_before_recorded_receipt"
    assert result["timing"]["within_30_days_before_recorded_receipt"] is False
    assert result["timing"]["anchor_fact_id"]
    assert result["timing"]["anchor_basis"] == "recorded_application_receipt_not_verified_initiation"
    assert result["safe_harbor"] == "not_established"


def test_mla_early_staff_check_is_not_verified_even_within_window(api):
    result = _check(api, "2027-02-20T10:00:00-06:00")
    assert result["timing"]["problem"] == "method_not_independently_verified"
    assert result["timing"]["within_30_days_before_recorded_receipt"] is True
    assert result["timing"]["anchor_fact_id"]
    assert result["safe_harbor"] == "not_established"
