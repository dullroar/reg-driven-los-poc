"""The role request is next to the open office stop and respects the operation."""

from tests.api.test_decisions import APP, set_status
from tests.web.conftest import sign_in


def test_task_request_office_screen_is_hidden_from_examiner(client, db_path, user_with):
    set_status(db_path, "underwriting")
    sign_in(client, user_with("underwriter"))
    page = client.get(f"/applications/{APP}/decision")
    assert "Ask a Loan Officer to record the office" in page.text
    result = client.post(f"/applications/{APP}/decision/request-office", follow_redirects=False)
    assert result.status_code == 303
    from los.operations import call_operation, open_session

    with open_session(db_path) as rt:
        items = call_operation(rt, "u-uw1", "tasks.list", path={"application_id": APP}).data["items"]
    task = next(item["task_id"] for item in items if item["kind"] == "role_request")
    sign_in(client, user_with("compliance"))
    task_page = client.get(f"/applications/{APP}/tasks")
    assert f"/tasks/{task}/close" not in task_page.text
    sign_in(client, user_with("loan_officer"))
    home = client.get("/")
    assert home.status_code == 200, home.text
    assert "Requested by" in home.text
    assert "Ask a Loan Officer" in home.text
    with open_session(db_path) as rt:
        items = call_operation(rt, user_with("loan_officer"), "tasks.list", path={"application_id": APP}).data["items"]
    task = next(item["task_id"] for item in items if item["kind"] == "role_request")
    wrong = client.post(f"/applications/not-this-application/tasks/{task}/close", follow_redirects=False)
    assert wrong.status_code == 404
    with open_session(db_path) as rt:
        items = call_operation(rt, user_with("loan_officer"), "tasks.list", path={"application_id": APP}).data["items"]
    assert any(item["task_id"] == task and item["status"] == "open" for item in items)
    sign_in(client, user_with("examiner"))
    page = client.get(f"/applications/{APP}/decision")
    assert "Ask a Loan Officer to record the office</button>" not in page.text
    assert client.post(f"/applications/{APP}/decision/request-office").status_code == 403


def test_task_purpose_review_screen_asks_officer_for_current_analysis(client, db_path, user_with):
    from los.operations import call_operation, open_session

    with open_session(db_path) as rt:
        assert call_operation(
            rt,
            "u-officer",
            "purpose_analysis.record",
            path={"credit_request_id": "s01-cr-1"},
            body={"conclusion": "consumer", "reasons": "The proceeds buy the residence."},
        ).ok
        assert call_operation(
            rt,
            "u-officer",
            "facts.record",
            path={"entity": "purpose_allocation", "entity_id": "s01-pa-1"},
            body={"values": {"amount": "240000.00"}, "source": "staff_observed", "change_reason": "Revised amount"},
        ).ok
    sign_in(client, user_with("underwriter"))
    page = client.get(f"/applications/{APP}/tasks")
    assert page.status_code == 200, page.text
    assert "Review the purpose analysis" in page.text
    assert "Ask a Loan Officer to review" in page.text
    with open_session(db_path) as rt:
        items = call_operation(rt, "u-uw1", "tasks.list", path={"application_id": APP}).data["items"]
    original = next(item["task_id"] for item in items if item["kind"] == "review_purpose_analysis")
    response = client.post(f"/applications/{APP}/tasks/{original}/request-purpose-review", follow_redirects=False)
    assert response.status_code == 303
    sign_in(client, user_with("loan_officer"))
    home = client.get("/")
    assert home.status_code == 200, home.text
    assert f"/applications/{APP}/credit-requests/s01-cr-1/purpose-analysis" in home.text
    assert "Ulysses Underhill" in home.text


def test_task_current_indeterminate_links_to_its_own_missing_facts(client, db_path, user_with):
    from los.operations import call_operation, open_session

    with open_session(db_path) as rt:
        assert call_operation(rt, "u-officer", "determinations.run", path={"application_id": APP}, body={}).ok
        tasks = call_operation(rt, "u-officer", "tasks.list", path={"application_id": APP}).data["items"]
        assert any(item["kind"] == "resolve_determination" for item in tasks)
    sign_in(client, user_with("loan_officer"))
    page = client.get(f"/applications/{APP}/tasks")
    assert page.status_code == 200, page.text
    assert "Review the missing facts and determination" in page.text
