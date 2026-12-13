"""Processing eligibility responds to current facts at the offer and closing gates."""

import json

import pytest

from los.operations import open_session


@pytest.mark.operation("facts.record")
@pytest.mark.spec("AR-11", "G-03", "G-05")
def test_processing_fact_edit_is_seen_without_a_determination_rerun(api):
    allocation = "/entities/purpose_allocation/s01-pa-1/facts"
    body = {"source": "staff_observed", "change_reason": "Review processing operation"}
    response = api.post(
        allocation,
        {**body, "values": {"use_of_proceeds": "processing_marketing", "borrower_regularly_produces_throughput": "Y"}},
        "u-officer",
    )
    assert response.status_code == 200, response.text
    with open_session(api.db) as rt:
        rt.conn.execute(
            "UPDATE determination SET superseded_at = 'x' WHERE rule_id = 'AR-11' AND subject_id = ?", ("s01-app-1",)
        )
        cursor = rt.conn.execute(
            "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, "
            "missing_facts, facts_read, params_read, outcomes_read, rationale, cites, evaluated_at) "
            "VALUES ('AR-11', '1', 'application', ?, 'full_time', ?, '[]', '{}', '{}', '{}', '', '[]', ?)",
            ("s01-app-1", json.dumps({"purpose_allocation_ids_outside_scope": []}), rt.clock.now().isoformat()),
        )
        determination_id = cursor.lastrowid

    def codes(gate):
        response = api.get(f"/applications/s01-app-1/gates/{gate}", "u-officer", decision="approve")
        assert response.status_code == 200, response.text
        return {item["code"] for item in response.json()["blockers"]}

    assert "G03_AR11_OUTSIDE_SCOPE" not in codes("G-03")
    assert "G05_AR11_OUTSIDE_SCOPE" not in codes("G-05")
    changed = api.post(allocation, {**body, "values": {"borrower_regularly_produces_throughput": "N"}}, "u-officer")
    assert changed.status_code == 200, changed.text
    assert "G03_AR11_OUTSIDE_SCOPE" in codes("G-03")
    assert "G05_AR11_OUTSIDE_SCOPE" in codes("G-05")
    items = api.get("/applications/s01-app-1/determinations", "u-officer").json()["items"]
    current = next(item for item in items if item["rule_id"] == "AR-11")
    assert current["determination_id"] == determination_id
