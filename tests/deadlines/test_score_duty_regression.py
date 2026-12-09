"""DL-30 needs delivery evidence for each consumer and request."""

import json

import pytest

import los.deadlines.conditions  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
from los.deadlines.conditions import condition_state
from los.deadlines.engine import deadlines_of
from los.workflow.events import record_event


@pytest.mark.spec("DL-30")
def test_unidentified_send_does_not_complete_consumer_duties(rt):
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', ?, 'u')", (now,))
    for party in ("P1", "P2"):
        rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES (?, ?, 'u')", (party, now))
        rt.conn.execute(
            "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
            " VALUES (?, 'A', ?, ?, 'u')",
            (f"AP-{party}", party, now),
        )
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('R', 'A', ?, 'u')", (now,)
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-18', '1', 'credit_request', 'R', 'notice_required', ?, ?)",
        (json.dumps({}), now),
    )
    record_event(rt, "A", "determinations_changed", by="u")
    record_event(rt, "A", "EV-11", by="u", payload={"decision": "approve"})
    record_event(rt, "A", "risk_based_pricing_notice_sent", by="u")
    assert condition_state(rt, "A", "DL-30") == "open"
    assert all(row.status != "met" for row in deadlines_of(rt, "A") if row.deadline_rule_id == "DL-30")
