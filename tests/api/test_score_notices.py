"""N-12 and N-13 over HTTP, with no screen: the list, the preview, the send and the refusals (AR-18, DL-30)."""

import pytest

from los.operations import open_session
from los.services.decision import send_notice_of_action
from los.workflow.events import record_event
from tests.api.test_decisions import APP, OFFICER, PARTY, REQUEST, determine, pulled_report

BASE = f"/applications/{APP}"
OUTCOMES = {"N-12": "notice_required", "N-13": "score_disclosure_exception"}
ROWS = {"N-12": "DL-30", "N-13": "DL-30 score"}


def price_with_a_report(api, tax_id="000-00-0655") -> tuple[str, str, str]:
    """Price the request with the report of a new co-applicant."""
    report_id, score_id = pulled_report(api, tax_id)
    terms = {"note_rate": "7.250", "used_credit_report_id": report_id}
    priced = api.post(f"/credit-requests/{REQUEST}/pricing", {"terms": terms, "change_reason": "test"}, OFFICER)
    assert priced.status_code == 200, priced.text
    with open_session(api.db) as rt:
        row = rt.conn.execute("SELECT party_id FROM credit_report WHERE id = ?", (report_id,)).fetchone()
    return row["party_id"], report_id, score_id


def decide_ar18(api, outcome: str) -> None:
    """Replace the AR-18 determination of the request."""
    with open_session(api.db) as rt:
        rt.conn.execute(
            "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-18' AND subject_id = ?"
            " AND superseded_at IS NULL",
            (rt.clock.now().isoformat(), REQUEST),
        )
    determine(api.db, "AR-18", outcome, subject=REQUEST)
    with open_session(api.db) as rt:
        record_event(rt, APP, "determinations_changed", by=OFFICER)


def record_score_basis(api, party_id, report_id, score_id, notice_id):
    data = {"route": "n12" if notice_id == "N-12" else "d", "report_id": report_id}
    if score_id:
        data.update(score_id=score_id, provider="Dewey, Scorem & Howe")
    if notice_id == "N-12":
        data["score_used"] = score_id is not None
    result = api.post(
        f"{BASE}/score-notice-basis",
        {"credit_request_id": REQUEST, "party_id": party_id, "evidence": data},
        OFFICER,
    )
    assert result.status_code == 200, result.text
    assert result.json()["basis"]["route"] != "review", result.text


def communicate_approval(api):
    with open_session(api.db) as rt:
        rt.conn.execute(
            "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES ('APPROVAL-S07', ?, ?, ?)",
            (APP, rt.clock.now().isoformat(), OFFICER),
        )
        rt.store.set("credit_decision", "APPROVAL-S07", "decision", "approve", source="seed", collected_by=OFFICER)
        record_event(
            rt,
            APP,
            "EV-10",
            by=OFFICER,
            payload={"decision_id": "APPROVAL-S07", "decision": "approve", "approved_request_ids": [REQUEST]},
        )
        send_notice_of_action(rt, APP, "APPROVAL-S07", by=OFFICER, method="in_person")


def send(api, notice_id: str, party: str, method: str = "us_mail", *, joint_party: str | None = None):
    data = {"recipient_party_id": party, "method": method, "credit_request_id": REQUEST}
    if joint_party:
        data["joint_recipient_party_id"] = joint_party
    return api.post(f"{BASE}/notices/{notice_id}/send", data, OFFICER)


def listed(api) -> set[tuple[str, str, str]]:
    items = api.get(f"{BASE}/notices", OFFICER).json()["items"]
    assert all(item["credit_request_id"] == REQUEST for item in items if item["notice_id"] in OUTCOMES)
    return {
        (item["notice_id"], item["deadline_rule_id"], item["recipient_party_id"])
        for item in items
        if item["notice_id"] in OUTCOMES
    }


@pytest.mark.spec("AR-18", "DL-30")
@pytest.mark.operation("notices.applicable", "notices.preview", "notices.send", "notices.communication")
@pytest.mark.parametrize("notice_id", ["N-12", "N-13"])
def test_the_notice_of_ar18_goes_to_the_person_of_the_score(api, notice_id):
    person, report_id, score_id = price_with_a_report(api)
    decide_ar18(api, OUTCOMES[notice_id])
    record_score_basis(api, person, report_id, score_id, notice_id)
    assert listed(api) == {(notice_id, ROWS[notice_id], person), (notice_id, ROWS[notice_id], PARTY)}

    preview = api.get(f"{BASE}/notices/{notice_id}/preview", OFFICER, recipient_party_id=person)
    assert preview.status_code == 200, preview.text
    assert "Casey Testfield" in preview.json()["text"]

    other = send(api, notice_id, PARTY)  # the designated recipient is not the person of the score
    assert (other.status_code, other.json()["error"]["code"]) == (403, "control")
    if notice_id == "N-12":
        early = send(api, notice_id, person)
        assert (early.status_code, early.json()["error"]["code"]) == (403, "control")
        communicate_approval(api)

    sent = send(api, notice_id, person)
    assert sent.status_code == 200, sent.text
    (communication_id,) = sent.json()["communication_ids"]  # no copy to another party
    stored = api.get(f"/communications/{communication_id}", OFFICER).json()
    assert (stored["notice_id"], stored["recipient_party_id"]) == (notice_id, person)
    assert stored["content"] == preview.json()["text"]
    events = api.get(f"{BASE}/events", OFFICER).json()["items"]
    assert "risk_based_pricing_notice_sent" in {event["event_type"] for event in events}

    assert listed(api) == {(notice_id, ROWS[notice_id], PARTY)}  # Combined N-13 does not wait for approval.
    retry = send(api, notice_id, person)
    assert retry.status_code == 200, retry.text
    assert retry.json()["communication_ids"] == [communication_id]


