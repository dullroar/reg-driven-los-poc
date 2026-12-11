"""Real browser gate refusals retain operation-backed next steps."""

import los.workflow.decision  # noqa: F401 - install delegation reference loader
from tests.api.conftest import Api
from tests.api.test_decisions import APP, PARTY, deny, set_status
from tests.api.test_notices_fees import prepare
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems, visible_text


def test_stop_fee_names_responsible_review(client, db_path):
    prepare(Api(client, db_path))
    sign_in(client, "u-officer")
    response = client.post(
        f"/applications/{APP}/fees", data={"credit_request_id": "s01-cr-1", "fee_type": "appraisal", "amount": "450.00"}
    )
    assert response.status_code == 409
    assert "A gate stops this act." in response.text
    assert "Ask a Loan Officer to review" in response.text
    assert screen_problems(response.text) == [], visible_text(response.text)


def test_stop_verification_names_responsible_review(client, db_path):
    from tests.api.test_reports import determine

    determine(Api(client, db_path), "AR-04", "covered")
    sign_in(client, "u-officer")
    response = client.post(
        f"/applications/{APP}/verification-requests",
        data={"credit_request_id": "s01-cr-1", "document_type": "tax_return"},
    )
    assert response.status_code == 409
    assert "Ask a Loan Officer to review the Loan Estimate delivery evidence." in response.text
    assert screen_problems(response.text) == []


def test_stop_notice_names_responsible_review(client, db_path):
    set_status(db_path, "underwriting")
    api = Api(client, db_path)
    assert deny(api).status_code == 200
    sign_in(client, "u-comp")
    response = client.post(
        f"/applications/{APP}/notices/N-01/send", data={"recipient_party_id": PARTY, "method": "us_mail"}
    )
    assert response.status_code == 409
    assert "Ask a Compliance Specialist to review this gate." in response.text
    assert screen_problems(response.text) == [], visible_text(response.text)


def test_stop_hmda_names_responsible_review(client, db_path):
    api = Api(client, db_path)
    assert api.post(f"/applications/{APP}/withdraw", {}, "u-officer").status_code == 200
    sign_in(client, "u-comp")
    response = client.post("/reports/hmda/2027Q1/lock")
    assert response.status_code == 409
    assert "A gate stops this act." in response.text
    assert "Ask a Compliance Specialist to review the register quarter" in response.text
    assert screen_problems(response.text) == []
