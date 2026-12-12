"""Draft A12 review completion API tests; operation bodies are proposed contracts."""

import pytest

from los.db.connection import connect
from tests.api.test_decisions import APP, OFFICER, PARTY, notice_sent
from tests.api.test_reviews import LIST, REVIEW, under_review


def clock_at(db_path, day):
    conn = connect(db_path)
    try:
        conn.execute("UPDATE app_setting SET value = ? WHERE key = 'demo_now'", (f"{day}T12:00:00-06:00",))
    finally:
        conn.close()


def last_event(db_path, event_type):
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT event_id FROM event WHERE application_id = ? AND event_type = ? ORDER BY event_id DESC LIMIT 1",
            (APP, event_type),
        ).fetchone()
        assert row is not None, event_type
        return row["event_id"]
    finally:
        conn.close()


def legal(api, rule_id):
    response = api.get(f"/applications/{APP}/deadlines", OFFICER)
    assert response.status_code == 200, response.text
    return [row for row in response.json()["legal"] if row["deadline_rule_id"] == rule_id]


@pytest.mark.operation("reviews.reasons_requested", "reviews.reasons_delivered")
@pytest.mark.spec("DL-11")
@pytest.mark.parametrize("delivered_on, expected", [("2027-04-01", "met"), ("2027-04-02", "missed")])
@pytest.mark.spec("AT-38")
def test_reasons_completion_matches_request_and_preserves_due_date(api, db_path, delivered_on, expected):
    notice_sent(api, db_path)
    notice_id = last_event(db_path, "EV-11")
    clock_at(db_path, "2027-03-02")
    requested = api.post(
        f"{REVIEW}/reasons-requested",
        {
            "notice_event_id": notice_id,
            "party_id": PARTY,
            "requested_on": "2027-03-02",
            "evidence_reference": "request-1",
        },
        OFFICER,
    )
    assert requested.status_code == 200, requested.text
    trigger = last_event(db_path, "statement_of_reasons_requested")
    (row,) = [r for r in legal(api, "DL-11") if r["trigger_event_id"] == trigger]
    assert row["due_at"] == "2027-04-01"
    clock_at(db_path, delivered_on)
    delivered = api.post(
        f"{REVIEW}/reasons-delivered",
        {"deadline_id": row["deadline_id"], "delivered_on": delivered_on, "evidence_reference": "reasons-delivery-1"},
        OFFICER,
    )
    assert delivered.status_code == 200, delivered.text
    event_id = last_event(db_path, "statement_of_reasons_delivered")
    (after,) = [r for r in legal(api, "DL-11") if r["deadline_id"] == row["deadline_id"]]
    assert (after["status"], after["due_at"], after["satisfied_by_event_id"]) == (expected, "2027-04-01", event_id)


