"""The notice and fee operations over HTTP, with no screen."""

import pytest

import los.deadlines.notice_clocks  # noqa: F401
import los.workflow.events  # noqa: F401 - registers the event type loader before the fixture loads the data
from los.operations import open_session
from los.workflow.events import record_event

OFFICER = "u-officer"
UNDERWRITER = "u-uw1"
APP = "/applications/s01-app-1"
PARTY = "s01-party-1"
SEND = f"{APP}/notices/N-03/send"


def prepare(api) -> None:
    """Run the rules and record EV-03, which starts the deadline for the appraisal rights notice."""
    assert api.post(f"{APP}/determinations/run", {}, OFFICER).status_code == 200
    with open_session(api.db) as rt:
        record_event(rt, "s01-app-1", "EV-03", by=OFFICER)


def send(api, notice: str = "N-03", method: str = "us_mail"):
    return api.post(f"{APP}/notices/{notice}/send", {"recipient_party_id": PARTY, "method": method}, OFFICER)


@pytest.mark.spec("N-11", "DL-33")
@pytest.mark.operation("notices.applicable", "notices.send")
def test_territory_notice_appears_when_ar12_requires_notice(api):
    with open_session(api.db) as rt:
        rt.conn.execute(
            "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details,"
            " evaluated_at) VALUES ('AR-12', '1', 'application', 's01-app-1', 'notice_required', ?, ?)",
            ('{"record_on_file": false, "operations_counties": ["00002"]}', rt.clock.now().isoformat()),
        )
    items = api.get(f"{APP}/notices", OFFICER).json()["items"]
    assert any(item["notice_id"] == "N-11" and item["deadline_rule_id"] == "DL-33" for item in items)
    assert send(api, "N-11").status_code == 403


@pytest.mark.operation("notices.applicable", "notices.send")
def test_applicable_notice_leaves_the_list_when_it_is_sent(api):
    prepare(api)
    items = api.get(f"{APP}/notices", OFFICER).json()["items"]
    due = [item for item in items if item["notice_id"] == "N-03"]
    assert due
    assert due[0]["due_at"] == "2027-03-04"
    assert due[0]["status"] == "open"
    assert due[0]["sent_count"] == 0
    assert send(api).status_code == 200
    after = api.get(f"{APP}/notices", OFFICER).json()["items"]
    assert [item for item in after if item["notice_id"] == "N-03" and item["status"] == "open"] == []
    assert api.get("/applications/none/notices", OFFICER).status_code == 404


@pytest.mark.operation("notices.preview", "notices.send", "notices.communication")
def test_send_n03_and_read_the_stored_text(api):
    prepare(api)
    preview = api.get(f"{APP}/notices/N-03/preview", OFFICER)
    assert preview.status_code == 200, preview.text
    text = preview.json()["text"]
    assert text
    assert api.get(f"{APP}/communications/none", OFFICER).status_code == 404

    sent = send(api)
    assert sent.status_code == 200, sent.text
    ids = sent.json()["communication_ids"]
    assert sent.json()["notice_id"] == "N-03"
    assert len(ids) >= 1
    stored = api.get(f"/communications/{ids[0]}", OFFICER).json()
    assert stored["content"] == text
    assert stored["notice_id"] == "N-03"
    assert stored["recipient_party_id"] == PARTY
    assert stored["is_copy"] is False
    assert stored["method"] == "us_mail"
    assert stored["received_at"] is None
    assert isinstance(stored["data_snapshot"], dict)
    assert len(stored["content_sha256"]) == 64
    events = api.get(f"{APP}/events", OFFICER).json()["items"]
    assert "appraisal_notice_sent" in {event["event_type"] for event in events}


@pytest.mark.operation("notices.preview", "notices.send")
def test_preview_and_send_refusals(api):
    prepare(api)
    assert api.get(f"{APP}/notices/N-99/preview", OFFICER).status_code == 404
    assert api.get("/applications/none/notices/N-03/preview", OFFICER).status_code == 404
    no_decision = api.get(f"{APP}/notices/N-01/preview", OFFICER)
    assert no_decision.status_code == 400
    assert no_decision.json()["error"]["code"] == "bad_request"
    other = api.post(SEND, {"recipient_party_id": "someone-else", "method": "us_mail"}, OFFICER)
    assert other.status_code == 400
    bad_method = send(api, method="pigeon")
    assert bad_method.status_code == 422
    assert bad_method.json()["error"]["code"] == "invalid_fact"
    elsewhere = api.post(
        f"{APP}/notices/N-04/send", {"recipient_party_id": PARTY, "method": "us_mail", "valuation_id": "v"}, OFFICER
    )
    assert elsewhere.status_code == 400


