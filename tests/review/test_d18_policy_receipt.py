"""The D18 setting gates only already-recorded, consumer-scoped actual receipts."""

import shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

import los.suite_data
from los.clock import FixedClock
from los.deadlines.score_duties import active_duties
from los.notices.send import record_receipt, send_notice
from los.review.fcra import recipient_evidence
from los.workflow.events import events_of, record_event
from tests.deadlines.test_score_duty_regression import _deliver, _setup
from tests.review.test_d15_policy_release import bind_modified

ROOT = Path(__file__).resolve().parents[2]
KEY = "lender.d18.each_consumer_delivery"


def _fixture(rt, day):
    rt.clock = FixedClock(datetime(2027, 3, day, 10, tzinfo=ZoneInfo("America/Chicago")))
    rt.store.clock = rt.clock
    _setup(rt)
    record_event(
        rt,
        "A",
        "EV-10",
        by="u",
        payload={
            "decision_id": "D1",
            "decision": "approve",
            "approved_request_ids": ["R"],
        },
    )
    send_notice(
        rt,
        "A",
        "N-01",
        recipient_party_ids=["P1", "P2"],
        method="us_mail",
        by="u",
        data={
            "creditor_name": "Example lender",
            "creditor_address": "1 Main St",
            "action_statement": "Approved.",
            "reasons": [],
            "ecoa_agency_name_address": "Agency",
            "review_request_days": 30,
            "consumer_report": None,
        },
        event_details={"decision_id": "D1", "decision": "approve"},
    )
    duty = next(d for d in active_duties(rt, "A") if d.request_id == "R" and d.party_id == "P1")
    (notice,) = _deliver(rt, duty)
    record_receipt(rt, notice, rt.clock.now(), "actual", by="u", note="Synthetic actual receipt")


def _mapped(rt):
    return recipient_evidence(rt, "A", "R", "ref-request", rt.clock.now(), b"synthetic-secret")


@pytest.mark.parametrize("day", [1, 4])
def test_historical_and_active_actual_receipt_remain_person_scoped(rt, day):
    _fixture(rt, day)
    cases, evidence = _mapped(rt)
    assert len(cases) == 2 and sum(item.get("notice_received") is True for item in cases) == 1
    assert sum(item["field"].endswith("/notice_received") for item in evidence) == 1
    assert all(value not in repr((cases, evidence)) for value in ("REPORT-P1", "SCORE-P1", "Person P1", "700"))


@pytest.mark.parametrize("kind", ["changed", "missing", "unbound"])
def test_changed_or_missing_policy_withholds_actual_receipt_only(rt, tmp_path, monkeypatch, kind):
    _fixture(rt, 4)
    assert sum(item.get("notice_received") is True for item in _mapped(rt)[0]) == 1
    before = [(event.event_id, event.payload) for event in events_of(rt, "A", "notice_received:N-12")]
    assert len(before) == 1
    if kind == "changed":
        bind_modified(rt, tmp_path, monkeypatch, key=KEY, action="changed")
    elif kind == "missing":
        shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
        shutil.copytree(ROOT / "suite_data", tmp_path / "suite_data")
        (tmp_path / "suite_data/projections/los.json").unlink()
        monkeypatch.setattr(los.suite_data, "__file__", str(tmp_path / "src/los/suite_data.py"))
    else:
        rt.conn.execute("DELETE FROM rdd_binding")
    cases, evidence = _mapped(rt)
    assert len(cases) == 2 and all("notice_received" not in item for item in cases)
    assert not any(item["field"].endswith("/notice_received") for item in evidence)
    assert [(event.event_id, event.payload) for event in events_of(rt, "A", "notice_received:N-12")] == before
