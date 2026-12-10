"""The real seed and the built demo have authority evidence for every decision."""

import pytest

from los.cli import main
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
        assert event.payload["exposure"] == "0.00" and event.payload["risk_rating"] == 5
        assert event.payload["exceptions"] is False and event.payload["approved_request_ids"] == []
        assert event.payload["affected_request_ids"] == ["s07-cr-operating"]
        assert event.payload["primary_applicant_ids"] == ["s07-p-farmer"]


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
