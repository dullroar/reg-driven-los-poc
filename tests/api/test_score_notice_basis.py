"""Evidence for each consumer's score notice is explicit and request scoped."""

import pytest

from los.operations import open_session
from los.services.score_notice_basis import resolve
from los.workflow.events import record_event
from tests.api.conftest import NOW
from tests.api.test_decisions import APP, OFFICER, PARTY, REQUEST, determine, pulled_report
from tests.api.test_score_notices import decide_ar18

PATH = f"/applications/{APP}/score-notice-basis"


def submit(api, evidence, party=PARTY):
    return api.post(PATH, {"credit_request_id": REQUEST, "party_id": party, "evidence": evidence}, OFFICER)


@pytest.mark.spec("AR-18", "DL-30")
@pytest.mark.operation("score_notice_basis.record")
def test_f_requires_independent_evidence_and_a_grant(api):
    determine(api.db, "AR-18", "notice_required", subject=REQUEST)
    evidence = {
        "route": "f",
        "regular_scores": True,
        "regular_disclosures": True,
        "regular_agency": "Example Agency",
        "regular_agency_no_score": True,
        "other_agency_score_obtained": False,
        "score_requested_at": "2026-03-01T10:00:00+00:00",
        "agency_responded_at": "2026-03-01T10:01:00+00:00",
    }
    assert submit(api, evidence).json()["basis"]["route"] == "review"
    with open_session(api.db) as rt:
        rt.conn.execute(
            "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES ('D-S07', ?, ?, ?)",
            (APP, rt.clock.now().isoformat(), OFFICER),
        )
        rt.store.set("credit_decision", "D-S07", "decision", "approve", source="seed", collected_by=OFFICER)
        record_event(rt, APP, "EV-10", by=OFFICER, payload={"decision_id": "D-S07", "approved_request_ids": [REQUEST]})
    result = submit(api, evidence)
    assert result.status_code == 200, result.text
    assert result.json()["basis"]["route"] == "n13_f"
    with open_session(api.db) as rt:
        now = rt.clock.now().isoformat()
        rt.conn.execute(
            "INSERT INTO credit_report (id, party_id, created_at, created_by) VALUES ('OTHER-R', ?, ?, ?)",
            (PARTY, now, OFFICER),
        )
        rt.conn.execute(
            "INSERT INTO credit_score (id, credit_report_id, created_at, created_by) "
            "VALUES ('OTHER-S', 'OTHER-R', ?, ?)",
            (now, OFFICER),
        )
        rt.store.set("credit_report", "OTHER-R", "cra_name", "Other Agency", source="seed", collected_by=OFFICER)
        assert resolve(rt, APP, REQUEST, PARTY).route == "review"
    assert submit(api, {**evidence, "other_agency_score_obtained": True}).json()["basis"]["route"] == "review"
    missing = dict(evidence)
    del missing["other_agency_score_obtained"]
    assert submit(api, missing).json()["basis"]["route"] == "review"
    with open_session(api.db) as rt:
        assert resolve(rt, APP, REQUEST, "not-a-borrower").route == "review"


@pytest.mark.spec("AR-18")
@pytest.mark.operation("score_notice_basis.record")
def test_rejects_other_consumer_and_unknown_fields(api):
    assert submit(api, {"route": "n12"}, party="unknown").status_code == 422
    assert submit(api, {"route": "f", "invented": True}).status_code == 422


@pytest.mark.spec("AR-18", "DL-30")
@pytest.mark.operation("score_notice_basis.record")
def test_per_person_score_and_report_only_routes(api):
    report, score = pulled_report(api, "000-00-0655")
    with open_session(api.db) as rt:
        party = rt.conn.execute("SELECT party_id FROM credit_report WHERE id = ?", (report,)).fetchone()[0]
    decide_ar18(api, "notice_required")
    evidence = {
        "route": "n12",
        "report_id": report,
        "score_id": score,
        "provider": "Example Agency",
        "score_used": True,
    }
    first = submit(api, evidence, party).json()
    assert first["basis"]["route"] == "n12_score"
    assert submit(api, evidence, party).json()["event_id"] == first["event_id"]
    assert submit(api, evidence, PARTY).status_code == 422
    no_score = {"route": "n12", "report_id": report, "score_used": False}
    assert submit(api, no_score, party).json()["basis"]["route"] == "n12_no_score"
    with open_session(api.db) as rt:
        assert resolve(rt, APP, REQUEST, PARTY).route == "review"


