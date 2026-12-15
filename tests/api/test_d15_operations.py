"""D15 operations are callable only by authorized independent reviewers."""

import pytest


def ok(response):
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.operation("d15.record_worksheet", "d15.review_screen", "d15.status")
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
    status = base + "/d15-status"
    initial = ok(api.get(status, "u-uw2"))
    assert initial == {
        "state": "held",
        "specialist_review_required": True,
        "specialist_review_completed": False,
        "reason": "worksheet_missing",
    }
    assert api.get(status, "u-officer").status_code == 403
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
    missing = ok(api.post(review, {"judgment": "supported"}, "u-uw2"))
    assert (
        missing["state"],
        missing["reason"],
        missing["specialist_review_required"],
        missing["specialist_review_completed"],
    ) == ("held", "evidence_missing", True, False)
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
    invalidated = ok(api.get(status, "u-uw2"))
    assert (
        invalidated["state"],
        invalidated["reason"],
        invalidated["specialist_review_required"],
        invalidated["specialist_review_completed"],
    ) == ("held", "source_changed", True, False)
    replacement = ok(api.post(worksheet, {"evidence": evidence}, "u-uw1"))["worksheet_event_id"]
    assert replacement != first
    assert ok(api.post(review, {"judgment": "uncertain"}, "u-uw2"))["state"] == "specialist_review"

    evidence["agricultural"] = "50000.00"
    ok(api.post(worksheet, {"evidence": evidence}, "u-uw1"))
    equality = ok(api.post(review, {"judgment": "supported"}, "u-uw2"))
    assert (
        equality["state"],
        equality["reason"],
        equality["specialist_review_required"],
        equality["specialist_review_completed"],
    ) == ("specialist_review", "exactly_half", True, False)
    evidence["agricultural"] = "40000.00"
    ok(api.post(worksheet, {"evidence": evidence}, "u-uw1"))
    conflict = ok(api.post(review, {"judgment": "supported"}, "u-uw2"))
    assert (
        conflict["state"],
        conflict["reason"],
        conflict["specialist_review_required"],
        conflict["specialist_review_completed"],
    ) == ("held", "conflicting_measures", True, False)
