"""The decision screens: gate G-03, the decision, the control message, the notice and the restricted store."""

import json

import pytest

import los.workflow.decision  # noqa: F401 - registers delegation reference loading
from los.db.connection import connect
from tests.api.conftest import Api
from tests.api.test_decisions import APP, PARTY, REQUEST, TERMS, determine, prepare, set_fact, set_status
from tests.api.test_scorecard import ready_for_offer
from tests.api.test_t12_atr import record_atr_for_offer
from tests.organization_support import assign_office_api
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems, visible_text

UW1, UW2, COMP, OFFICER, APPR1 = "u-uw1", "u-uw2", "u-comp", "u-officer", "u-appr1"
PAGE = f"/applications/{APP}/decision"
DENY = {"decision": "deny", "risk_rating": "7", "reason_1": "repayment_capacity"}
ACT = "Decide as the scorecard recommends"
NOT_A_DECISION = "The recommendation is not a decision. A user with delegated authority decides."


def pull(client, db_path, tax_id: str) -> None:
    """Give the applicant a tax ID that chooses the score, and get the report."""
    set_fact(db_path, "party", PARTY, "tax_id", tax_id, "applicant_stated")
    pulled = client.post(
        f"/api/v1/parties/{PARTY}/credit-reports/pull",
        json={"permissible_purpose": "credit_transaction", "application_id": APP},
        headers={"X-LOS-User": OFFICER},
    )
    assert pulled.status_code == 200, pulled.text


def decision_of(client) -> dict:
    return client.get(f"/api/v1/applications/{APP}/decision", headers={"X-LOS-User": APPR1}).json()


def count_decisions(db_path) -> int:
    conn = connect(db_path)
    try:
        return conn.execute("SELECT COUNT(*) FROM credit_decision").fetchone()[0]
    finally:
        conn.close()


@pytest.mark.spec("G-03")
def test_an_underwriter_sees_the_blockers_of_gate_g03(client):
    sign_in(client, UW1)
    page = client.get(PAGE)
    assert page.status_code == 200
    assert "Check before the decision" in page.text and "/trace/G-03" in page.text
    assert "G03_STATUS" not in page.text
    assert "Monitoring information is held apart from the credit decision." in page.text


def test_a_closer_may_not_open_the_decision_page(client):
    sign_in(client, "u-closer")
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
    assert "Repayment capacity" in client.get(PAGE).text
    sign_in(client, UW2)  # the decider gets no form for the confirmation
    page = client.get(PAGE)
    decision_id = page.text.split('name="decision_id" value="')[1].split('"')[0]
    assert "No reviewer confirmed the reasons" in page.text  # the notice waits for a second user
    sign_in(client, COMP)  # a credit analyst does not send the notice
    blocked = client.post(f"{PAGE}/send-notice", data={"decision_id": decision_id, "method": "us_mail"})
    assert blocked.status_code == 409
    sign_in(client, UW2)
    assert client.post(f"{PAGE}/confirm-reasons", data={"decision_id": decision_id}).status_code == 303
    sign_in(client, OFFICER)
    sent = client.post(f"{PAGE}/send-notice", data={"decision_id": decision_id, "method": "us_mail"})
    assert sent.status_code == 303
    received = client.post(f"{PAGE}/notice-receipt", data={"received_on": "2027-03-02"})
    assert received.status_code == 303
    assert client.get(PAGE).status_code == 200


def test_a_request_for_review_says_timely_or_out_of_time(client, db_path):
    set_status(db_path, "denied")
    sign_in(client, OFFICER)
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
    assert "held apart from the credit decision" in text
    assert "female" not in text and "married" not in text


