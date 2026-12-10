"""Staff can record actual copies and finish the exact valuation duty on the application page."""

from tests.api.conftest import Api
from tests.api.test_a12_valuation_completion import APP, APPLICANT, OFFICER, row, source_scope
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems


def test_valuation_completion_uses_existing_page_and_exact_recorded_copies(client, db_path):
    api = Api(client, db_path)
    first, second = source_scope(api, "DL-14b")
    path = f"/applications/{APP}"
    sign_in(client, "u-exam")
    readonly = client.get(path)
    assert readonly.status_code == 200
    assert "Record valuation copy delivery" not in readonly.text
    sign_in(client, OFFICER)
    page = client.get(path)
    assert page.status_code == 200 and screen_problems(page.text) == []
    assert "Record valuation copy delivery" in page.text
    assert "Record completion of valuation copies" not in page.text
    for valuation, version in (("V1", first), ("V2", second)):
        response = client.post(
            f"{path}/valuation-copy-evidence",
            data={
                "version": f"{valuation}/{version}",
                "recipient_party_id": APPLICANT,
                "method": "in_person",
                "delivered_at": "2027-04-02T09:00",
            },
        )
        assert response.status_code == 303, response.text
    ready = client.get(path)
    assert "Record completion of valuation copies" in ready.text and screen_problems(ready.text) == []
    events = api.get(f"{path}/events", OFFICER).json()["items"]
    copies = [event["event_id"] for event in events if event["event_type"] == "appraisal_copy_delivered"]
    duty = row(api, "DL-14b")
    completed = client.post(
        f"{path}/valuation-completion", data={"deadline_id": duty["deadline_id"], "copy_event_id": copies}
    )
    assert completed.status_code == 303, completed.text
    final = row(api, "DL-14b")
    aggregate = next(
        item
        for item in api.get(f"{path}/events", OFFICER).json()["items"]
        if item["event_type"] == "valuation_copies_delivered"
    )
    assert final["status"] == "met" and final["satisfied_by_event_id"] == aggregate["event_id"]
