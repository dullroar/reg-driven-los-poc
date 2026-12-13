"""The notice and fee operations over HTTP, with no screen."""

import pytest

import los.deadlines.notice_clocks  # noqa: F401
import los.workflow.events  # noqa: F401 - registers the event type loader before the fixture loads the data
from los.deadlines.engine import deadlines_of
from los.operations import open_session
from los.workflow.events import record_event
from los.workflow.states import status_of, transition

OFFICER = "u-officer"
UNDERWRITER = "u-uw1"
ADMIN = "u-admin"
APPROVER = "u-appr1"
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


def make_incomplete(api, items: list[str]) -> None:
    """Receive the application (when it is new), record EV-01 and mark it incomplete."""
    with open_session(api.db) as rt:
        if status_of(rt, "s01-app-1") == "inquiry":
            transition(rt, "s01-app-1", "received", by=OFFICER)
        record_event(rt, "s01-app-1", "EV-01", by=OFFICER)
    marked = api.post(f"{APP}/incomplete", {"missing_items": items}, OFFICER)
    assert marked.status_code == 200, marked.text


def rows_of(api, rule_id: str) -> list:
    with open_session(api.db) as rt:
        return [d for d in deadlines_of(rt, "s01-app-1") if d.deadline_rule_id == rule_id and d.cls == "M"]


def daily(api, today: str) -> list[str]:
    response = api.post("/jobs/daily", {"today": today}, ADMIN)
    assert response.status_code == 200, response.text
    return response.json()["closed_incomplete"]


@pytest.mark.spec("N-02")
@pytest.mark.operation("notices.preview")
def test_n02_preview_lists_the_missing_items_and_the_date(api):
    make_incomplete(api, ["2026 Schedule F", "Current balance sheet"])
    preview = api.get(f"{APP}/notices/N-02/preview", OFFICER)
    assert preview.status_code == 200, preview.text
    text = preview.json()["text"]
    assert "- 2026 Schedule F" in text
    assert "- Current balance sheet" in text
    assert "within 30 days after the date of this notice" in text
    assert "no further consideration" in text
    assert preview.json()["data_snapshot"]["respond_by"] == "2027-03-31"


@pytest.mark.spec("N-02", "DL-09", "DL-09a")
@pytest.mark.operation("notices.applicable", "notices.send", "jobs.run_daily")
def test_n02_send_meets_dl09_and_the_daily_job_closes_after_the_cure_period(api):
    make_incomplete(api, ["2026 Schedule F"])
    listed = api.get(f"{APP}/notices", OFFICER).json()["items"]
    assert [item["deadline_rule_id"] for item in listed if item["notice_id"] == "N-02"] == ["DL-09"]
    sent = send(api, "N-02")
    assert sent.status_code == 200, sent.text
    assert [row.status for row in rows_of(api, "DL-09")] == ["met"]
    assert {row.due_at.isoformat() for row in rows_of(api, "DL-09a")} == {"2027-03-31"}
    after = api.get(f"{APP}/notices", OFFICER).json()["items"]
    assert [item for item in after if item["notice_id"] == "N-02"] == []
    assert daily(api, "2027-03-31") == []
    assert daily(api, "2027-04-01") == ["s01-app-1"]
    assert api.get(APP, OFFICER).json()["status"] == "closed_incomplete"


@pytest.mark.spec("N-02")
@pytest.mark.operation("notices.preview", "notices.send")
def test_n02_is_refused_when_the_application_is_not_incomplete(api):
    prepare(api)
    preview = api.get(f"{APP}/notices/N-02/preview", OFFICER)
    assert preview.status_code == 403, preview.text
    refused = send(api, "N-02")
    assert refused.status_code == 403, refused.text
    assert "N-02" in refused.json()["error"]["spec_ids"]


@pytest.mark.spec("N-02")
@pytest.mark.operation("notices.send")
def test_n02_must_be_written(api):
    make_incomplete(api, ["2026 Schedule F"])
    refused = send(api, "N-02", method="oral")
    assert refused.status_code == 403, refused.text
    assert rows_of(api, "DL-09a") == []


@pytest.mark.spec("DL-09a")
@pytest.mark.operation("applications.items_supplied", "jobs.run_daily")
def test_items_supplied_before_the_date_stops_the_closing(api):
    make_incomplete(api, ["2026 Schedule F"])
    assert send(api, "N-02").status_code == 200
    assert api.post(f"{APP}/items-supplied", {}, OFFICER).status_code == 200
    assert daily(api, "2027-04-20") == []
    assert api.get(APP, OFFICER).json()["status"] == "received"


def override(api, rule_id: str, outcome: str) -> None:
    """Override the determination of one rule, with the approval of a second user."""
    items = api.get(f"{APP}/determinations", OFFICER).json()["items"]
    (found,) = [item for item in items if item["rule_id"] == rule_id]
    path = f"/determinations/{found['determination_id']}/override"
    asked = api.post(path, {"outcome": outcome, "reason": "test"}, OFFICER)
    assert asked.status_code == 200, asked.text
    approved = api.post(f"/overrides/{asked.json()['override_id']}/approve", {}, APPROVER)
    assert approved.status_code == 200, approved.text


def stored(api, notice: str) -> int:
    with open_session(api.db) as rt:
        return rt.conn.execute("SELECT COUNT(*) FROM communication WHERE template_id = ?", (notice,)).fetchone()[0]