@pytest.mark.spec("023", "173")
def test_a_scored_denial_on_the_screen(client, db_path):
    pull(client, db_path, "000-00-0640")
    set_status(db_path, "underwriting")
    sign_in(client, UW1)
    page = client.get(PAGE).text
    text = visible_text(page)
    assert NOT_A_DECISION in text and ACT in text
    assert "Recommendation\nDecline" in text
    assert "Lowest score\n640 (range 300 to 850)" in text
    assert "Largest amount that is scored\n250,000.00 USD" in text
    assert "A payment was late in the last twelve months" in text
    recorded = client.post(f"{PAGE}/scored", data={"decision": "deny", "risk_rating": "7"})
    assert recorded.status_code == 303, recorded.text
    found = decision_of(client)
    assert (found["decision"], found["decision_basis"]) == ("deny", "scored")
    assert found["reasons"][0]["code"] == "recent_delinquency"
    after = visible_text(client.get(PAGE).text)
    assert "Decision basis\nScored decision" in after
    assert ACT not in after


@pytest.mark.spec("IC-1")
def test_a_scored_approval_on_the_screen(client, db_path):
    pull(client, db_path, "000-00-0750")
    set_status(db_path, "underwriting")
    assign_office_api(Api(client, db_path), APP)
    record_atr_for_offer(Api(client, db_path), TERMS)
    ready_for_offer(db_path)
    sign_in(client, APPR1)
    text = visible_text(client.get(PAGE).text)
    assert "Recommendation\nApprove" in text and ACT in text
    data = {"decision": "approve", "risk_rating": "4", **{f"{REQUEST}__{key}": value for key, value in TERMS.items()}}
    recorded = client.post(f"{PAGE}/scored", data=data)
    assert recorded.status_code == 303, recorded.text
    found = decision_of(client)
    assert (found["decision"], found["decision_basis"]) == ("approve", "scored")
    after = visible_text(client.get(PAGE).text)
    assert "Decision basis\nScored decision" in after
    assert "The decision is a scored decision. It has no credit narrative." in after


@pytest.mark.parametrize(
    ("tax_id", "words"), [("000-00-0700", "Recommendation\nSend to a Credit Analyst"), (None, "Not scored")]
)
def test_the_scorecard_gives_no_act_when_it_recommends_no_decision(client, db_path, tax_id, words):
    if tax_id:
        pull(client, db_path, tax_id)
    set_status(db_path, "underwriting")
    sign_in(client, UW1)
    text = visible_text(client.get(PAGE).text)
    assert words in text and ACT not in text
    if not tax_id:
        assert "A borrower has no credit score of the scorecard model." in text
        assert "Lowest score\nNot recorded" in text


def test_the_scored_act_is_only_for_a_role_that_records_a_decision(client, db_path):
    pull(client, db_path, "000-00-0640")
    set_status(db_path, "underwriting")
    for user in (OFFICER, COMP, "u-exam"):
        sign_in(client, user)
        text = visible_text(client.get(PAGE).text)
        assert "Recommendation\nDecline" in text and ACT not in text, user
    sign_in(client, "u-csr")
    text = visible_text(client.get(PAGE).text)
    assert "Only these roles can read the scorecard" in text and ACT not in text


def test_a_refused_scored_decision_says_why(client, db_path):
    pull(client, db_path, "000-00-0700")
    set_status(db_path, "underwriting")
    sign_in(client, UW1)
    refused = client.post(f"{PAGE}/scored", data={"decision": "deny", "risk_rating": "7"})
    assert refused.status_code == 422, refused.text
    assert "can not be scored" in visible_text(refused.text)
    assert count_decisions(db_path) == 0


@pytest.mark.spec("042")
def test_the_credit_narrative_on_the_screen(client, db_path):
    set_status(db_path, "underwriting")
    sign_in(client, UW1)
    assert "No credit narrative is on record." in visible_text(client.get(PAGE).text)
    empty = client.post(f"/applications/{APP}/underwriting/narrative", data={"credit_narrative": " "})
    assert empty.status_code == 422
    narrative = "The cash flow supports the loan."
    written = client.post(f"/applications/{APP}/underwriting/narrative", data={"credit_narrative": narrative})
    assert written.status_code == 303, written.text
    assert narrative in visible_text(client.get(PAGE).text)
    sign_in(client, APPR1)
    page = client.get(PAGE).text
    assert narrative in visible_text(page) and 'name="credit_narrative"' not in page
    sign_in(client, OFFICER)
    assert "Only these roles can read the credit narrative" in visible_text(client.get(PAGE).text)
    sign_in(client, UW1)
    assert client.post(PAGE, data=DENY).status_code == 303
    page = client.get(PAGE).text
    assert "Decision basis\nDecision by a person" in visible_text(page)
    assert narrative in visible_text(page) and 'name="credit_narrative"' not in page


