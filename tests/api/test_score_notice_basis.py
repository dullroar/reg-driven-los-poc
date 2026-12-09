"""Evidence for each consumer's score notice is explicit and request scoped."""

import pytest

from los.operations import open_session
from los.services.score_notice_basis import resolve
from los.workflow.events import record_event
from tests.api.test_decisions import APP, OFFICER, PARTY, REQUEST, determine, pulled_report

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
            "INSERT INTO credit_decision (id, application_id, created_at) VALUES ('D-S07', ?, ?)",
            (APP, rt.clock.now().isoformat()),
        )
        rt.store.set("credit_decision", "D-S07", "decision", "approve", source="observed", collected_by=OFFICER)
        record_event(rt, APP, "EV-10", by=OFFICER, payload={"decision_id": "D-S07", "approved_request_ids": [REQUEST]})
    result = submit(api, evidence)
    assert result.status_code == 200, result.text
    assert result.json()["basis"]["route"] == "n13_f"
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
    determine(api.db, "AR-18", "notice_required", subject=REQUEST)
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
