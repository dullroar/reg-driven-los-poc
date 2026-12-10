import pytest

from tests.api.test_respa_counseling import APP, BASE, OFFICER, coverage, document, duty, trigger


@pytest.mark.operation("respa.record_heloc_anchor")
def test_respa_heloc_anchor_scoped_documented_and_examiner_read_only(api):
    coverage(api)
    prior = trigger(api)
    url = f"{BASE}/respa-counseling-heloc-anchors"
    body = {
        "counseling_trigger_event_id": prior,
        "channel": "direct",
        "application_provided_at": "2027-02-22T09:00:00-06:00",
        "election_document_id": document(api, "Fictional election"),
        "application_document_id": document(api, "Fictional application"),
        "eligibility_document_id": document(api, "Fictional eligibility"),
    }
    result = api.post(url, body, OFFICER)
    assert result.status_code == 200, result.text
    assert result.json()["status"] == "review"
    assert api.post(url, body, "u-exam").status_code == 403
    assert (
        api.post(
            f"/applications/{APP}/credit-requests/s02-cr-operating/respa-counseling-heloc-anchors", body, OFFICER
        ).status_code
        == 404
    )
    assert duty(api)["status"] != "met"
    bad = dict(body, application_document_id="missing")
    assert api.post(url, bad, OFFICER).status_code == 422


def test_respa_heloc_anchor_delayed_and_direct_are_distinct_attestations(api):
    coverage(api)
    prior = trigger(api)
    url = f"{BASE}/respa-counseling-heloc-anchors"
    docs = {
        "election_document_id": document(api, "Fictional election"),
        "application_document_id": document(api, "Fictional application"),
        "eligibility_document_id": document(api, "Fictional eligibility"),
    }
    direct = {
        "counseling_trigger_event_id": prior,
        "channel": "mailed_to_consumer",
        "application_provided_at": "2027-02-22T09:00:00-06:00",
        **docs,
    }
    delayed = {
        "counseling_trigger_event_id": prior,
        "channel": "telephone",
        "application_received_at": "2027-02-22T09:30:00-06:00",
        **docs,
    }
    first = api.post(url, direct, OFFICER)
    second = api.post(url, delayed, OFFICER)
    assert first.status_code == second.status_code == 200
    assert first.json()["event_id"] != second.json()["event_id"]
    assert api.post(url, direct, OFFICER).json()["event_id"] == first.json()["event_id"]
    assert duty(api)["status"] != "met"
    assert api.post(url, dict(delayed, channel="mail"), OFFICER).status_code == 422
