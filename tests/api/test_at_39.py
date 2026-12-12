"""A16 scratch: one decision's score reason, narrative and report receipt."""

import pytest

from tests.api.test_decisions import APP, OFFICER, REQUEST, UW1, set_status
from tests.api.test_scorecard import pull, scored


@pytest.mark.spec("AT-39")
def test_at39_one_decision_report_reason_narrative_and_fig(api, db_path):
    report_id = pull(api, db_path, "000-00-0640")
    set_status(db_path, "underwriting")
    response = api.post(
        f"/applications/{APP}/underwriting/narrative", {"credit_narrative": "Analyst's reasoned review."}, UW1
    )
    assert response.status_code == 200, response.text
    decided = scored(api, "deny")
    assert decided.status_code == 200, decided.text
    decision_id = decided.json()["decision_id"]
    decision = api.get(f"/applications/{APP}/decision", UW1).json()
    assert decision["decision_id"] == decision_id
    reasons = decision["reasons"]
    assert [(r["rank"], r["code"]) for r in reasons] == [
        (1, "recent_delinquency"),
        (2, "high_revolving_use"),
        (3, "many_balances"),
        (4, "recent_inquiries"),
    ]
    assert report_id in [r["credit_report_id"] for r in decision["credit_reports_used"]]
    narrative = api.get(f"/entities/credit_decision/{decision_id}/facts/credit_narrative/history", UW1).json()["items"][
        -1
    ]
    assert narrative["source"] == "staff_observed" and narrative["collected_by"] == UW1
    events = api.get(f"/applications/{APP}/events", OFFICER).json()["items"]
    assert any(
        e["event_type"] == "credit_report_received" and e["payload"]["credit_report_id"] == report_id for e in events
    )
    assert any(
        e["event_type"] == "EV-10"
        and e["payload"].get("decision_id") == decision_id
        and REQUEST in e["payload"].get("affected_request_ids", [])
        for e in events
    )
    preview = api.get(f"/applications/{APP}/notices/N-01/preview", OFFICER)
    assert preview.status_code == 200, preview.text
    assert "The balances on revolving accounts are high in relation to the limits" in preview.json()["text"]
    assert api.post(f"/applications/{APP}/determinations/run", {}, OFFICER).status_code == 200
    quarter = api.get("/reports/hmda/2027Q1", "u-comp")
    assert quarter.status_code == 200, quarter.text
    row = next(r for r in quarter.json()["rows"] if r["credit_request_id"] == REQUEST)
    assert row["fig_values"]["68"] == ["3", ""]
