"""Bind separately recorded withdrawal receipt and effect to the dated D04 policy."""

import shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import los.suite_data
from los.clock import FixedClock
from los.operations.registry import call_operation
from los.review.esign import _withdrawal
from tests.notices.test_send import app_rt  # noqa: F401
from tests.review.test_d15_policy_release import bind_modified

ROOT = Path(__file__).resolve().parents[2]
KEY = "lender.d04.separate_receipt_effect"
ZONE = ZoneInfo("America/Chicago")


def _record(rt, day):
    rt.clock = FixedClock(datetime(2027, 3, day, 10, tzinfo=ZONE))
    rt.store.clock = rt.clock
    rt.conn.execute(
        "INSERT INTO app_user (user_id,display_name,roles) VALUES (?, ?, ?)",
        ("d04-officer", "Synthetic officer", '["loan_officer"]'),
    )
    received = datetime(2027, 3, day, 9, tzinfo=ZONE)
    effective = received.replace(minute=5)
    result = call_operation(
        rt,
        "d04-officer",
        "notices.record_electronic_evidence",
        path={"application_id": "APP1"},
        body={
            "party_id": "P1",
            "kind": "withdrawal",
            "occurred_at": received.isoformat(),
            "evidence": {
                "reference": "Synthetic withdrawal",
                "notice_ids": ["N-08-LE"],
                "received_at": received.isoformat(),
                "effective_at": effective.isoformat(),
            },
        },
    )
    assert result.ok, result.data
    return received, effective, result.data["evidence_id"]


def _project(rt, received, *, party="P1", notice="N-08-LE"):
    case, evidence = {}, []
    _withdrawal(
        rt,
        "APP1",
        party,
        notice,
        received.replace(hour=8),
        rt.clock.now(),
        case,
        lambda *args, **kwargs: evidence.append((args, kwargs)),
    )
    return case, evidence


@pytest.mark.parametrize("day", [1, 4])
def test_historic_and_active_recorded_withdrawal_keep_distinct_times(app_rt, day):  # noqa: F811
    received, effective, _ = _record(app_rt, day)
    from los.review.esign import _withdrawal_policy
    from los.suite_data import read_los_policy_adoption

    assert _withdrawal_policy(app_rt, received), read_los_policy_adoption(
        app_rt.conn, KEY, received.date(), unit="none", selector="receipt_date", value_type="text"
    )
    case, evidence = _project(app_rt, received)
    assert case["withdrawal"] == {
        "withdrew": True,
        "received_date": received.date().isoformat(),
        "effective_date": effective.date().isoformat(),
    }
    assert evidence[1][0][2] == received and evidence[2][0][2] == effective
    assert _project(app_rt, received, party="P2")[0] == {}
    assert _project(app_rt, received, notice="N-08-CD")[0] == {}


@pytest.mark.parametrize("kind", ["changed", "missing", "unbound"])
def test_changed_or_missing_policy_withholds_only_projection(app_rt, tmp_path, monkeypatch, kind):  # noqa: F811
    received, _, evidence_id = _record(app_rt, 4)
    assert "withdrawal" in _project(app_rt, received)[0]
    if kind == "changed":
        bind_modified(app_rt, tmp_path, monkeypatch, key=KEY, action="changed")
    elif kind == "missing":
        shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
        shutil.copytree(ROOT / "suite_data", tmp_path / "suite_data")
        (tmp_path / "suite_data/projections/los.json").unlink()
        monkeypatch.setattr(los.suite_data, "__file__", str(tmp_path / "src/los/suite_data.py"))
    else:
        app_rt.conn.execute("DELETE FROM rdd_binding")
    assert _project(app_rt, received) == ({}, [])
    assert (
        app_rt.conn.execute(
            "SELECT count(*) FROM electronic_delivery_evidence WHERE evidence_id=? AND kind='withdrawal'",
            (evidence_id,),
        ).fetchone()[0]
        == 1
    )
