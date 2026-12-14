import pytest


@pytest.mark.operation("parameters.history")
def test_parameter_history_exposes_release_status(api, user_with):
    response = api.get("/parameters/prompt_decision_notice_days", user_with("loan_officer"))
    assert response.status_code == 200
    release = response.json()["release"]
    assert release["status"] == "matched"
    assert release["bundle_id"]
    assert release["reads"][0]["local"]["value"] == "30"
