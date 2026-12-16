"""D21 selects the committee period at the recorded final disposition."""

import json
import shutil
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import los.params
import los.services.review  # noqa: F401 - register the real committee event
import los.suite_data
from los.clock import INSTITUTION_ZONE
from los.retention import Record, disposal_date
from los.rules.base import RuleContext
from los.rules.sources import DatabaseSource
from los.suite_data import _canonical, _sha, verify_release
from los.workflow.events import record_event

ROOT = Path(__file__).resolve().parents[1]
KEY = "lender.d21.committee_disposition_years"
ARGS = {"unit": "year", "selector": "event_date", "value_type": "integer"}
APP = "APP-D21"
RECORD = Record("R1", "document", APP, ("credit_review_file",))


def at(year, month, day, hour=10):
    return datetime(year, month, day, hour, tzinfo=ZoneInfo(INSTITUTION_ZONE))


def setup(rt):
    rt.clock.set(at(2028, 1, 1))
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, at(2026, 1, 1).isoformat())
    )


def decision(rt, when):
    record_event(
        rt,
        APP,
        "committee_decision_made",
        by="u1",
        occurred_at=when,
        payload={"upheld": True, "reasons": ["fictional"], "decided_by": ["u1"]},
    )


def context(rt, day):
    return RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), day)


@pytest.mark.spec("082", "RR-1", "RR-2")
def test_checked_adoption_and_real_event_dates(rt):
    setup(rt)
    assert disposal_date(rt, RECORD) is None
    before = context(rt, date(2027, 3, 2)).policy_adoption(KEY, **ARGS)
    assert (before.status, before.first_row_id, before.first_start, before.source) == (
        "before_adoption",
        "d21-committee-disposition-years",
        "2027-03-03",
        "D21",
    )
    decision(rt, at(2027, 3, 2))
    assert disposal_date(rt, RECORD) == date(2034, 3, 2)
    active = context(rt, date(2027, 3, 3)).policy_adoption(KEY, **ARGS)
    assert active.status == "active"
    assert (active.selected.row_id, active.selected.value, active.selected.source) == (
        "d21-committee-disposition-years",
        7,
        "D21",
    )
    assert active.selected.bundle_id == before.bundle_id
    decision(rt, at(2027, 3, 3))
    assert disposal_date(rt, RECORD) == date(2034, 3, 3)


@pytest.mark.spec("082")
def test_unbound_legacy_and_bad_binding_are_distinct(rt):
    setup(rt)
    decision(rt, at(2027, 3, 3))
    parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release").fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", ("a" * 64, "{}", parameters))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id = ?", ("a" * 64,))
    assert context(rt, date(2027, 3, 3)).binding_status() == "review"
    assert disposal_date(rt, RECORD) is None
    rt.conn.execute("DELETE FROM rdd_binding")
    assert context(rt, date(2027, 3, 3)).binding_status() == "legacy"
    assert disposal_date(rt, RECORD) == date(2034, 3, 3)


@pytest.mark.spec("082", "RR-2")
def test_future_event_and_holds_keep_the_record(rt):
    setup(rt)
    decision(rt, at(2028, 1, 2))
    assert disposal_date(rt, RECORD) is None
    rt.clock.set(at(2028, 1, 3))
    assert disposal_date(rt, RECORD) == date(2035, 1, 2)
    record_event(rt, APP, "legal_hold_placed", by="u1", occurred_at=at(2028, 1, 3))
    assert disposal_date(rt, RECORD) is None
    record_event(rt, APP, "legal_hold_released", by="u1", occurred_at=at(2028, 1, 3, 11))
    record_event(rt, APP, "investigation_opened", by="u1", occurred_at=at(2028, 1, 3, 12))
    assert disposal_date(rt, RECORD) is None


@pytest.mark.spec("082")
def test_rewound_clock_does_not_see_later_recorded_disposition(rt):
    setup(rt)
    decision(rt, at(2027, 3, 3))
    rt.clock.set(at(2027, 4, 1))
    assert disposal_date(rt, RECORD) is None
    rt.clock.set(at(2028, 1, 1))
    assert disposal_date(rt, RECORD) == date(2034, 3, 3)


@pytest.mark.spec("082", "RR-1")
@pytest.mark.parametrize(
    "replacement, legacy_date",
    [("until_disposition,final_disposition", date(2029, 4, 3)), ("years,notification", date(2034, 3, 3))],
)
def test_changed_committee_row_cannot_bypass_current_hold(rt, tmp_path, replacement, legacy_date):
    setup(rt)
    decision(rt, at(2027, 3, 3))
    notice = at(2027, 3, 3)
    record_event(rt, APP, "EV-11", by="u1", occurred_at=notice, payload={"received_at": notice.isoformat()})
    raw = (rt.reference_dir / "retention_rules.csv").read_text()
    original = "credit_review_file,retention_policy_years_after_payoff,years,final_disposition"
    assert original in raw
    changed = "credit_review_file,retention_policy_years_after_payoff," + replacement
    (tmp_path / "retention_rules.csv").write_text(raw.replace(original, changed))
    rt.reference_dir = tmp_path
    combined = Record("R5", "document", APP, ("credit_review_file", "ecoa_consumer"))
    assert disposal_date(rt, combined) is None
    parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release").fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", ("a" * 64, "{}", parameters))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id = ?", ("a" * 64,))
    assert disposal_date(rt, combined) is None
    rt.conn.execute("DELETE FROM rdd_binding")
    assert disposal_date(rt, combined) == legacy_date


