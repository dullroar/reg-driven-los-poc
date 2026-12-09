"""Closing duties follow denial, withdrawal and actual reversal."""

import pytest

import los.deadlines.notice_clocks  # noqa: F401
from los.deadlines.conditions import condition_state, condition_status
from los.deadlines.engine import deadlines_of
from los.workflow.events import record_event
from tests.deadlines.test_conditions import APP, CR, NOW, changed, determine


@pytest.fixture
def app_rt(rt):
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, NOW))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')", (CR, APP, NOW)
    )
    determine(rt, "AR-09", "credit_request", CR, "required")
    changed(rt)
    return rt


def rows(rt):
    return {d.deadline_rule_id: d for d in deadlines_of(rt, APP) if d.deadline_rule_id in {"DL-24", "DL-25"}}


@pytest.mark.spec("DL-24", "DL-25")
@pytest.mark.parametrize("event_type,payload", [("EV-10", {"decision": "deny"}), ("EV-12", {})])
def test_terminal_file_closes_closing_duties_in_rows_and_conditions(app_rt, event_type, payload):
    assert {row.status for row in rows(app_rt).values()} == {"open"}
    record_event(app_rt, APP, event_type, by="u1", payload=payload)
    assert {row.status for row in rows(app_rt).values()} == {"not_applicable"}
    for rule in ("DL-24", "DL-25"):
        assert condition_state(app_rt, APP, rule) == "not_applicable"
        assert condition_status(app_rt, APP, rule).state == "not_applicable"


@pytest.mark.spec("DL-24", "DL-25")
def test_reversal_restores_applicable_duties_and_keeps_completed_evidence(app_rt):
    met = record_event(app_rt, APP, "notice_sent:N-04", by="u1")
    record_event(app_rt, APP, "EV-10", by="u1", payload={"decision": "deny"})
    assert (rows(app_rt)["DL-24"].status, rows(app_rt)["DL-24"].satisfied_by_event_id) == ("met", met.event_id)
    assert rows(app_rt)["DL-25"].status == "not_applicable"
    record_event(app_rt, APP, "committee_decision_made", by="u1", payload={"upheld": False})
    assert rows(app_rt)["DL-25"].status == "open"
    assert rows(app_rt)["DL-24"].satisfied_by_event_id == met.event_id
    assert condition_state(app_rt, APP, "DL-25") == "open"


@pytest.mark.spec("DL-24", "DL-25")
def test_counteroffer_and_unsolicited_reversal_do_not_end_or_restore(app_rt):
    record_event(app_rt, APP, "EV-10", by="u1", payload={"decision": "approve_reduced"})
    record_event(app_rt, APP, "committee_decision_made", by="u1", payload={"upheld": False})
    assert {row.status for row in rows(app_rt).values()} == {"open"}
    record_event(app_rt, APP, "EV-12", by="u1")
    record_event(app_rt, APP, "committee_decision_made", by="u1", payload={"upheld": False})
    assert {row.status for row in rows(app_rt).values()} == {"not_applicable"}


@pytest.mark.spec("DL-24", "DL-25")
def test_missed_evidence_survives_denial_and_reversal_rechecks_coverage(app_rt):
    app_rt.conn.execute(
        "UPDATE deadline SET status = 'missed' WHERE application_id = ? AND deadline_rule_id = 'DL-25'", (APP,)
    )
    record_event(app_rt, APP, "EV-10", by="u1", payload={"decision": "deny"})
    determine(app_rt, "AR-09", "credit_request", CR, "not_required")
    changed(app_rt)
    record_event(app_rt, APP, "committee_decision_made", by="u1", payload={"upheld": False})
    assert rows(app_rt)["DL-25"].status == "missed"
    assert rows(app_rt)["DL-24"].status == "not_applicable"
    assert condition_state(app_rt, APP, "DL-24") == "not_applicable"
