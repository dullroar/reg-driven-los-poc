"""D14 locked correction uses its dated source without changing the stored register."""

import shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import los.suite_data
from los.clock import FixedClock
from los.db.connection import connect
from los.runtime import runtime_for
from tests.api.conftest import REFERENCE_DIR
from tests.api.test_b03_originator_recording import COMPLIANCE
from tests.api.test_rdd_originator import CORRECTIONS, setup_register, stored
from tests.api.test_reports import sql
from tests.review.test_d15_policy_release import bind_modified

ROOT = Path(__file__).resolve().parents[2]
KEY = "lender.d14.locked_amendment"


def _day(api, day):
    sql(api, "UPDATE app_setting SET value=? WHERE key='demo_now'", (f"{day}T09:00:00-06:00",))


@pytest.mark.parametrize("day", ["2027-03-02", "2027-03-03"])
def test_historic_and_active_locked_proposal_preserve_original(api, catalog, day):
    body = setup_register(api, catalog, locked=True)
    before = stored(api)
    _day(api, day)
    result = api.post(CORRECTIONS, body, COMPLIANCE)
    assert result.status_code == 200, result.text
    assert result.json()["disposition"] == "pending_locked"
    assert stored(api) == before
    # A retry returns the existing immutable proposal; it is not a new policy act.
    sql(api, "DELETE FROM rdd_binding")
    assert api.post(CORRECTIONS, body, COMPLIANCE).json() == result.json()
    assert stored(api) == before


@pytest.mark.parametrize("kind", ["changed", "missing", "unbound"])
def test_new_locked_proposal_holds_when_policy_is_unavailable(api, catalog, tmp_path, monkeypatch, kind):
    body = setup_register(api, catalog, locked=True)
    before = stored(api)
    _day(api, "2027-03-04")
    if kind == "changed":
        conn = connect(api.db)
        try:
            rt = runtime_for(
                conn, catalog, FixedClock(datetime(2027, 3, 4, 9, tzinfo=ZoneInfo("America/Chicago"))), REFERENCE_DIR
            )
            bind_modified(rt, tmp_path, monkeypatch, key=KEY, action="changed")
        finally:
            conn.close()
    elif kind == "missing":
        shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
        shutil.copytree(ROOT / "suite_data", tmp_path / "suite_data")
        (tmp_path / "suite_data/projections/los.json").unlink()
        monkeypatch.setattr(los.suite_data, "__file__", str(tmp_path / "src/los/suite_data.py"))
    else:
        sql(api, "DELETE FROM rdd_binding")
    result = api.post(CORRECTIONS, body, COMPLIANCE)
    assert result.status_code == 409, result.text
    assert "locked-amendment policy" in result.json()["error"]["message"]
    assert stored(api) == before
    assert sql(api, "SELECT count(*) FROM hmda_originator_correction", fetch=True)[0][0] == 0


def test_unrelated_open_correction_does_not_use_locked_policy(api, catalog, tmp_path, monkeypatch):
    body = setup_register(api, catalog, locked=False)
    before = stored(api)
    _day(api, "2027-03-04")
    conn = connect(api.db)
    try:
        rt = runtime_for(
            conn, catalog, FixedClock(datetime(2027, 3, 4, 9, tzinfo=ZoneInfo("America/Chicago"))), REFERENCE_DIR
        )
        bind_modified(rt, tmp_path, monkeypatch, key=KEY, action="changed")
    finally:
        conn.close()
    result = api.post(CORRECTIONS, body, COMPLIANCE)
    assert result.status_code == 200, result.text
    assert result.json()["disposition"] == "applied"
    assert stored(api) != before
