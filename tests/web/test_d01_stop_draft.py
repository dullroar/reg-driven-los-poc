from tests.api.test_decisions import APP, set_status
from tests.web.conftest import sign_in
from tests.web.screen_text import visible_text


def test_stop_decision_page_shows_office_next_step(client, db_path):
    set_status(db_path, "underwriting")
    sign_in(client, "u-uw1")
    response = client.get(f"/applications/{APP}/decision")
    assert response.status_code == 200
    assert "Ask a Loan Officer to record the originating institution and office." in visible_text(response.text)


def test_stop_approval_post_keeps_structured_office_advice(client, db_path):
    set_status(db_path, "underwriting")
    sign_in(client, "u-uw1")
    response = client.post(f"/applications/{APP}/decision", data={"decision": "approve", "risk_rating": "7"})
    assert response.status_code == 409
    assert "Ask a Loan Officer to record the originating institution and office." in visible_text(response.text)


def test_stop_closing_view_and_post_keep_term_advice(client, db_path):
    set_status(db_path, "closing_prep")
    sign_in(client, "u-closer")
    path = f"/applications/{APP}/closing"
    page = client.get(path)
    assert page.status_code == 200
    message = "Ask the Closer to review the approved and executed terms and their supporting documents."
    assert message in visible_text(page.text)
    response = client.post(f"{path}/consummate", data={"consummation_date": "2027-03-01"})
    assert response.status_code == 409
    assert message in visible_text(response.text)
