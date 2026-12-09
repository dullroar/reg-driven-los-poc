"""After a denial, only a qualifying adverse notice ends a consumer's DL-30 duty."""

import pytest

import los.rules.engine  # noqa: F401 (workflow task event handlers)
from los.deadlines.conditions import condition_state
from los.deadlines.score_duties import active_duties
from los.notices.send import send_notice
from los.workflow.events import events_of, record_event
from los.workflow.tasks import RESOLVE_KIND, open_task, tasks_of
from tests.deadlines.test_score_duty_regression import _outcome, _rows, _setup


def deny(rt, request_ids):
    rt.conn.execute(
        "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES ('D', 'A', ?, 'u')",
        (rt.clock.now().isoformat(),),
    )
    rt.store.set("credit_decision", "D", "decision", "deny", source="seed", collected_by="u")
    return record_event(
        rt,
        "A",
        "EV-10",
        by="u",
        payload={"decision_id": "D", "decision": "deny", "affected_request_ids": request_ids},
    )


def written(rt, recipient, *, qualifying=True):
    rights = {
        "free_report_days": 60,
        "reports": [{"agency_name": "Bureau", "agency_address": "1 Main", "agency_phone": "555-0100", "scores": []}],
    }
    return send_notice(
        rt,
        "A",
        "N-01",
        recipient_party_ids=[recipient],
        method="in_person",
        by="u",
        data={
            "action_statement": "The request was denied.",
            "creditor_name": "Example Lender",
            "creditor_address": "2 Main",
            "ecoa_agency_name_address": "Agency",
            "review_request_days": 30,
            "reasons": [{"rank": 1, "label": "Repayment capacity"}],
            "consumer_report": rights if qualifying else None,
        },
        event_details={"decision_id": "D", "decision": "deny"},
    )


def open_score_task(rt, request_id):
    return open_task(rt, "A", RESOLVE_KIND, "Resolve pricing notice", spec_id="DT-1", ref=f"AR-18:{request_id}")


@pytest.mark.spec("DL-30", "AR-18")
def test_denial_needs_actual_qualifying_notice_and_keeps_request_and_consumer_scope(rt):
    _setup(rt, requests=("R1", "R2"))
    original = {(d.request_id, d.party_id): d.trigger.event_id for d in active_duties(rt, "A")}
    task = open_score_task(rt, "R1")
    sibling_task = open_score_task(rt, "R2")
    deny(rt, ["R1"])
    assert condition_state(rt, "A", "DL-30") == "open"
    written(rt, "P1", qualifying=False)
    assert _rows(rt)[original["R1", "P1"]].status == "open"
    written(rt, "P1")
    latest = _rows(rt)
    assert latest[original["R1", "P1"]].status == "not_applicable"
    assert "FCRA adverse action notice" in latest[original["R1", "P1"]].note
    assert all(latest[original[key]].status == "open" for key in (("R1", "P2"), ("R2", "P1"), ("R2", "P2")))
    assert task in {t.task_id for t in tasks_of(rt, "A")}
    written(rt, "P2")
    assert {t.task_id for t in tasks_of(rt, "A") if t.kind == RESOLVE_KIND} == {sibling_task}
    assert condition_state(rt, "A", "DL-30") == "open"

    record_event(rt, "A", "committee_decision_made", by="u", payload={"upheld": False})
    reopened = {(d.request_id, d.party_id): d.trigger.event_id for d in active_duties(rt, "A")}
    for party in ("P1", "P2"):
        assert reopened["R1", party] != original["R1", party]
        assert reopened["R2", party] == original["R2", party]
        assert _rows(rt)[reopened["R1", party]].status == "open"
        assert _rows(rt)[original["R1", party]].status == "not_applicable"


@pytest.mark.spec("DL-30", "AR-18")
def test_a_reversal_reopens_the_unresolved_score_task_without_erasing_history(rt):
    _setup(rt, parties=("P1",))
    _outcome(rt, "R", "indeterminate")
    original = open_score_task(rt, "R")
    deny(rt, ["R"])
    written(rt, "P1")
    assert condition_state(rt, "A", "DL-30") == "not_applicable"
    assert original not in {t.task_id for t in tasks_of(rt, "A")}
    record_event(rt, "A", "committee_decision_made", by="u", payload={"upheld": False})
    tasks = [t for t in tasks_of(rt, "A", None) if t.kind == RESOLVE_KIND and t.ref == "AR-18:R"]
    assert [(t.task_id == original, t.status) for t in tasks] == [(True, "done"), (False, "open")]
    assert condition_state(rt, "A", "DL-30") == "open"


@pytest.mark.spec("DL-30", "AR-18")
def test_withdrawn_request_has_no_pricing_notice_and_no_invented_fcra_action(rt):
    _setup(rt, parties=("P1",))
    task = open_score_task(rt, "R")
    record_event(rt, "A", "EV-12", by="u")
    assert condition_state(rt, "A", "DL-30") == "not_applicable"
    assert not events_of(rt, "A", "EV-11")
    assert task not in {t.task_id for t in tasks_of(rt, "A")}
    assert all(row.status == "not_applicable" for row in _rows(rt).values())
