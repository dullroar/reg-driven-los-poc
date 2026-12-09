"""FCA decision notices and applicant receipt clocks through the deadline engine."""

from datetime import timedelta

import pytest

import los.deadlines.conditions  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
from los.deadlines.engine import deadlines_of, mark_missed
from los.notices.send import record_receipt, send_notice
from los.reports.regimes import regime_statuses
from los.workflow.events import record_event
from tests.deadlines.test_conditions import determine

APP = "S08-A"
REQUEST = "S08-R"
DECISION = "S08-D"


@pytest.fixture
def case(rt):
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u')", (APP, now))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u')",
        (REQUEST, APP, now),
    )
    for party in ("S08-P1", "S08-P2"):
        rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES (?, ?, 'u')", (party, now))
        rt.conn.execute(
            "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
            " VALUES (?, ?, ?, ?, 'u')",
            (f"AP-{party}", APP, party, now),
        )
        rt.store.set("party", party, "party_kind", "individual", source="seed", collected_by="u")
        rt.store.set("application_party", f"AP-{party}", "role", "applicant", source="seed", collected_by="u")
        rt.store.set("application_party", f"AP-{party}", "liability", "primary", source="seed", collected_by="u")
    rt.store.set("credit_request", REQUEST, "fca_lending_authority", "producer", source="seed", collected_by="u")
    determine(rt, "AR-01", "credit_request", REQUEST, "consumer")
    determine(rt, "AR-09", "credit_request", REQUEST, "not_required")
    determine(rt, "AR-10", "application", APP, "farmer_rancher_aquatic")
    rt.conn.execute(
        "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u')",
        (DECISION, APP, now),
    )
    rt.store.set("credit_decision", DECISION, "decision", "deny", source="seed", collected_by="u")
    record_event(
        rt,
        APP,
        "EV-10",
        by="u",
        payload={"decision_id": DECISION, "decision": "deny", "primary_applicant_ids": ["S08-P1", "S08-P2"]},
    )
    return rt


def rows(rt, rule):
    return [row for row in deadlines_of(rt, APP) if row.deadline_rule_id == rule]


def send(rt, recipients, *, at=None):
    return send_notice(
        rt,
        APP,
        "N-01",
        recipient_party_ids=recipients,
        method="us_mail",
        by="u",
        sent_at=at,
        data={
            "creditor_name": "Example lender",
            "creditor_address": "1 Main St",
            "action_statement": "Denied.",
            "reasons": [],
            "ecoa_agency_name_address": "Agency",
            "review_request_days": 30,
            "consumer_report": None,
        },
        event_details={"decision_id": DECISION, "decision": "deny"},
    )


@pytest.mark.spec("094", "DL-18")
def test_covered_consumer_without_eir_still_has_a_missed_decision_notice(case):
    (row,) = rows(case, "DL-18")
    assert row.status == "open"
    mark_missed(case, row.due_at + timedelta(days=1))
    (row,) = rows(case, "DL-18")
    assert row.status == "missed"
    rights = next(item for item in regime_statuses(case, APP) if item.regime_id == "fca_borrower_rights")
    assert rights.mark == "out_of_compliance"
    assert any(reason.rule == "DL-18" for reason in rights.reasons)


@pytest.mark.spec("DL-18", "DL-19")
def test_each_written_primary_and_actual_receipt_have_independent_clocks(case):
    send(case, ["S08-P1"])
    assert rows(case, "DL-18")[0].status == "open"
    original, copy = send(case, ["S08-P1", "S08-P2"])
    completed = rows(case, "DL-18")[0]
    assert completed.status == "met"
    send(case, ["S08-P1"], at=case.clock.now() + timedelta(days=40))
    after_retry = rows(case, "DL-18")[0]
    assert (after_retry.status, after_retry.satisfied_by_event_id) == ("met", completed.satisfied_by_event_id)
    first = case.clock.now() + timedelta(days=1)
    second = case.clock.now() + timedelta(days=3)
    record_receipt(case, original, first, "actual", by="u")
    record_receipt(case, copy, second, "actual", by="u")
    clocks = {row.subject_id: row for row in rows(case, "DL-19")}
    assert set(clocks) == {"S08-P1", "S08-P2"}
    assert clocks["S08-P1"].due_at != clocks["S08-P2"].due_at
    record_event(
        case,
        APP,
        "EV-13",
        by="u",
        occurred_at=second + timedelta(days=1),
        payload={"communication_id": original, "recipient_party_id": "S08-P1"},
    )
    clocks = {row.subject_id: row for row in rows(case, "DL-19")}
    assert clocks["S08-P1"].status == "met"
    assert clocks["S08-P2"].status == "open"