@pytest.mark.spec("RR-1", "RR-2")
def test_longer_legal_class_and_open_review_remain_in_force(rt):
    setup(rt)
    decision(rt, at(2027, 3, 3))
    notice = at(2034, 1, 1)
    record_event(rt, APP, "EV-11", by="u1", occurred_at=notice, payload={"received_at": notice.isoformat()})
    combined = Record("R4", "document", APP, ("credit_review_file", "ecoa_consumer"))
    assert disposal_date(rt, combined) == date(2036, 2, 1)
    rt.conn.execute(
        "INSERT INTO fact (entity, entity_id, attribute, value, source, collected_at, collected_by, "
        "verification_status) "
        "VALUES ('application', ?, 'status', 'under_review', 'seed', ?, 'u1', 'unverified')",
        (APP, at(2028, 1, 1).isoformat()),
    )
    assert disposal_date(rt, combined) is None


def synthetic_release(rt, root, monkeypatch, value="8", *, key=KEY):
    shutil.copy2(ROOT / "suite.lock.json", root / "suite.lock.json")
    shutil.copytree(ROOT / "suite_data", root / "suite_data")
    manifest_path = root / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for name in ("config/lending.json", "projections/los.json"):
        path = root / "suite_data" / name
        data = json.loads(path.read_bytes())
        next(item for item in data["settings"] if item["key"] == key)["rows"][0]["value"] = value
        raw = _canonical(data)
        path.write_bytes(raw)
        entry = next(item for item in manifest["core"]["files"] if item["path"] == name)
        entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    raw = _canonical(manifest)
    manifest_path.write_bytes(raw)
    lock_path = root / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(raw))
    lock_path.write_bytes(_canonical(lock))
    verify_release(root)
    parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release").fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), parameters))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id = ?", (bundle,))
    monkeypatch.setattr(los.params, "__file__", str(root / "src/los/params.py"))
    monkeypatch.setattr(los.suite_data, "__file__", str(root / "src/los/suite_data.py"))
    return bundle


@pytest.mark.spec("082", "RR-1")
def test_verified_policy_mutation_keeps_separate_ownership_and_longest_floor(rt, tmp_path, monkeypatch):
    setup(rt)
    decision(rt, at(2027, 3, 3))
    record_event(rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 4))
    record_event(rt, APP, "loan_ownership_ended", by="u1", occurred_at=at(2030, 1, 10))
    ownership = Record("R2", "document", APP, ("origination_snapshot",))
    both = Record("R3", "document", APP, ("credit_review_file", "origination_snapshot"))
    assert disposal_date(rt, RECORD) == date(2034, 3, 3)
    assert disposal_date(rt, ownership) == date(2037, 1, 10)
    bundle = synthetic_release(rt, tmp_path, monkeypatch)
    selected = context(rt, date(2027, 3, 3)).policy_adoption(KEY, **ARGS).selected
    assert selected.bundle_id == bundle and selected.value == 8
    assert disposal_date(rt, RECORD) == date(2035, 3, 3)
    assert disposal_date(rt, ownership) == date(2037, 1, 10)
    assert disposal_date(rt, both) == date(2037, 1, 10)
    path = tmp_path / "suite_data/config/lending.json"
    path.write_bytes(path.read_bytes() + b" ")
    assert disposal_date(rt, RECORD) is None


@pytest.mark.spec("082")
@pytest.mark.parametrize("year, expected", [(9992, date(9999, 1, 1)), (9993, None)])
def test_last_representable_year_in_current_and_legacy_paths(rt, year, expected):
    setup(rt)
    rt.clock.set(at(year, 1, 1))
    decision(rt, at(year, 1, 1))
    assert disposal_date(rt, RECORD) == expected
    rt.conn.execute("DELETE FROM rdd_binding")
    assert disposal_date(rt, RECORD) == expected


@pytest.mark.spec("082")
def test_unrepresentable_checked_and_historical_dates_keep(rt, tmp_path, monkeypatch):
    setup(rt)
    decision(rt, at(2027, 3, 3))
    synthetic_release(rt, tmp_path, monkeypatch, value="1000000000")
    assert context(rt, date(2027, 3, 3)).policy_adoption(KEY, **ARGS).selected.value == 1000000000
    assert disposal_date(rt, RECORD) is None
    rt.clock.set(at(9999, 1, 1))
    decision(rt, at(9999, 1, 1))
    assert disposal_date(rt, RECORD) is None
    rt.conn.execute("DELETE FROM rdd_binding")
    assert disposal_date(rt, RECORD) is None