@pytest.mark.spec("DL-30")
@pytest.mark.operation("notices.preview", "notices.send")
@pytest.mark.parametrize("notice_id", ["N-12", "N-13"])
def test_the_notice_is_refused_when_the_pricing_names_no_report(api, notice_id):
    decide_ar18(api, OUTCOMES[notice_id])
    terms = {"terms": {"note_rate": "7.250"}, "change_reason": "test"}
    assert api.post(f"/credit-requests/{REQUEST}/pricing", terms, OFFICER).status_code == 200
    decide_ar18(api, OUTCOMES[notice_id])
    for refused in (api.get(f"{BASE}/notices/{notice_id}/preview", OFFICER), send(api, notice_id, PARTY)):
        assert refused.status_code == 403, refused.text
        assert "basis" in refused.json()["error"]["message"]


@pytest.mark.spec("AR-18", "DL-30")
@pytest.mark.operation("notices.applicable", "notices.preview", "notices.send")
def test_a_notice_that_ar18_rules_out_is_refused(api):
    person, _, _ = price_with_a_report(api)
    decide_ar18(api, "not_applicable")
    assert listed(api) == set()
    for notice_id in OUTCOMES:
        assert api.get(f"{BASE}/notices/{notice_id}/preview", OFFICER).status_code == 409
        refused = send(api, notice_id, person)
        assert (refused.status_code, refused.json()["error"]["code"]) == (409, "workflow")


@pytest.mark.spec("DL-30")
@pytest.mark.operation("notices.send")
def test_the_credit_score_disclosure_is_not_oral(api):
    person, report_id, score_id = price_with_a_report(api)
    decide_ar18(api, OUTCOMES["N-13"])
    record_score_basis(api, person, report_id, score_id, "N-13")
    refused = send(api, "N-13", person, method="oral")
    assert (refused.status_code, refused.json()["error"]["code"]) == (403, "control")
    events = api.get(f"{BASE}/events", OFFICER).json()["items"]
    assert "risk_based_pricing_notice_sent" not in {event["event_type"] for event in events}


@pytest.mark.spec("AR-18", "DL-30")
@pytest.mark.operation("notices.preview", "notices.send", "notices.communication")
def test_a_joint_score_free_notice_has_identical_content_for_both_consumers(api):
    first, first_report, _ = price_with_a_report(api, "000-00-0655")
    second, second_report, _ = price_with_a_report(api, "000-00-0720")
    decide_ar18(api, "notice_required")
    with open_session(api.db) as rt:
        for party, name, row in ((first, "Casey Testfield", "MAIL-1"), (second, "Avery Testfield", "MAIL-2")):
            rt.store.set("party", party, "legal_name", name, source="seed", collected_by=OFFICER, change_reason="test")
            rt.conn.execute(
                "INSERT INTO address (id, party_id, created_at, created_by) VALUES (?, ?, ?, ?)",
                (row, party, rt.clock.now().isoformat(), OFFICER),
            )
            for key, value in {
                "address_type": "mailing",
                "line1": "100 Example Street",
                "city": "Example",
                "state": "CO",
                "postal_code": "80001",
            }.items():
                rt.store.set("address", row, key, value, source="seed", collected_by=OFFICER)
    record_score_basis(api, first, first_report, None, "N-12")
    record_score_basis(api, second, second_report, None, "N-12")
    communicate_approval(api)
    preview = api.get(
        f"{BASE}/notices/N-12/preview",
        OFFICER,
        recipient_party_id=first,
        joint_recipient_party_id=second,
        credit_request_id=REQUEST,
    )
    assert preview.status_code == 200, preview.text
    sent = send(api, "N-12", first, joint_party=second)
    assert sent.status_code == 200, sent.text
    ids = sent.json()["communication_ids"]
    assert len(ids) == 2
    rows = [api.get(f"/communications/{identifier}", OFFICER).json() for identifier in ids]
    assert [row["recipient_party_id"] for row in rows] == [first, second]
    assert rows[0]["content_sha256"] == rows[1]["content_sha256"]
    assert rows[0]["content"] == rows[1]["content"] == preview.json()["text"]
    assert {"Casey Testfield", "Avery Testfield"} <= set(rows[0]["data_snapshot"]["addressees"])
    assert rows[0]["data_snapshot"]["scores"] == []
    assert listed(api) == {("N-12", "DL-30", PARTY)}
    assert send(api, "N-12", first, joint_party=second).json()["communication_ids"] == ids


