"""The decision screens: gate G-03, the decision, the control message, the notice and the restricted store."""

import json

import pytest

from los.db.connection import connect
from tests.api.test_decisions import APP, PARTY, REQUEST, determine, prepare, set_fact, set_status
from tests.web.conftest import sign_in

UW1, UW2, APPR1, COMP = "u-uw1", "u-uw2", "u-appr1", "u-comp"
PAGE = f"/applications/{APP}/decision"
DENY = {"decision": "deny", "risk_rating": "7", "reason_1": "repayment_capacity"}


def count_decisions(db_path) -> int:
    conn = connect(db_path)
    try:
        return conn.execute("SELECT COUNT(*) FROM credit_decision").fetchone()[0]
    finally:
        conn.close()


def add_compliance_role(db_path, user_id: str) -> None:
    """Give a user a second role. The decision screen admits only the credit analyst and the approver, and the
    notice of action and the request for review need another role (step `t05-screens-decision`)."""
    conn = connect(db_path)
    try:
        conn.execute(
            "UPDATE app_user SET roles = ? WHERE user_id = ?", (json.dumps(["underwriter", "compliance"]), user_id)
        )
    finally:
        conn.close()


@pytest.mark.spec("G-03")
def test_an_underwriter_sees_the_blockers_of_gate_g03(client):
    sign_in(client, UW1)
    page = client.get(PAGE)
    assert page.status_code == 200
    assert "G-03" in page.text and "G03_STATUS" in page.text
    assert "Monitoring information is held apart from the credit file." in page.text


def test_a_loan_officer_may_not_open_the_decision_page(client):
    sign_in(client, "u-officer")
    assert client.get(PAGE).status_code == 403


@pytest.mark.spec("IC-1")
def test_a_decision_with_no_authority_shows_the_message_and_records_nothing(client, db_path):
    set_status(db_path, "underwriting")
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "2000000.00", "applicant_stated")
    sign_in(client, UW1)
    refused = client.post(PAGE, data=DENY)
    assert refused.status_code == 403
    assert 'role="alert"' in refused.text
    assert "Compensating control" in refused.text
    assert "Traceback" not in refused.text
    assert count_decisions(db_path) == 0


def test_a_denial_is_recorded_and_the_notice_goes_out(client, db_path):
    set_status(db_path, "underwriting")
    prepare(db_path)
    sign_in(client, UW1)
    recorded = client.post(PAGE, data=DENY)
    assert recorded.status_code == 303
    page = client.get(PAGE)
    assert "Repayment capacity" in page.text
    decision_id = page.text.split('name="decision_id" value="')[1].split('"')[0]
    assert "G04" in page.text  # the notice is blocked until a second user confirms the reasons
    add_compliance_role(db_path, UW1)  # a credit analyst alone does not send the notice
    blocked = client.post(f"{PAGE}/send-notice", data={"decision_id": decision_id, "method": "us_mail"})
    assert blocked.status_code == 409
    sign_in(client, UW2)
    assert client.post(f"{PAGE}/confirm-reasons", data={"decision_id": decision_id}).status_code == 303
    add_compliance_role(db_path, UW2)
    sent = client.post(f"{PAGE}/send-notice", data={"decision_id": decision_id, "method": "us_mail"})
    assert sent.status_code == 303
    received = client.post(f"{PAGE}/notice-receipt", data={"received_on": "2027-03-02"})
    assert received.status_code == 303
    assert client.get(PAGE).status_code == 200


def test_a_request_for_review_says_timely_or_out_of_time(client, db_path):
    set_status(db_path, "denied")
    add_compliance_role(db_path, UW1)
    sign_in(client, UW1)
    late = client.post(f"/applications/{APP}/review/request", data={"received_on": "2027-03-01"})
    assert late.status_code in (303, 409)
    assert client.get(PAGE).status_code == 200


@pytest.mark.spec("MI-1")
def test_the_decision_page_holds_no_value_of_the_restricted_store(client, db_path):
    determine(db_path, "AR-07", "applies", subject=REQUEST, monitoring_information_required=True)
    determine(db_path, "AR-08", "excluded", subject=REQUEST, collect_demographics=False)
    recorded = client.post(
        f"/api/v1/applications/{APP}/monitoring",
        content=json.dumps({"party_id": PARTY, "values": {"sex": "female", "marital_status": "married"}}),
        headers={"X-LOS-User": COMP},
    )
    assert recorded.status_code == 200, recorded.text
    set_status(db_path, "underwriting")
    sign_in(client, UW1)
    assert client.post(PAGE, data=DENY).status_code == 303
    text = client.get(PAGE).text
    assert "held apart from the credit file" in text
    assert "female" not in text and "married" not in text