@pytest.mark.spec("042")
def test_a_judgmental_decision_with_no_narrative_says_so(client, db_path):
    set_status(db_path, "underwriting")
    sign_in(client, UW1)
    assert client.post(PAGE, data=DENY).status_code == 303
    assert "No credit narrative is on record." in visible_text(client.get(PAGE).text)


def test_review_completion_screen_records_specific_reasons_request(client, db_path):
    from tests.api.test_a12_review_completion import clock_at, last_event

    set_status(db_path, "underwriting")
    prepare(db_path)
    sign_in(client, UW1)
    assert client.post(PAGE, data=DENY).status_code == 303
    sign_in(client, UW2)
    decision_id = client.get(PAGE).text.split('name="decision_id" value="')[1].split('"')[0]
    assert client.post(f"{PAGE}/confirm-reasons", data={"decision_id": decision_id}).status_code == 303
    sign_in(client, OFFICER)
    assert client.post(f"{PAGE}/send-notice", data={"decision_id": decision_id, "method": "us_mail"}).status_code == 303
    notice_id = last_event(db_path, "EV-11")
    clock_at(db_path, "2027-03-02")
    sign_in(client, OFFICER)
    page = client.get(PAGE)
    assert page.status_code == 200
    assert "Record request for reasons" in page.text
    assert screen_problems(page.text) == []
    response = client.post(
        f"/applications/{APP}/review/reasons-requested",
        data={
            "notice_event_id": str(notice_id),
            "party_id": PARTY,
            "requested_on": "2027-03-02",
            "evidence_reference": "request-1",
        },
    )
    assert response.status_code == 303, response.text
    assert last_event(db_path, "statement_of_reasons_requested")
    page = client.get(PAGE)
    assert "Record delivery of reasons" in page.text
    assert client.post(f"{PAGE}/notice-receipt", data={"received_on": "2027-03-02"}).status_code == 303
    assert client.post(f"/applications/{APP}/review/request", data={"received_on": "2027-03-02"}).status_code == 303
    page = client.get(PAGE)
    assert "Record receipt of list" not in page.text and "Record written contract" not in page.text
    assert client.post(f"/applications/{APP}/review/evaluation").status_code == 303
    sent = client.post(f"/applications/{APP}/review/evaluation/list-sent", data={"evaluators": "A\nB\nC"})
    assert sent.status_code == 303
    list_id = last_event(db_path, "evaluator_list_provided")
    page = client.get(PAGE)
    assert "Record receipt of list" in page.text and "Record written contract" not in page.text
    assert screen_problems(page.text) == []
    received = client.post(
        f"/applications/{APP}/review/list-received",
        data={
            "list_event_id": str(list_id),
            "party_id": PARTY,
            "received_on": "2027-03-02",
            "evidence_reference": "receipt",
        },
    )
    assert received.status_code == 303, received.text
    page = client.get(PAGE)
    assert "Record receipt of list" not in page.text and "Record written contract" in page.text
    assert screen_problems(page.text) == []
    # Browser middleware uses session authorization, so inspect the exact row directly.
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT deadline_id FROM deadline WHERE application_id = ? AND deadline_rule_id = 'DL-23'", (APP,)
        ).fetchone()
        deadline_id = row["deadline_id"]
    finally:
        conn.close()
    contract = client.post(
        f"/applications/{APP}/review/contract-entered",
        data={
            "deadline_id": str(deadline_id),
            "evaluator": "B",
            "entered_on": "2027-03-02",
            "contract_reference": "written contract",
            "lender_standards_attested": "yes",
        },
    )
    assert contract.status_code == 303, contract.text
    page = client.get(PAGE)
    assert "Record written contract" not in page.text
    assert screen_problems(page.text) == []