@pytest.mark.parametrize("notice_id", ["N-12", "N-13"])
def test_open_end_score_disclosure_after_first_transaction_is_not_timely(api, notice_id):
    from tests.api.test_decisions import set_fact

    person, report_id, score_id = price_with_a_report(api)
    set_fact(api.db, "credit_request", REQUEST, "credit_form", "open_end")
    decide_ar18(api, OUTCOMES[notice_id])
    record_score_basis(api, person, report_id, score_id, notice_id)
    if notice_id == "N-12":
        communicate_approval(api)
    with open_session(api.db) as rt:
        rt.conn.execute(
            "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES ('OPEN-LOAN', ?, ?, ?)",
            (REQUEST, rt.clock.now().isoformat(), OFFICER),
        )
        record_event(rt, APP, "EV-17", by=OFFICER, payload={"loan_id": "OPEN-LOAN", "disbursement_id": "D1"})
    response = send(api, notice_id, person)
    assert response.status_code == 403, response.text


def test_open_end_score_disclosure_before_same_instant_first_transaction_counts(api):
    from los.deadlines.score_delivery import matching_stop
    from los.deadlines.score_duties import active_duties, registered_duties
    from tests.api.test_decisions import set_fact

    person, report_id, score_id = price_with_a_report(api)
    set_fact(api.db, "credit_request", REQUEST, "credit_form", "open_end")
    decide_ar18(api, "score_disclosure_exception")
    record_score_basis(api, person, report_id, score_id, "N-13")
    response = send(api, "N-13", person)
    assert response.status_code == 200, response.text
    with open_session(api.db) as rt:
        rt.conn.execute(
            "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES ('OPEN-LOAN', ?, ?, ?)",
            (REQUEST, rt.clock.now().isoformat(), OFFICER),
        )
        record_event(rt, APP, "EV-17", by=OFFICER, payload={"loan_id": "OPEN-LOAN", "disbursement_id": "D1"})
        duty = next(d for d in active_duties(rt, APP) if d.party_id == person)
        assert matching_stop(rt, APP, duty, registered_duties(rt, APP)) is not None


def test_other_requests_open_end_transaction_does_not_stop_notice(api):
    from tests.api.test_decisions import set_fact

    person, report_id, score_id = price_with_a_report(api)
    set_fact(api.db, "credit_request", REQUEST, "credit_form", "open_end")
    decide_ar18(api, "score_disclosure_exception")
    record_score_basis(api, person, report_id, score_id, "N-13")
    with open_session(api.db) as rt:
        now = rt.clock.now().isoformat()
        rt.conn.execute(
            "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('SIBLING', ?, ?, ?)",
            (APP, now, OFFICER),
        )
        rt.conn.execute(
            "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES ('OTHER-LOAN', 'SIBLING', ?, ?)",
            (now, OFFICER),
        )
        record_event(rt, APP, "EV-16", by=OFFICER, payload={"credit_request_id": "SIBLING"})
        record_event(rt, APP, "EV-17", by=OFFICER, payload={"loan_id": "OTHER-LOAN"})
    response = send(api, "N-13", person)
    assert response.status_code == 200, response.text


@pytest.mark.parametrize(
    ("recorded", "expected"),
    [
        (["One", "Two", "Three", "Four", "Five", "Six"], ["One", "Two", "Three", "Four"]),
        (
            ["One", "Two", "Three", "Four", "Five", "Number of inquiries"],
            ["One", "Two", "Three", "Four", "Number of inquiries"],
        ),
    ],
)
def test_adverse_score_notice_limits_key_factors(api, db_path, recorded, expected):
    from tests.api.test_decisions import UW1, UW2, prepare, set_fact, set_status

    report, score = pulled_report(api, "000-00-0655")
    with open_session(api.db) as rt:
        person = rt.conn.execute("SELECT party_id FROM credit_report WHERE id = ?", (report,)).fetchone()[0]
    set_fact(db_path, "credit_score", score, "key_factors", recorded)
    set_status(db_path, "underwriting")
    prepare(db_path)
    decision = api.post(
        f"{BASE}/decision",
        {
            "decision": "deny",
            "risk_rating": 7,
            "reasons": ["credit_history"],
            "credit_report_ids": [report],
            "credit_score_ids_by_report": {report: [score]},
        },
        UW1,
    )
    assert decision.status_code == 200, decision.text
    decision_id = decision.json()["decision_id"]
    assert api.post(f"/decisions/{decision_id}/confirm-reasons", {}, UW2).status_code == 200
    preview = api.get(f"{BASE}/notices/N-01/preview", OFFICER, recipient_party_id=person)
    assert preview.status_code == 200, preview.text
    factors = preview.json()["data_snapshot"]["consumer_report"]["reports"][0]["scores"][0]["key_factors"]
    assert factors == expected
