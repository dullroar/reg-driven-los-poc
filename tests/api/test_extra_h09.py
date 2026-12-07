"""The operation that records a condition before an act, over HTTP with no screen."""

import pytest

APP = "s01-app-1"
OFFICER = "u-officer"


@pytest.mark.operation("deadlines.record_condition")
def test_a_condition_is_recorded_as_an_event(api):
    path = f"/applications/{APP}/conditions"
    response = api.post(path, {"condition": "lending_limit_checked", "note": "Checked against the limit."}, OFFICER)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["condition"] == "lending_limit_checked"
    assert data["application_id"] == APP
    events = api.get(f"/applications/{APP}/events", OFFICER).json()["items"]
    found = [event for event in events if event["event_type"] == "lending_limit_checked"]
    assert [event["event_id"] for event in found] == [data["event_id"]]
    assert found[0]["recorded_by"] == OFFICER
    assert found[0]["payload"] == {"note": "Checked against the limit."}
    states = {
        c["deadline_rule_id"]: c["state"]
        for c in api.get(f"/applications/{APP}/deadlines", OFFICER).json()["conditions"]
    }
    assert states["DL-34"] == "met"


@pytest.mark.operation("deadlines.record_condition")
@pytest.mark.spec("DL-34")
def test_record_condition_refusals(api):
    path = f"/applications/{APP}/conditions"
    assert api.post(path, {"condition": "lending_limit_checked", "note": "  "}, OFFICER).status_code == 400
    assert api.post(path, {"condition": "lending_limit_checked", "note": "Checked."}, "u-frel").status_code == 403
    unknown = api.post(path, {"condition": "EV-16"}, OFFICER)
    assert unknown.status_code == 400
    assert unknown.json()["error"]["code"] == "bad_request"
    # The waiver of the waiting period has its own control (DL-R3). This operation does not record it.
    waiver = api.post(path, {"condition": "waiting_period_waived"}, OFFICER)
    assert waiver.status_code == 400
    assert (
        api.post("/applications/nothing/conditions", {"condition": "lending_limit_checked"}, OFFICER).status_code == 404
    )
    assert api.post(path, {"condition": "lending_limit_checked"}).status_code == 401


@pytest.mark.spec("DL-26")
@pytest.mark.operation("deadlines.record_condition")
def test_condition_records_the_evidence_document(api):
    path = f"/applications/{APP}/conditions"
    body = {"condition": "flood_determination_completed", "evidence_document_id": "missing"}
    assert api.post(path, body, OFFICER).status_code == 404
    doc = api.post("/documents", {"document_type": "flood_determination_form", "source": "provider"}, OFFICER)
    body["evidence_document_id"] = doc.json()["document_id"]
    event_id = api.post(path, body, OFFICER).json()["event_id"]
    events = api.get(f"/applications/{APP}/events", OFFICER).json()["items"]
    assert next(e for e in events if e["event_id"] == event_id)["evidence_document_ids"] == [
        body["evidence_document_id"]
    ]