@pytest.mark.operation("notices.send")
def test_electronic_notice_needs_consent(api):
    prepare(api)
    response = send(api, method="electronic")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "control"
    assert "N-R3" in response.json()["error"]["spec_ids"]
    assert api.get(f"{APP}/communications/x", OFFICER).status_code == 404


@pytest.mark.operation("notices.send", "notices.record_receipt", "notices.communication")
def test_record_a_receipt(api):
    prepare(api)
    communication_id = send(api).json()["communication_ids"][0]
    path = f"/communications/{communication_id}/receipt"
    done = api.post(path, {"received_on": "2027-03-02", "evidence": "presumed"}, OFFICER)
    assert done.status_code == 200, done.text
    assert done.json()["communication_id"] == communication_id
    stored = api.get(f"/communications/{communication_id}", OFFICER).json()
    assert stored["received_at"].startswith("2027-03-02")
    assert stored["receipt_basis"] == "presumed"
    events = api.get(f"{APP}/events", OFFICER).json()["items"]
    assert "notice_received:N-03" in {event["event_type"] for event in events}

    twice = api.post(path, {"received_on": "2027-03-03"}, OFFICER)
    assert twice.status_code == 403
    assert twice.json()["error"]["code"] == "control"


@pytest.mark.operation("notices.record_receipt")
@pytest.mark.spec("CAL-2")
def test_receipt_refusals(api):
    prepare(api)
    communication_id = send(api).json()["communication_ids"][0]
    path = f"/communications/{communication_id}/receipt"
    assert api.post("/communications/none/receipt", {"received_on": "2027-03-02"}, OFFICER).status_code == 404
    assert api.post(path, {"received_on": "2027-03-02"}, OFFICER).status_code == 422
    bad_day = api.post(path, {"received_on": "next week"}, OFFICER)
    assert bad_day.status_code == 422
    assert bad_day.json()["error"]["code"] == "invalid_fact"
    bad_basis = api.post(path, {"received_on": "2027-03-02", "evidence": "guess"}, OFFICER)
    assert bad_basis.status_code == 422
    assert api.post(path, {}, OFFICER).status_code == 400


@pytest.mark.operation("fees.charge")
def test_fee_gate_g01_blocks_an_appraisal_fee_before_the_loan_estimate(api):
    """Acceptance test AT-21 by the API."""
    prepare(api)
    path = f"{APP}/fees"
    base = {"credit_request_id": "s01-cr-1", "amount": "450.00"}
    blocked = api.post(path, {**base, "fee_type": "appraisal"}, OFFICER)
    assert blocked.status_code == 409, blocked.text
    error = blocked.json()["error"]
    assert error["code"] == "gate_blocked"
    assert any(blocker["spec_id"] == "G-01" for blocker in error["blockers"])

    allowed = api.post(path, {**base, "fee_type": "credit_report", "amount": "45.00"}, OFFICER)
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["ok"] is True
    assert allowed.json()["fee_id"]


@pytest.mark.operation("fees.charge")
@pytest.mark.spec("049", "F-4")
def test_fee_flags_follow_the_current_payee(api):
    prepare(api)
    body = {"credit_request_id": "s01-cr-1", "fee_type": "credit_report", "amount": "45.00"}
    fee = api.post(f"{APP}/fees", body, OFFICER).json()["fee_id"]
    path = f"/entities/fee/{fee}/facts"
    for category, expected in [("creditor", True), ("third_party", False)]:
        updated = api.post(
            path,
            {"values": {"paid_to_category": category}, "source": "document", "change_reason": "Corrected payee."},
            OFFICER,
        )
        assert updated.status_code == 200, updated.text
        facts = api.get(path, OFFICER).json()["facts"]
        assert facts["finance_charge"]["value"] is expected
        assert facts["origination_charge_for_eir"]["value"] is expected


@pytest.mark.operation("fees.charge")
def test_fee_refusals(api):
    prepare(api)
    path = f"{APP}/fees"
    body = {"credit_request_id": "s01-cr-1", "fee_type": "credit_report", "amount": "45.00"}
    role = api.post(path, body, UNDERWRITER)
    assert role.status_code == 403
    assert role.json()["error"]["code"] == "role"
    bad_amount = api.post(path, {**body, "amount": "45.001"}, OFFICER)
    assert bad_amount.status_code == 422
    assert bad_amount.json()["error"]["code"] == "invalid_fact"
    bad_type = api.post(path, {**body, "fee_type": "tip"}, OFFICER)
    # The gate runs first: a fee that is not a credit report fee is stopped before its type is read.
    assert bad_type.status_code == 409
    assert bad_type.json()["error"]["code"] == "gate_blocked"
    assert api.post("/applications/none/fees", body, OFFICER).status_code == 404
