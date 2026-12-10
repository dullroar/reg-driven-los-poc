"""G-08 distinguishes inconsistent action state from missing HMDA analysis."""

import pytest

from los.clock import FixedClock
from los.db.connection import connect
from los.facts import FactStore
from tests.api.conftest import NOW
from tests.api.test_reports import COMPLIANCE, CR, OFFICER

APP = "s01-app-1"


def _withdraw(api):
    response = api.post(f"/applications/{APP}/withdraw", {}, OFFICER)
    assert response.status_code == 200, response.text


def _status(api, catalog, value):
    conn = connect(api.db)
    try:
        FactStore(conn, catalog, FixedClock(NOW)).set(
            "application",
            APP,
            "status",
            value,
            source="system_derived",
            collected_by="test",
            change_reason="test conflict",
        )
    finally:
        conn.close()


def _blockers(api):
    response = api.post("/reports/hmda/2027Q1/lock", {}, COMPLIANCE)
    assert response.status_code == 409, response.text
    return response.json()["error"]["blockers"]


def _application_number(api):
    response = api.get(f"/applications/{APP}", OFFICER)
    assert response.status_code == 200, response.text
    return response.json()["application_number"]


@pytest.mark.operation("hmda.lock")
@pytest.mark.spec("G-08")
def test_g08_lock_conflicting_final_action_names_disagreement(api, catalog):
    _withdraw(api)
    _status(api, catalog, "inquiry")
    blockers = _blockers(api)
    conflict = [item for item in blockers if item["code"] == "G08_ACTION_STATE_CONFLICT"]
    assert conflict, blockers
    assert _application_number(api) in conflict[0]["text"] and CR in conflict[0]["text"]
    assert "withdraw" in conflict[0]["text"].lower() and "inquiry" in conflict[0]["text"].lower()
    assert not any(item["code"] == "AR-08_MISSING" for item in blockers)


@pytest.mark.operation("hmda.lock")
@pytest.mark.spec("G-08")
def test_g08_lock_missing_ar08_names_request_and_next_act(api):
    _withdraw(api)
    blockers = _blockers(api)
    missing = [item for item in blockers if item["code"] == "AR-08_MISSING"]
    assert missing, blockers
    assert CR in missing[0]["text"] and _application_number(api) in missing[0]["text"]
    assert "run" in missing[0]["text"].lower() and "determination" in missing[0]["text"].lower()


@pytest.mark.operation("hmda.lock")
@pytest.mark.spec("G-08")
def test_g08_lock_terminal_action_without_date_is_unverified(api, catalog):
    _status(api, catalog, "withdrawn")
    conn = connect(api.db)
    try:
        FactStore(conn, catalog, FixedClock(NOW)).set(
            "application", APP, "action_taken", "withdrawn", source="system_derived", collected_by="test"
        )
    finally:
        conn.close()
    blockers = _blockers(api)
    unverified = [item for item in blockers if item["code"] == "G08_ACTION_UNVERIFIED"]
    assert unverified and "No valid final action date" in unverified[0]["text"], blockers
    assert not any(item["code"] == "AR-08_MISSING" for item in blockers)


@pytest.mark.operation("hmda.lock")
@pytest.mark.spec("G-08")
def test_g08_lock_action_in_another_quarter_is_not_required(api):
    _withdraw(api)
    response = api.post("/reports/hmda/2027Q2/lock", {}, COMPLIANCE)
    assert response.status_code == 200, response.text
