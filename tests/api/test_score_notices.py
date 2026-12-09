"""N-12 and N-13 over HTTP, with no screen: the list, the preview, the send and the refusals (AR-18, DL-30)."""

import pytest

from los.operations import open_session
from los.workflow.events import record_event
from tests.api.test_decisions import APP, OFFICER, PARTY, REQUEST, determine, pulled_report

BASE = f"/applications/{APP}"
OUTCOMES = {"N-12": "notice_required", "N-13": "score_disclosure_exception"}
ROWS = {"N-12": "DL-30", "N-13": "DL-30 score"}


def price_with_a_report(api) -> str:
    """Price the request with the report of a new co-applicant. Return the party ID of that person."""
    report_id, _score_id = pulled_report(api, "000-00-0655")
    terms = {"note_rate": "7.250", "used_credit_report_id": report_id}
    priced = api.post(f"/credit-requests/{REQUEST}/pricing", {"terms": terms, "change_reason": "test"}, OFFICER)
    assert priced.status_code == 200, priced.text
    with open_session(api.db) as rt:
        row = rt.conn.execute("SELECT party_id FROM credit_report WHERE id = ?", (report_id,)).fetchone()
    return row["party_id"]


def decide_ar18(api, outcome: str) -> None:
    """Replace the AR-18 determination of the request."""
    with open_session(api.db) as rt:
        rt.conn.execute(
            "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-18' AND subject_id = ?"
            " AND superseded_at IS NULL",
            (rt.clock.now().isoformat(), REQUEST),
        )
    determine(api.db, "AR-18", outcome, subject=REQUEST)


def send(api, notice_id: str, party: str, method: str = "us_mail"):
    return api.post(f"{BASE}/notices/{notice_id}/send", {"recipient_party_id": party, "method": method}, OFFICER)


def listed(api) -> list[tuple[str, str]]:
    items = api.get(f"{BASE}/notices", OFFICER).json()["items"]
    return [(item["notice_id"], item["deadline_rule_id"]) for item in items if item["notice_id"] in OUTCOMES]


@pytest.mark.spec("AR-18", "DL-30")
@pytest.mark.operation("notices.applicable", "notices.preview", "notices.send", "notices.communication")
@pytest.mark.parametrize("notice_id", ["N-12", "N-13"])
def test_the_notice_of_ar18_goes_to_the_person_of_the_score(api, notice_id):
    person = price_with_a_report(api)
    decide_ar18(api, OUTCOMES[notice_id])
    assert listed(api) == [(notice_id, ROWS[notice_id])]

    preview = api.get(f"{BASE}/notices/{notice_id}/preview", OFFICER)
    assert preview.status_code == 200, preview.text
    assert "Casey Testfield" in preview.json()["text"]

    other = send(api, notice_id, PARTY)  # the designated recipient is not the person of the score
    assert (other.status_code, other.json()["error"]["code"]) == (400, "bad_request")

    sent = send(api, notice_id, person)
    assert sent.status_code == 200, sent.text
    (communication_id,) = sent.json()["communication_ids"]  # no copy to another party
    stored = api.get(f"/communications/{communication_id}", OFFICER).json()
    assert (stored["notice_id"], stored["recipient_party_id"]) == (notice_id, person)
    assert stored["content"] == preview.json()["text"]
    events = api.get(f"{BASE}/events", OFFICER).json()["items"]
    assert "risk_based_pricing_notice_sent" in {event["event_type"] for event in events}

    assert listed(api) == [(notice_id, ROWS[notice_id])]  # the approval is not communicated yet
    with open_session(api.db) as rt:
        record_event(rt, APP, "EV-11", by=OFFICER, payload={"decision": "approve"})
    assert send(api, notice_id, person).status_code == 200
    assert listed(api) == [(notice_id, ROWS[notice_id])]  # The other consumer still has their own duty.


@pytest.mark.spec("DL-30")
@pytest.mark.operation("notices.preview", "notices.send")
@pytest.mark.parametrize("notice_id", ["N-12", "N-13"])
def test_the_notice_is_refused_when_the_pricing_names_no_report(api, notice_id):
    decide_ar18(api, OUTCOMES[notice_id])
    terms = {"terms": {"note_rate": "7.250"}, "change_reason": "test"}
    assert api.post(f"/credit-requests/{REQUEST}/pricing", terms, OFFICER).status_code == 200
    decide_ar18(api, OUTCOMES[notice_id])
    for refused in (api.get(f"{BASE}/notices/{notice_id}/preview", OFFICER), send(api, notice_id, PARTY)):
        assert refused.status_code == 422, refused.text
        assert "used_credit_report_id" in refused.json()["error"]["message"]


@pytest.mark.spec("AR-18", "DL-30")
@pytest.mark.operation("notices.applicable", "notices.preview", "notices.send")
def test_a_notice_that_ar18_rules_out_is_refused(api):
    person = price_with_a_report(api)
    decide_ar18(api, "not_applicable")
    assert listed(api) == []
    for notice_id in OUTCOMES:
        assert api.get(f"{BASE}/notices/{notice_id}/preview", OFFICER).status_code == 403
        refused = send(api, notice_id, person)
        assert (refused.status_code, refused.json()["error"]["code"]) == (409, "workflow")


@pytest.mark.spec("DL-30")
@pytest.mark.operation("notices.send")
def test_the_credit_score_disclosure_is_not_oral(api):
    person = price_with_a_report(api)
    decide_ar18(api, OUTCOMES["N-13"])
    refused = send(api, "N-13", person, method="oral")
    assert (refused.status_code, refused.json()["error"]["code"]) == (403, "control")
    events = api.get(f"{BASE}/events", OFFICER).json()["items"]
    assert "risk_based_pricing_notice_sent" not in {event["event_type"] for event in events}
