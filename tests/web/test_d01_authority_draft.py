"""Authority wording follows the actual actor's qualifying delegation."""

from tests.api.test_decisions import REQUEST, set_fact, set_status
from tests.web.conftest import sign_in
from tests.web.screen_text import visible_text
from tests.web.test_decision import DENY, PAGE, UW1, count_decisions


def test_authority_exposure_stop_shows_limit_and_available_role(client, db_path):
    set_status(db_path, "underwriting")
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "2000000.00", "applicant_stated")
    sign_in(client, UW1)
    response = client.post(PAGE, data=DENY)
    text = visible_text(response.text)
    assert response.status_code == 403
    assert "2,000,000.00" in text
    assert "1,000,000.00" in text
    assert "Ask an approver with suitable delegated authority" in text
    assert count_decisions(db_path) == 0


def test_authority_stop_without_qualifying_rating_has_no_invented_limit_or_role(client, db_path):
    set_status(db_path, "underwriting")
    sign_in(client, UW1)
    response = client.post(PAGE, data={**DENY, "risk_rating": "9"})
    text = visible_text(response.text)
    assert response.status_code == 403
    assert "1,000,000.00" not in text
    assert "Ask an approver with suitable delegated authority" not in text
    assert count_decisions(db_path) == 0


def test_authority_approval_stop_uses_actual_offered_amount(client, db_path):
    from tests.api.conftest import Api
    from tests.api.test_decisions import APP, TERMS
    from tests.api.test_scorecard import ready_for_offer
    from tests.api.test_t12_atr import record_atr_for_offer
    from tests.organization_support import assign_office_api

    set_status(db_path, "underwriting")
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "300000.00", "applicant_stated")
    assign_office_api(Api(client, db_path), APP)
    sign_in(client, UW1)
    terms = {**TERMS, "amount": "2000000.00"}
    record_atr_for_offer(Api(client, db_path), terms)
    ready_for_offer(db_path)
    response = client.post(
        PAGE,
        data={
            "decision": "approve",
            "risk_rating": "7",
            **{f"{REQUEST}__{key}": value for key, value in terms.items()},
        },
    )
    text = visible_text(response.text)
    assert response.status_code == 403, text
    assert "exposure 2,000,000.00 USD" in text
    assert "exposure 300,000.00 USD" not in text
    assert "highest applicable exposure limit is 1,000,000.00 USD" in text
    assert count_decisions(db_path) == 0
