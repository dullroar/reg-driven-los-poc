"""Closing duties follow evidence of extension, not a terminal label alone."""

import pytest

import los.deadlines.conditions  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
from los.deadlines.ended_duties import closing_duty_ended
from los.deadlines.engine import deadlines_of, sync
from los.workflow.events import HANDLERS, record_event

RULES = ("DL-17", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34")


@pytest.fixture
def case(rt, monkeypatch):
    monkeypatch.setitem(HANDLERS, "*", [])
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', ?, 'u')", (now,))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('R', 'A', ?, 'u')", (now,)
    )
    return rt


@pytest.mark.spec("DL-17", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34")
@pytest.mark.parametrize("rule", RULES)
@pytest.mark.parametrize("terminal,payload", [("EV-10", {"decision": "deny"}), ("EV-12", {})])
def test_denied_or_withdrawn_without_extension_ends_future_duty(case, rule, terminal, payload):
    record_event(case, "A", terminal, by="u", payload=payload)
    assert closing_duty_ended(case, "A", rule)


@pytest.mark.spec("DL-34")
@pytest.mark.parametrize(
    "act,payload",
    [
        ("EV-16", {}),
        ("EV-17", {}),
        ("counteroffer_accepted", {"decision_id": "D", "approved_request_ids": ["R"]}),
        ("state_changed", {"from": "approved", "to": "closing_prep", "reason": "Commitment accepted."}),
    ],
)
def test_withdrawn_after_possible_binding_act_keeps_lending_limit_due(case, act, payload):
    record_event(case, "A", act, by="u", payload=payload)
    record_event(case, "A", "EV-12", by="u")
    assert not closing_duty_ended(case, "A", "DL-34")


@pytest.mark.spec("DL-34")
def test_denied_subset_keeps_application_wide_duties_open(case):
    case.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('R2', 'A', ?, 'u')",
        (case.clock.now().isoformat(),),
    )
    record_event(case, "A", "EV-10", by="u", payload={"decision": "deny", "affected_request_ids": ["R"]})
    assert all(not closing_duty_ended(case, "A", rule) for rule in RULES)


@pytest.mark.spec("DL-34")
def test_reversed_occurrence_marked_missed_stays_idempotent(rt):
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('B', ?, 'u')", (now,))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('BR', 'B', ?, 'u')", (now,)
    )
    record_event(rt, "B", "EV-01", by="u")
    first = record_event(rt, "B", "lending_limit_checked", by="u")
    record_event(rt, "B", "EV-10", by="u", payload={"decision": "deny"})
    reversal = record_event(rt, "B", "committee_decision_made", by="u", payload={"upheld": False})
    rows = [row for row in deadlines_of(rt, "B") if row.deadline_rule_id == "DL-34"]
    assert len(rows) == 2
    assert rows[0].satisfied_by_event_id == first.event_id
    assert rows[1].trigger_event_id == reversal.event_id
    rt.conn.execute("UPDATE deadline SET status = 'missed' WHERE deadline_id = ?", (rows[1].deadline_id,))
    sync(rt, "B")
    sync(rt, "B")
    found = [row for row in deadlines_of(rt, "B") if row.deadline_rule_id == "DL-34"]
    assert [row.status for row in found] == ["met", "missed"]
