"""The parameter, delegation and daily job operations over HTTP, with no screen."""

import pytest

from los.db.connection import connect

PARAMETER = "prompt_decision_notice_days"
ADMIN2 = "u-admin2"


def add_second_admin(api):
    conn = connect(api.db)
    try:
        conn.execute(
            "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, 'Second Admin', '[\"administrator\"]')",
            (ADMIN2,),
        )
        conn.commit()
    finally:
        conn.close()


def value_in_force(api, user, name=PARAMETER):
    items = api.get("/parameters", user).json()["items"]
    return next(item for item in items if item["parameter"] == name)


@pytest.mark.operation("parameters.list", "parameters.history")
def test_list_and_history_show_the_version(api, user_with):
    officer = user_with("loan_officer")
    item = value_in_force(api, officer)
    assert item["value"] == "30"
    assert item["pending"] == []
    assert item["decision"] == "OI-03a"
    history = api.get(f"/parameters/{PARAMETER}", officer)
    assert history.status_code == 200
    assert history.json()["versions"][0]["effective_from"] == "2026-01-01"
    assert api.get("/parameters/no_such_parameter", officer).status_code == 404


@pytest.mark.operation("parameters.propose", "parameters.approve", "parameters.list", "parameters.history", "clock.set")
def test_two_administrators_change_a_parameter_on_its_date(api, user_with):
    admin = user_with("administrator")
    add_second_admin(api)
    body = {"new_value": "45", "effective_from": "2027-04-01", "source": "Board decision 7"}
    proposed = api.post(f"/parameters/{PARAMETER}/changes", body, admin)
    assert proposed.status_code == 200, proposed.text
    change_id = proposed.json()["change_id"]
    assert value_in_force(api, admin)["pending"][0]["change_id"] == change_id

    approved = api.post(f"/parameter-changes/{change_id}/approve", {}, ADMIN2)
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"
    assert value_in_force(api, admin)["value"] == "30"
    assert value_in_force(api, admin)["pending"] == []

    assert api.post("/clock", {"now": "2027-04-02T09:00:00-05:00"}, admin).status_code == 200
    assert value_in_force(api, admin)["value"] == "45"
    versions = api.get(f"/parameters/{PARAMETER}", admin).json()
    assert [v["value"] for v in versions["versions"]] == ["30", "45"]
    assert versions["changes"][0]["status"] == "approved"
    assert versions["changes"][0]["source"] == "Board decision 7"
    assert versions["versions"][-1]["source"] == "Board decision 7"


@pytest.mark.operation("parameters.propose", "parameters.approve")
def test_one_user_can_not_approve_the_own_change(api, user_with):
    admin = user_with("administrator")
    body = {"new_value": "45", "effective_from": "2027-04-01", "source": "Board decision 7"}
    proposed = api.post(f"/parameters/{PARAMETER}/changes", body, admin)
    change_id = proposed.json()["change_id"]
    response = api.post(f"/parameter-changes/{change_id}/approve", {}, admin)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "control"
    assert api.post("/parameter-changes/no-such-change/approve", {}, admin).status_code == 404


@pytest.mark.operation("parameters.propose")
def test_propose_refusals(api, user_with):
    officer = user_with("loan_officer")
    body = {"new_value": "45", "effective_from": "2027-04-01", "source": "Board decision 7"}
    refused = api.post(f"/parameters/{PARAMETER}/changes", body, officer)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "role"
    admin = user_with("administrator")
    missing = {"new_value": "45", "effective_from": "2027-04-01"}
    assert api.post(f"/parameters/{PARAMETER}/changes", missing, admin).status_code in (400, 422)
    assert api.post(f"/parameters/{PARAMETER}/changes", {**body, "source": " "}, admin).status_code in (400, 422)
    bad = api.post(f"/parameters/{PARAMETER}/changes", {**body, "new_value": "many"}, admin)
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "invalid_fact"
    assert api.post("/parameters/no_such_parameter/changes", body, admin).status_code == 404


@pytest.mark.operation("parameters.delegations")
def test_delegations_list_money_as_text(api, user_with):
    response = api.get("/delegations", user_with("loan_officer"))
    assert response.status_code == 200
    items = {item["delegation_id"]: item for item in response.json()["items"]}
    assert items["DEL-LO"]["max_exposure"] == "250000.00"
    assert items["DEL-AP1"]["can_approve_exceptions"] is True


@pytest.mark.operation("jobs.run_daily")
def test_run_daily_returns_a_summary_and_a_loan_officer_is_refused(api, user_with):
    response = api.post("/jobs/daily", {"today": "2027-03-02"}, user_with("administrator"))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["today"] == "2027-03-02"
    assert body["missed_legal"] + body["missed_warnings"] == body["missed"]
    assert {"missed", "closed_incomplete", "counteroffers_expired", "escalations"} <= set(body)
    refused = api.post("/jobs/daily", {}, user_with("loan_officer"))
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "role"
