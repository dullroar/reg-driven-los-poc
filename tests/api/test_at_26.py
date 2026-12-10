"""AT-26: one lock reports independent conflict and missing analysis."""

from datetime import date

import pytest

from los.clock import FixedClock
from los.db.connection import connect
from los.facts import FactStore
from tests.api.conftest import NOW
from tests.api.test_hmda_lock_decisions import COMPLIANCE as COMPLIANCE_USER
from tests.api.test_hmda_lock_decisions import OFFICER


@pytest.mark.spec("AT-26")
def test_at26_combined_denial_conflict_and_distinct_missing_ar08(api, catalog, tmp_path):
    app, request = "s01-app-1", "s01-cr-1"
    connection = connect(api.db)
    try:
        store = FactStore(connection, catalog, FixedClock(NOW))
        store.set("application", app, "action_taken", "denied", source="system_derived", collected_by="test")
        store.set(
            "application", app, "action_taken_date", date(2027, 2, 10), source="system_derived", collected_by="test"
        )
        store.set(
            "application",
            app,
            "status",
            "inquiry",
            source="system_derived",
            collected_by="test",
            change_reason="negative fixture",
        )
    finally:
        connection.close()
    from pathlib import Path
    from shutil import copytree

    from los.db.loader import load_seed
    from los.operations import open_session

    seed = tmp_path / "seed"
    copytree(Path.cwd() / "data/seed/s09-hmda-home", seed / "s09-hmda-home")
    with open_session(api.db) as rt:
        load_seed(rt.conn, rt.catalog, rt.store, seed)
    other, other_request = "s09-app-1", "s09-cr-1"
    with open_session(api.db) as rt:
        rt.conn.execute(
            "UPDATE determination SET superseded_at=? WHERE rule_id='AR-08' AND subject_id=? AND superseded_at IS NULL",
            (NOW.isoformat(), other_request),
        )
        rt.conn.commit()
        assert (
            rt.conn.execute(
                "SELECT COUNT(*) FROM determination WHERE rule_id='AR-08' AND subject_id=? AND superseded_at IS NULL",
                (other_request,),
            ).fetchone()[0]
            == 0
        )
        from los.reports.hmda import classify_final_actions

        classifications = [
            (x.application_id, x.assessment, x.action, x.action_date) for x in classify_final_actions(rt, "2027Q1")
        ]
        assert any(x[0] == other for x in classifications), classifications
    refused = api.post("/reports/hmda/2027Q1/lock", {}, COMPLIANCE_USER)
    assert refused.status_code == 409, refused.text
    blockers = refused.json()["error"]["blockers"]
    first_num = api.get(f"/applications/{app}", OFFICER).json()["application_number"]
    other_num = api.get(f"/applications/{other}", OFFICER).json()["application_number"]
    conflict = [item for item in blockers if item["code"] == "G08_ACTION_STATE_CONFLICT"]
    missing = [item for item in blockers if item["code"] == "AR-08_MISSING"]
    assert any(
        request in item["text"] and first_num in item["text"] and "denied" in item["text"] and "inquiry" in item["text"]
        for item in conflict
    )
    assert any(other_request in item["text"] and (other_num or other) in item["text"] for item in missing), (
        blockers,
        other_num,
    )
    assert not any(other_request in item["text"] for item in conflict)
    assert not any(request in item["text"] for item in missing)
