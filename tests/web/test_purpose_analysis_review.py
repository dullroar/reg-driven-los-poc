"""Purpose review is completed through a named authenticated screen action."""

import los.workflow.events  # noqa: F401 - register the event types
from tests.api.conftest import Api
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems


def test_purpose_review_task_opens_form_and_named_confirmation(client, db_path):
    api = Api(client, db_path)
    app, request = "s01-app-1", "s01-cr-1"
    initial = api.post(
        f"/credit-requests/{request}/purpose-analysis",
        {"conclusion": "consumer", "reasons": "The applicant will use the home as a residence."},
        "u-officer",
    )
    assert initial.status_code == 200, initial.text
    changed = api.post(
        "/entities/purpose_allocation/s01-pa-1/facts",
        {"values": {"amount": "240000.00"}, "source": "applicant_stated", "change_reason": "Amount revised."},
        "u-officer",
    )
    assert changed.status_code == 200, changed.text
    sign_in(client, "u-uw1")
    home = client.get("/")
    assert home.status_code == 200 and screen_problems(home.text) == []
    assert f'href="/applications/{app}/tasks">Review the purpose analysis</a>' in home.text
    assert "AR-01:s01-cr-1" not in home.text
    tasks = client.get(f"/applications/{app}/tasks")
    assert tasks.status_code == 200 and screen_problems(tasks.text) == []
    open_tasks = api.get(f"/applications/{app}/tasks", "u-officer").json()["items"]
    review = next(item for item in open_tasks if item["kind"] == "review_purpose_analysis")
    assert f"/tasks/{review['task_id']}/close" not in tasks.text
    link = f"/applications/{app}/credit-requests/{request}/purpose-analysis"
    assert f'href="{link}"' in tasks.text
    page = client.get(link)
    assert page.status_code == 200 and screen_problems(page.text) == []
    assert "Previous analysis" in page.text and "Confirm the previous analysis" in page.text
    sign_in(client, "u-exam")
    assert "Confirm the previous analysis" not in client.get(link).text
    assert client.post(link, data={"action": "confirm"}).status_code == 403
    sign_in(client, "u-uw1")
    result = client.post(link, data={"action": "confirm"})
    assert result.status_code == 303, result.text
    history = api.get(f"/entities/credit_request/{request}/facts/primary_purpose_analysis/history", "u-officer").json()
    assert len(history["items"]) == 2
    assert history["items"][-1]["value"]["analyst_user_id"] == "u-uw1"
    assert link not in client.get(f"/applications/{app}/tasks").text


def test_purpose_review_rejects_cross_application_url(client, db_path):
    api = Api(client, db_path)
    created = api.post("/applications", {"channel": "in_person"}, "u-officer")
    assert created.status_code == 200, created.text
    sign_in(client, "u-officer")
    url = f"/applications/{created.json()['application_id']}/credit-requests/s01-cr-1/purpose-analysis"
    assert client.get(url).status_code == 404
    assert client.post(url, data={"conclusion": "consumer", "reasons": "Review."}).status_code == 404
