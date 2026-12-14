"""D15 operations are callable only by authorized independent reviewers."""

import pytest


def ok(response):
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.operation("d15.record_worksheet", "d15.review_screen")
def test_d15_api_independent_review_missing_and_replacement(api):
    ok(api.post("/clock", {"now": "2027-03-03T09:00:00-06:00"}, "u-admin"))
    app = ok(api.post("/applications", {"channel": "in_person"}, "u-officer"))["application_id"]
    request = ok(
        api.post(
            f"/applications/{app}/credit-requests",
            {
                "facts": {"requested_amount": "100000.00"},
                "purposes": [
                    {"amount": "60000.00", "purpose_class": "agricultural"},
                    {"amount": "40000.00", "purpose_class": "personal_family_household"},
                ],
            },
            "u-officer",
        )
    )["credit_request_id"]
    document = ok(
        api.post(
            "/documents",
            {"document_type": "other", "source": "Synthetic worksheet", "application_id": app},
            "u-officer",
        )
    )["document_id"]
    doc_path = f"/entities/document/{document}/facts"
    ok(
        api.post(
            doc_path, {"values": {"effective_date": "2027-03-03", "hash": "a" * 64}, "source": "document"}, "u-officer"
        )
    )
    base = f"/applications/{app}/credit-requests/{request}"
    worksheet = base + "/d15-worksheet"
    review = base + "/d15-review"
    evidence = {
        "document_id": document,
        "as_of_date": "2027-03-03",
        "complete": False,
        "agricultural": None,
        "total": None,
    }
    assert api.post(worksheet, {"evidence": evidence}, "u-officer").status_code == 403
    assert api.post(review, {"judgment": "supported"}, "u-officer").status_code == 403
    ok(api.post(worksheet, {"evidence": evidence}, "u-uw1"))
    assert api.post(review, {"judgment": "supported"}, "u-uw1").status_code == 422
    assert ok(api.post(review, {"judgment": "supported"}, "u-uw2"))["state"] == "held"
    evidence.update(complete=True, agricultural="60000.00", total="100000.00")
    first = ok(api.post(worksheet, {"evidence": evidence}, "u-uw1"))["worksheet_event_id"]
    assert ok(api.post(review, {"judgment": "supported"}, "u-uw2"))["state"] == "screen_met"
    ok(
        api.post(
            doc_path,
            {"values": {"hash": "b" * 64}, "source": "document", "change_reason": "Replaced source"},
            "u-officer",
        )
    )
    assert api.post(review, {"judgment": "supported"}, "u-uw2").status_code == 422
    replacement = ok(api.post(worksheet, {"evidence": evidence}, "u-uw1"))["worksheet_event_id"]
    assert replacement != first
    assert ok(api.post(review, {"judgment": "uncertain"}, "u-uw2"))["state"] == "specialist_review"
