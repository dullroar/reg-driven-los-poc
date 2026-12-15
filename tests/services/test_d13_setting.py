"""The daily institution-year operation uses its dated, authenticated D13 row."""

import shutil
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import los.suite_data
from los.clock import FixedClock
from los.services.daily import run_daily
from tests.review.test_d15_policy_release import bind_modified

ROOT = Path(__file__).resolve().parents[2]
KEY = "lender.d13.institution_year_job"


def _setup(rt, year=2027):
    rt.clock = FixedClock(datetime(2028, 1, 3, 9, tzinfo=ZoneInfo("America/Chicago")))
    rt.store.clock = rt.clock
    rt.conn.execute(
        "INSERT INTO originating_institution (id, created_at, created_by) VALUES (?, ?, ?)",
        ("fictional-d13", "2027-03-03T00:00:00Z", "fixture"),
    )
    rt.conn.execute(
        "INSERT INTO hmda_year_scope VALUES (?, ?, ?, ?, ?, ?)",
        ("fictional-d13", year, "reporter", "Synthetic D13 scope", "2027-03-03", "fixture"),
    )


def _events(rt):
    return rt.conn.execute("SELECT * FROM hmda_year_event WHERE institution_id='fictional-d13'").fetchall()


def test_daily_job_selects_effective_year_end_and_is_idempotent(rt):
    _setup(rt)
    first = run_daily(rt)
    (event,) = _events(rt)
    assert event["effective_date"] == "2027-12-31"
    assert event["occurred_at"].startswith("2028-01-03")
    assert first.hmda_year_policy_review == 0
    assert run_daily(rt).hmda_year_policy_review == 0
    assert len(_events(rt)) == 1
    assert rt.conn.execute("SELECT count(*) FROM hmda_year_submission").fetchone()[0] == 0


@pytest.mark.parametrize("kind", ["changed", "missing", "unbound"])
def test_daily_job_holds_changed_or_missing_policy_but_runs_other_work(rt, tmp_path, monkeypatch, kind):
    _setup(rt)
    if kind == "changed":
        bind_modified(rt, tmp_path, monkeypatch, key=KEY, action="changed")
    elif kind == "missing":
        shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
        shutil.copytree(ROOT / "suite_data", tmp_path / "suite_data")
        (tmp_path / "suite_data/projections/los.json").unlink()
        monkeypatch.setattr(los.suite_data, "__file__", str(tmp_path / "src/los/suite_data.py"))
    else:
        rt.conn.execute("DELETE FROM rdd_binding")
    summary = run_daily(rt)
    assert summary.today == date(2028, 1, 3)
    assert summary.hmda_year_policy_review == 1
    assert not _events(rt)


def test_historical_event_does_not_retroactively_apply_later_adoption(rt):
    _setup(rt, year=2026)
    assert run_daily(rt).hmda_year_policy_review == 0
    assert _events(rt)[0]["effective_date"] == "2026-12-31"