@pytest.mark.operation("reviews.evaluator_list_received", "reviews.evaluation_contract_entered")
@pytest.mark.spec("DL-23")
@pytest.mark.parametrize("entered_on, expected", [("2027-05-22", "met"), ("2027-05-23", "missed")])
@pytest.mark.spec("AT-34")
def test_evaluation_completion_matches_received_list_and_preserves_due_date(api, db_path, entered_on, expected):
    under_review(api, db_path)
    clock_at(db_path, "2027-04-21")
    path = f"{REVIEW}/evaluation"
    requested = api.post(path, {}, OFFICER)
    assert requested.status_code == 200, requested.text
    sent = api.post(f"{path}/list-sent", {"evaluators": LIST}, OFFICER)
    assert sent.status_code == 200, sent.text
    list_id = last_event(db_path, "evaluator_list_provided")
    assert legal(api, "DL-23") == []
    clock_at(db_path, "2027-04-22")
    received = api.post(
        f"{path}/list-received",
        {"list_event_id": list_id, "party_id": PARTY, "received_on": "2027-04-22", "evidence_reference": "receipt-1"},
        OFFICER,
    )
    assert received.status_code == 200, received.text
    trigger = last_event(db_path, "evaluator_list_received")
    (row,) = [r for r in legal(api, "DL-23") if r["trigger_event_id"] == trigger]
    assert row["due_at"] == "2027-05-22"
    selected = api.post(f"{path}/engaged", {"evaluator": LIST[1]}, OFFICER)
    assert selected.status_code == 200, selected.text
    (still_open,) = [r for r in legal(api, "DL-23") if r["deadline_id"] == row["deadline_id"]]
    assert still_open["status"] == "open"
    clock_at(db_path, entered_on)
    for invalid in (
        {
            "deadline_id": row["deadline_id"],
            "evaluator": "Evaluator Z",
            "entered_on": entered_on,
            "contract_reference": "signed-contract-1",
            "lender_standards_attested": True,
        },
        {
            "deadline_id": row["deadline_id"],
            "evaluator": LIST[1],
            "entered_on": entered_on,
            "contract_reference": "",
            "lender_standards_attested": True,
        },
        {
            "deadline_id": row["deadline_id"],
            "evaluator": LIST[1],
            "entered_on": entered_on,
            "contract_reference": "signed-contract-1",
            "lender_standards_attested": False,
        },
        {
            "deadline_id": row["deadline_id"] + 100000,
            "evaluator": LIST[1],
            "entered_on": entered_on,
            "contract_reference": "signed-contract-1",
            "lender_standards_attested": True,
        },
    ):
        assert api.post(f"{path}/contract-entered", invalid, OFFICER).status_code == 422
    contract = api.post(
        f"{path}/contract-entered",
        {
            "deadline_id": row["deadline_id"],
            "evaluator": LIST[1],
            "entered_on": entered_on,
            "contract_reference": "signed-contract-1",
            "lender_standards_attested": True,
        },
        OFFICER,
    )
    assert contract.status_code == 200, contract.text
    event_id = last_event(db_path, "evaluation_contract_entered")
    (after,) = [r for r in legal(api, "DL-23") if r["deadline_id"] == row["deadline_id"]]
    assert (after["status"], after["due_at"], after["satisfied_by_event_id"]) == (expected, "2027-05-22", event_id)


@pytest.mark.operation("reviews.evaluator_list_received")
@pytest.mark.spec("DL-23")
def test_evaluator_receipt_endpoint_accepts_exact_list(api, db_path):
    under_review(api, db_path)
    clock_at(db_path, "2027-04-21")
    path = f"{REVIEW}/evaluation"
    assert api.post(path, {}, OFFICER).status_code == 200
    assert api.post(f"{path}/list-sent", {"evaluators": LIST}, OFFICER).status_code == 200
    list_id = last_event(db_path, "evaluator_list_provided")
    clock_at(db_path, "2027-04-22")
    response = api.post(
        f"{path}/list-received",
        {"list_event_id": list_id, "party_id": PARTY, "received_on": "2027-04-22", "evidence_reference": "receipt-1"},
        OFFICER,
    )
    assert response.status_code == 200, response.text


@pytest.mark.operation("reviews.reasons_requested", "reviews.completion_options")
def test_reasons_completion_rejects_unrelated_applicant_and_missing_evidence(api, db_path):
    notice_sent(api, db_path)
    notice_id = last_event(db_path, "EV-11")
    options = api.get(f"{REVIEW}/completion-options", OFFICER)
    assert options.status_code == 200
    assert any(n["event_id"] == notice_id and n["party_id"] == PARTY for n in options.json()["notices"])
    clock_at(db_path, "2027-03-02")
    body = {
        "notice_event_id": notice_id,
        "party_id": "not-applicant",
        "requested_on": "2027-03-02",
        "evidence_reference": "request-1",
    }
    assert api.post(f"{REVIEW}/reasons-requested", body, OFFICER).status_code == 422
    body.update(party_id=PARTY, evidence_reference=" ")
    assert api.post(f"{REVIEW}/reasons-requested", body, OFFICER).status_code == 422


@pytest.mark.operation("reviews.evaluator_list_received")
def test_evaluator_completion_rejects_wrong_party_and_future_date(api, db_path):
    under_review(api, db_path)
    clock_at(db_path, "2027-04-21")
    path = f"{REVIEW}/evaluation"
    assert api.post(path, {}, OFFICER).status_code == 200
    assert api.post(f"{path}/list-sent", {"evaluators": LIST}, OFFICER).status_code == 200
    body = {
        "list_event_id": last_event(db_path, "evaluator_list_provided"),
        "party_id": "not-applicant",
        "received_on": "2027-04-21",
        "evidence_reference": "receipt-1",
    }
    assert api.post(f"{path}/list-received", body, OFFICER).status_code == 422
    body.update(party_id=PARTY, received_on="2027-04-22")
    assert api.post(f"{path}/list-received", body, OFFICER).status_code == 422
