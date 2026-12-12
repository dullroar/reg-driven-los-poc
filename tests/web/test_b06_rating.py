"""The decision screen labels its nominal class without claiming an actual class."""

import los.workflow.decision  # noqa: F401
from tests.api.test_decisions import APP, set_status
from tests.web.conftest import sign_in
from tests.web.screen_text import visible_text


def test_rating_decision_shows_nominal_class_with_limit(client, db_path):
    set_status(db_path, "underwriting")
    sign_in(client, "u-uw1")
    page = f"/applications/{APP}/decision"
    response = client.post(page, data={"decision": "deny", "risk_rating": "7", "reason_1": "repayment_capacity"})
    assert response.status_code == 303, response.text
    text = visible_text(client.get(page).text)
    assert "Nominal class (current demo map)\nAcceptable" in text
    assert "Nominal class is not the assessed exposure classification" in text
