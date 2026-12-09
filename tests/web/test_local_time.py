"""Local screen times preserve instants and do not move calendar dates."""

from datetime import datetime
from types import SimpleNamespace

import pytest

from los.db.connection import connect
from los.operations.local_time import local_date, local_display, local_field, local_instant, wall_instant
from los.web.forms import fields_for
from los.web.routes.applications import plain
from los.web.routes.reports import _period
from tests.web.conftest import sign_in


def test_the_same_instant_displays_the_same_local_day_and_time():
    expected = "2026-12-31 18:30 CST (UTC-06:00)"
    assert local_display("2027-01-01T00:30:00Z") == expected
    assert local_display("2026-12-31T19:30:00-05:00") == expected
    assert local_date("2027-01-01T00:30:00Z") == "2026-12-31"
    assert local_date("2027-01-01") == "2027-01-01"
    assert local_display("2027-07-01T12:00:00Z") == "2027-07-01 07:00 CDT (UTC-05:00)"


def test_the_repeated_hour_has_distinct_offsets():
    assert local_display("2027-11-07T06:30:00Z") == "2027-11-07 01:30 CDT (UTC-05:00)"
    assert local_display("2027-11-07T07:30:00Z") == "2027-11-07 01:30 CST (UTC-06:00)"
    with pytest.raises(ValueError, match="occurs twice"):
        wall_instant("2027-11-07", "01:30")
    assert wall_instant("2027-11-07", "01:30", "0").isoformat().endswith("-05:00")
    assert wall_instant("2027-11-07", "01:30", "1").isoformat().endswith("-06:00")
    with pytest.raises(ValueError, match="does not exist"):
        wall_instant("2027-03-14", "02:30")


def test_a_naive_timestamp_is_not_given_an_invented_offset():
    assert local_instant("2027-03-03T09:00:00") is None
    assert local_display("2027-03-03T09:00:00") is None
    assert local_field("2027-01-01T00:30:00Z") == "2026-12-31T18:30:00-06:00"
    description = {
        "attributes": [{"attribute": "received_at", "type": "Timestamp", "label": "Received", "obligation_class": "M"}]
    }
    facts = {"received_at": {"value": "2027-01-01T00:30:00Z"}}
    assert fields_for(description, facts)[0].value == "2026-12-31T18:30:00-06:00"


def test_rationale_instants_use_the_institution_zone():
    assert "2026-12-31 18:30 CST (UTC-06:00)" in plain("Recorded 2027-01-01T00:30:00Z.")
    assert "Time zone or date not recorded" in plain("Recorded 2027-01-01T00:30:00.")


def test_report_period_uses_local_clock_date(monkeypatch):
    monkeypatch.setattr(
        "los.web.routes.reports.operate",
        lambda *args: SimpleNamespace(ok=True, data={"now": "2027-01-01T00:30:00Z"}),
    )
    assert _period(None, "", "") == {"period_start": "2026-01-01", "period_end": "2026-12-31"}


def test_header_converts_clock_instant_across_midnight(client, db_path):
    conn = connect(db_path)
    try:
        conn.execute("UPDATE app_setting SET value = '2027-01-01T00:30:00Z' WHERE key = 'demo_now'")
    finally:
        conn.close()
    sign_in(client, "u-admin")
    page = client.get("/admin")
    assert "demonstration date: 2026-12-31 18:30 CST (UTC-06:00)" in page.text


def test_admin_clock_uses_target_season_and_refuses_unselected_fold(client, db_path):
    sign_in(client, "u-admin")
    result = client.post("/admin/clock", data={"action": "set", "date": "2027-07-01", "time": "09:00"})
    assert result.status_code == 303
    conn = connect(db_path)
    try:
        stored = conn.execute("SELECT value FROM app_setting WHERE key = 'demo_now'").fetchone()[0]
    finally:
        conn.close()
    assert datetime.fromisoformat(stored).isoformat().endswith("-05:00")
    assert "2027-07-01 09:00 CDT (UTC-05:00)" in client.get("/admin").text
    ambiguous = client.post("/admin/clock", data={"action": "set", "date": "2027-11-07", "time": "01:30"})
    assert ambiguous.status_code == 400 and "occurs twice" in ambiguous.text
    gap = client.post("/admin/clock", data={"action": "set", "date": "2027-03-14", "time": "02:30"})
    assert gap.status_code == 400 and "does not exist" in gap.text
    chosen = client.post("/admin/clock", data={"action": "set", "date": "2027-11-07", "time": "01:30", "fold": "1"})
    assert chosen.status_code == 303
    assert "2027-11-07 01:30 CST (UTC-06:00)" in client.get("/admin").text