@pytest.mark.spec("N-08", "AT-06", "AR-04")
@pytest.mark.operation("notices.applicable", "notices.send")
@pytest.mark.parametrize("notice", ["N-08-LE", "N-08-CD"])
def test_trid_disclosure_is_refused_when_ar04_is_not_covered(api, notice):
    prepare(api)
    override(api, "AR-04", "not_covered")
    refused = send(api, notice)
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "workflow"
    assert "AR-04" in refused.json()["error"]["message"]
    assert stored(api, notice) == 0
    listed = api.get(f"{APP}/notices", OFFICER).json()["items"]
    assert [item for item in listed if item["notice_id"] == notice] == []
    # A notice that does not depend on the TRID coverage still goes out.
    assert send(api, "N-03").status_code == 200


def price(api) -> None:
    """Record the facts that the Loan Estimate and the Closing Disclosure print."""
    facts = api.post(
        "/entities/credit_request/s01-cr-1/facts",
        {"values": {"first_payment_date": "2027-05-01", "maturity_date": "2057-04-01"}, "source": "applicant_stated"},
        OFFICER,
    )
    assert facts.status_code == 200, facts.text
    terms = {"note_rate": "6.500", "rate_type": "fixed", "accrual_basis": "actual_365", "rate_set_date": "2027-03-01"}
    priced = api.post("/credit-requests/s01-cr-1/pricing", {"terms": terms}, OFFICER)
    assert priced.status_code == 200, priced.text


@pytest.mark.spec("N-08", "AR-04")
@pytest.mark.operation("notices.send")
@pytest.mark.parametrize("notice", ["N-08-LE", "N-08-CD"])
@pytest.mark.parametrize("outcome", ["covered", "indeterminate"])
def test_trid_disclosure_goes_out_when_ar04_does_not_rule_it_out(api, notice, outcome):
    if notice == "N-08-LE":
        from tests.acceptance.test_at_02 import _prepare_fictional_loan_estimate

        with open_session(api.db) as rt:
            _prepare_fictional_loan_estimate(rt)
    else:
        price(api)
    prepare(api)
    if outcome == "indeterminate":
        override(api, "AR-04", outcome)
    items = api.get(f"{APP}/determinations", OFFICER).json()["items"]
    (found,) = [item for item in items if item["rule_id"] == "AR-04"]
    assert (found["override"] or found)["outcome"] == outcome
    sent = send(api, notice)
    assert sent.status_code == 200, sent.text


@pytest.mark.spec("N-04", "AT-06", "AR-09")
@pytest.mark.operation("notices.send")
def test_fca_disclosure_is_refused_when_ar09_is_not_required(api):
    prepare(api)
    override(api, "AR-09", "not_required")
    refused = send(api, "N-04")
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "workflow"
    assert "AR-09" in refused.json()["error"]["message"]
    assert stored(api, "N-04") == 0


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


@pytest.mark.operation("notices.record_receipt")
def test_a_receipt_of_today_is_not_in_the_future(api):
    """Walk finding: a receipt at noon was later than the clock, and the fee gate stayed closed."""
    assert api.post("/clock", {"now": "2027-03-03T09:00:00-06:00"}, ADMIN).status_code == 200
    prepare(api)
    communication_id = send(api).json()["communication_ids"][0]
    body = {"received_on": "2027-03-03", "receipt_note": "Signed in person."}
    done = api.post(f"/communications/{communication_id}/receipt", body, OFFICER)
    assert done.status_code == 200, done.text
    assert done.json()["received_at"].startswith("2027-03-03T09:00")


@pytest.mark.operation("notices.applicable", "notices.send")
def test_a_sent_notice_stays_in_the_list_of_sent_notices(api):
    prepare(api)
    communication_id = send(api).json()["communication_ids"][0]
    sent = api.get(f"{APP}/notices", OFFICER).json()["sent"]
    found = next(item for item in sent if item["communication_id"] == communication_id)
    assert found["notice_id"] == "N-03"
    assert found["recipient_name"]
    assert found["sent_at"]


@pytest.mark.operation("notices.record_electronic_evidence", "notices.send", "notices.communication")
def test_electronic_evidence_can_be_recorded_and_used_through_api(api):
    prepare(api)
    path = f"{APP}/electronic-delivery-evidence"
    entries = [
        ("agreement", "2027-02-20T10:00:00-06:00", {}),
        ("delivery", "2027-02-21T10:00:00-06:00", {"notice_id": "N-03", "retainable": True, "form": "pdf"}),
        (
            "consumer_consent",
            "2027-02-23T10:00:00-06:00",
            {
                "disclosures_at": "2027-02-21T09:00:00-06:00",
                "hardware_statement_at": "2027-02-22T09:00:00-06:00",
                "confirmation_at": "2027-02-24T10:00:00-06:00",
                "affirmative": True,
                "electronic_confirmation": True,
                "access_demonstrated": True,
                "required_statement_complete": True,
                "hardware_statement_complete": True,
                "notice_ids": ["N-03"],
                "form": "pdf",
            },
        ),
    ]
    ids = []
    for kind, when, evidence in entries:
        result = api.post(
            path,
            {"party_id": PARTY, "kind": kind, "occurred_at": when, "evidence": {"reference": "Synthetic", **evidence}},
            OFFICER,
        )
        assert result.status_code == 200, result.text
        ids.append(result.json()["evidence_id"])
    result = send(api, method="electronic")
    assert result.status_code == 200, result.text
    communication = api.get(f"/communications/{result.json()['communication_ids'][0]}", OFFICER).json()
    assert {item["evidence_id"] for item in communication["electronic_evidence"]} == set(ids)