@pytest.mark.spec("AR-18", "DL-30")
@pytest.mark.operation("score_notice_basis.record", "notices.send", "notices.record_receipt", "notices.communication")
def test_f_send_and_receipt_without_approval_communication(api):
    determine(api.db, "AR-18", "notice_required", subject=REQUEST)
    with open_session(api.db) as rt:
        rt.conn.execute(
            "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES ('D-F', ?, ?, ?)",
            (APP, rt.clock.now().isoformat(), OFFICER),
        )
        rt.store.set("credit_decision", "D-F", "decision", "approve", source="seed", collected_by=OFFICER)
        record_event(rt, APP, "EV-10", by=OFFICER, payload={"decision_id": "D-F", "approved_request_ids": [REQUEST]})
    evidence = {
        "route": "f",
        "regular_scores": True,
        "regular_disclosures": True,
        "regular_agency": "Example Agency",
        "regular_agency_no_score": True,
        "other_agency_score_obtained": False,
        "score_requested_at": NOW.isoformat(),
        "agency_responded_at": NOW.isoformat(),
    }
    recorded = submit(api, evidence)
    assert recorded.status_code == 200, recorded.text
    assert recorded.json()["basis"]["route"] == "n13_f"
    sent = api.post(
        f"/applications/{APP}/notices/N-13/send",
        {
            "credit_request_id": REQUEST,
            "recipient_party_id": PARTY,
            "method": "us_mail",
        },
        OFFICER,
    )
    assert sent.status_code == 200, sent.text
    (communication_id,) = sent.json()["communication_ids"]
    receipt = api.post(
        f"/communications/{communication_id}/receipt",
        {
            "received_on": NOW.date().isoformat(),
            "evidence": "actual",
            "receipt_note": "Delivered in person.",
        },
        OFFICER,
    )
    assert receipt.status_code == 200, receipt.text
    communication = api.get(f"/communications/{communication_id}", OFFICER).json()
    assert communication["recipient_party_id"] == PARTY
    assert communication["data_snapshot"]["score_notice_route"] == "n13_f"
    assert communication["received_at"] == receipt.json()["received_at"]
    with open_session(api.db) as rt:
        from los.deadlines.score_delivery import matching_stop
        from los.deadlines.score_duties import active_duties, registered_duties

        duty = next(d for d in active_duties(rt, APP) if d.party_id == PARTY and d.request_id == REQUEST)
        assert matching_stop(rt, APP, duty, registered_duties(rt, APP)) is not None


@pytest.mark.parametrize("first_before", [False, True])
def test_f_open_end_first_transaction_uses_recorded_order(api, first_before):
    from los.deadlines.score_delivery import matching_stop
    from los.deadlines.score_duties import active_duties, registered_duties
    from tests.api.test_decisions import set_fact

    set_fact(api.db, "credit_request", REQUEST, "credit_form", "open_end")
    determine(api.db, "AR-18", "notice_required", subject=REQUEST)
    with open_session(api.db) as rt:
        now = rt.clock.now()
        rt.conn.execute(
            "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES ('D-F-OPEN', ?, ?, ?)",
            (APP, now.isoformat(), OFFICER),
        )
        rt.store.set("credit_decision", "D-F-OPEN", "decision", "approve", source="seed", collected_by=OFFICER)
        record_event(
            rt, APP, "EV-10", by=OFFICER, payload={"decision_id": "D-F-OPEN", "approved_request_ids": [REQUEST]}
        )
        rt.conn.execute(
            "INSERT INTO loan (id, credit_request_id, created_at, created_by) VALUES ('F-LOAN', ?, ?, ?)",
            (REQUEST, now.isoformat(), OFFICER),
        )
    evidence = {
        "route": "f",
        "regular_scores": True,
        "regular_disclosures": True,
        "regular_agency": "Example Agency",
        "regular_agency_no_score": True,
        "other_agency_score_obtained": False,
        "score_requested_at": NOW.isoformat(),
        "agency_responded_at": NOW.isoformat(),
    }
    assert submit(api, evidence).json()["basis"]["route"] == "n13_f"
    if first_before:
        with open_session(api.db) as rt:
            record_event(rt, APP, "EV-17", by=OFFICER, payload={"loan_id": "F-LOAN"})
    sent = api.post(
        f"/applications/{APP}/notices/N-13/send",
        {"credit_request_id": REQUEST, "recipient_party_id": PARTY, "method": "us_mail"},
        OFFICER,
    )
    assert sent.status_code == (403 if first_before else 200), sent.text
    if not first_before:
        with open_session(api.db) as rt:
            record_event(rt, APP, "EV-17", by=OFFICER, payload={"loan_id": "F-LOAN"})
            duty = next(d for d in active_duties(rt, APP) if d.party_id == PARTY)
            assert matching_stop(rt, APP, duty, registered_duties(rt, APP)) is not None
