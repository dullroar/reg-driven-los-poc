"""The real seed and the built demo have authority evidence for every decision."""

import json

import pytest

from los.cli import main
from los.db.loader import LoadError, _load_seed_events
from los.demo import run_portfolio
from los.operations import open_session
from los.workflow.decision import decisions_without_delegation
from los.workflow.events import events_of

pytestmark = pytest.mark.spec("IC-1")


def test_seed_decisions_have_delegation_and_seed_event(tmp_path):
    db = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    with open_session(db) as rt:
        assert decisions_without_delegation(rt) == []
        decision_id = "s07-dec-1"
        assert rt.store.get("credit_decision", decision_id, "decided_by").value == ["u-appr1"]
        assert rt.store.get("credit_decision", decision_id, "authority_basis").value == "DEL-AP1"
        decided_at = rt.store.get("credit_decision", decision_id, "decided_at").value
        (event,) = [e for e in events_of(rt, "s07-app", "EV-10") if e.payload.get("decision_id") == decision_id]
        assert event.recorded_by == "u-appr1" and event.occurred_at == decided_at
        assert event.recorded_at >= event.occurred_at
        assert event.payload["authority_basis"] == "DEL-AP1"
        assert event.payload["decision"] == "deny" and event.payload["state"] == "denied"
        assert event.payload["exposure"] == "400000.00" and event.payload["risk_rating"] == 5
        assert event.payload["exceptions"] is False and event.payload["approved_request_ids"] == []
        assert event.payload["affected_request_ids"] == ["s07-cr-operating"]
        assert event.payload["primary_applicant_ids"] == ["s07-p-farmer"]
        assert rt.clock.today().isoformat() == "2027-03-03"
        assert event.occurred_at.date().isoformat() == "2027-04-01"
        assert not rt.conn.execute("SELECT 1 FROM deadline WHERE trigger_event_id = ?", (event.event_id,)).fetchone()


def test_demo_decisions_have_delegation(tmp_path):
    db = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    assert len(run_portfolio(db)) == 18
    with open_session(db) as rt:
        assert len(rt.conn.execute("SELECT id FROM credit_decision").fetchall()) >= 8
        assert decisions_without_delegation(rt) == []


def test_seed_denial_expired_delegation_is_reported(tmp_path):
    db = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    with open_session(db) as rt:
        assert decisions_without_delegation(rt) == []
        rt.conn.execute("UPDATE delegation SET effective_to = '2027-03-31' WHERE delegation_id = 'DEL-AP1'")
        assert decisions_without_delegation(rt) == ["s07-dec-1"]


def test_seed_denial_event_actor_mismatch_is_reported(tmp_path):
    db = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    with open_session(db) as rt:
        assert decisions_without_delegation(rt) == []
        rt.store.set(
            "credit_decision",
            "s07-dec-1",
            "decided_by",
            ["u-appr2"],
            source="staff_observed",
            collected_by="test",
            change_reason="Control test",
        )
        assert decisions_without_delegation(rt) == ["s07-dec-1"]


def test_seed_denial_duplicate_and_malformed_event_is_reported(tmp_path):
    db = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    with open_session(db) as rt:
        event = next(e for e in events_of(rt, "s07-app", "EV-10") if e.payload.get("decision_id") == "s07-dec-1")
        invalid = {**event.payload, "risk_rating": "invalid"}
        rt.conn.execute(
            "INSERT INTO event (application_id,event_type,occurred_at,recorded_at,recorded_by,payload) "
            "VALUES (?,?,?,?,?,?)",
            (
                "s07-app",
                "EV-10",
                event.occurred_at.isoformat(),
                event.recorded_at.isoformat(),
                event.recorded_by,
                json.dumps(invalid),
            ),
        )
        assert decisions_without_delegation(rt) == ["s07-dec-1"]


def test_seed_decision_history_loader_refuses_nondecision_event(tmp_path):
    db = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    path = tmp_path / "seed_events.csv"
    path.write_text(
        "application_id,event_type,occurred_at,recorded_at,recorded_by,payload\n"
        "s07-app,EV-11,2027-04-01T10:00:00-05:00,2027-04-01T10:00:00-05:00,u-appr1,{}\n"
    )
    with open_session(db) as rt, pytest.raises(LoadError, match="only EV-10"):
        _load_seed_events(rt.conn, rt.store, path)


def test_malformed_decision_event_fails_control_without_crashing(tmp_path):
    db = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    with open_session(db) as rt:
        rt.conn.execute(
            "INSERT INTO credit_decision (id,application_id,created_at,created_by) VALUES (?,?,?,?)",
            ("bad-decision", "s07-app", rt.clock.now().isoformat(), "u-appr1"),
        )
        for attr, value in (("authority_basis", "DEL-AP1"), ("decided_by", ["u-appr1"])):
            rt.store.set("credit_decision", "bad-decision", attr, value, source="staff_observed", collected_by="test")
        rt.conn.execute(
            "INSERT INTO event (application_id,event_type,occurred_at,recorded_at,recorded_by,payload) "
            "VALUES (?,?,?,?,?,?)",
            (
                "s07-app",
                "EV-10",
                rt.clock.now().isoformat(),
                rt.clock.now().isoformat(),
                "u-appr1",
                json.dumps({"decision_id": "bad-decision"}),
            ),
        )
        assert decisions_without_delegation(rt) == ["bad-decision"]
