"""DL-30 needs delivery evidence for each consumer and request."""

import json
from datetime import date
from decimal import Decimal

import pytest

import los.deadlines.conditions  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
from los.deadlines.conditions import condition_state, condition_status
from los.deadlines.engine import deadlines_of, sync
from los.deadlines.score_duties import active_duties, registered_duties
from los.notices.send import send_notice
from los.reports.regimes import regime_statuses
from los.workflow.events import HANDLERS, events_of, record_event


def _setup(rt, requests=("R",), parties=("P1", "P2")):
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', ?, 'u')", (now,))
    for party in parties:
        rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES (?, ?, 'u')", (party, now))
        rt.conn.execute(
            "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
            " VALUES (?, 'A', ?, ?, 'u')",
            (f"AP-{party}", party, now),
        )
        rt.store.set("party", party, "party_kind", "individual", source="seed", collected_by="u")
        rt.store.set("application_party", f"AP-{party}", "role", "applicant", source="seed", collected_by="u")
    for request in requests:
        rt.conn.execute(
            "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, 'A', ?, 'u')",
            (request, now),
        )
        _outcome(rt, request, "notice_required")
    record_event(rt, "A", "determinations_changed", by="u")


def _outcome(rt, request, outcome):
    now = rt.clock.now().isoformat()
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-18' AND subject_id = ?"
        " AND superseded_at IS NULL",
        (now, request),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-18', '1', 'credit_request', ?, ?, ?, ?)",
        (request, outcome, json.dumps({}), now),
    )


def _deliver(rt, duty):
    return send_notice(
        rt,
        "A",
        duty.notice_id,
        recipient_party_ids=[duty.party_id],
        method="us_mail",
        by="u",
        data={"creditor_name": "Example lender", "agencies": [], "free_report_days": 60, "scores": []},
        event_details={"credit_request_id": duty.request_id, "score_duty_id": duty.trigger.event_id},
    )


def _rows(rt):
    return {d.trigger_event_id: d for d in deadlines_of(rt, "A") if d.deadline_rule_id.startswith("DL-30")}


@pytest.mark.spec("DL-30")
def test_unidentified_send_does_not_complete_consumer_duties(rt):
    _setup(rt)
    record_event(rt, "A", "EV-11", by="u", payload={"decision": "approve"})
    record_event(rt, "A", "risk_based_pricing_notice_sent", by="u")
    assert condition_state(rt, "A", "DL-30") == "open"
    assert [row.status for row in _rows(rt).values()] == ["open", "open"]


@pytest.mark.spec("DL-30")
def test_each_consumer_and_request_needs_its_own_send_and_approval(rt):
    _setup(rt, requests=("R1", "R2"))
    duties = {(d.request_id, d.party_id): d for d in active_duties(rt, "A")}
    (r1p1, r1p2, r2p1, r2p2) = (duties[key] for key in (("R1", "P1"), ("R1", "P2"), ("R2", "P1"), ("R2", "P2")))
    record_event(rt, "A", "EV-11", by="u", payload={"decision": "approve", "credit_request_id": "R1"})
    _deliver(rt, r2p1)  # An approval of R1 is not the approval of R2.
    proof = _deliver(rt, r1p1)
    _deliver(rt, r1p1)
    record_event(
        rt,
        "A",
        "risk_based_pricing_notice_sent",
        by="u",
        payload={
            "notice_id": "N-12",
            "communication_ids": proof,
            "sent_at": rt.clock.now().isoformat(),
            "method": "us_mail",
            "credit_request_id": "R2",
            "score_duty_id": r2p1.trigger.event_id,
        },
    )
    original = _rows(rt)
    assert [original[d.trigger.event_id].status for d in (r1p1, r1p2, r2p1, r2p2)] == ["met", "open", "open", "open"]
    assert condition_status(rt, "A", "DL-30").state == "open"
    fcra = next(r for r in regime_statuses(rt, "A") if r.regime_id == "fcra")
    assert any(reason.rule == "DL-30" and reason.mark == "attention" for reason in fcra.reasons)
    record_event(rt, "A", "determinations_changed", by="u")
    sync(rt, "A")
    assert _rows(rt) == original
    record_event(rt, "A", "EV-11", by="u", payload={"decision": "approve", "credit_request_id": "R2"})
    for duty in (r1p2, r2p1, r2p2):
        _deliver(rt, duty)
    assert all(row.status == "met" for row in _rows(rt).values())
    assert condition_status(rt, "A", "DL-30").state == condition_state(rt, "A", "DL-30") == "met"


@pytest.mark.spec("DL-30")
def test_material_reprice_or_kind_round_trip_cannot_reuse_old_proof(rt):
    _setup(rt, parties=("P1",))
    now = rt.clock.now().isoformat()

    def price(row_id, day, rate):
        rt.conn.execute(
            "INSERT INTO pricing_terms (id, credit_request_id, created_at, created_by) VALUES (?, 'R', ?, 'u')",
            (row_id, now),
        )
        rt.store.set("pricing_terms", row_id, "rate_set_date", date(2027, 3, day), source="seed", collected_by="u")
        rt.store.set("pricing_terms", row_id, "note_rate", Decimal(rate), source="seed", collected_by="u")
        record_event(rt, "A", "determinations_changed", by="u")

    price("T1", 1, "5.5")
    record_event(rt, "A", "EV-11", by="u", payload={"decision": "approve"})
    (initial,) = active_duties(rt, "A")
    _deliver(rt, initial)
    price("T2", 2, "5.500")
    assert active_duties(rt, "A") == [initial]
    assert condition_state(rt, "A", "DL-30") == "met"

    price("T3", 3, "5.75")
    (repriced,) = active_duties(rt, "A")
    assert repriced.trigger.event_id != initial.trigger.event_id
    assert _rows(rt)[initial.trigger.event_id].status == "met"
    assert condition_state(rt, "A", "DL-30") == "open"
    _deliver(rt, repriced)
    assert condition_state(rt, "A", "DL-30") == "met"

    for outcome in ("score_disclosure_exception", "notice_required"):
        _outcome(rt, "R", outcome)
        record_event(rt, "A", "determinations_changed", by="u")
        assert condition_state(rt, "A", "DL-30") == "open"
    (returned,) = active_duties(rt, "A")
    assert returned.trigger.event_id != repriced.trigger.event_id
    assert _rows(rt)[repriced.trigger.event_id].status == "met"
    assert len(registered_duties(rt, "A")) == 5


@pytest.mark.spec("DL-30")
def test_an_unambiguous_legacy_send_reuses_its_deadline_row(rt, monkeypatch):
    with monkeypatch.context() as old_projection:
        old_projection.setitem(HANDLERS, "*", [])
        _setup(rt, parties=("P1",))
        (old_trigger,) = events_of(rt, "A", "determinations_changed")
        record_event(rt, "A", "EV-11", by="u", payload={"decision": "approve"})
        send_notice(
            rt,
            "A",
            "N-12",
            recipient_party_ids=["P1"],
            method="us_mail",
            by="u",
            data={"creditor_name": "Example lender", "agencies": [], "free_report_days": 60, "scores": []},
        )
        (old_stop,) = events_of(rt, "A", "risk_based_pricing_notice_sent")
        old_row = rt.conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, status,"
            " satisfied_by_event_id, class, created_at) VALUES ('A', 'DL-30', ?, 'A', 'met', ?, 'M', ?)",
            (old_trigger.event_id, old_stop.event_id, rt.clock.now().isoformat()),
        ).lastrowid
    record_event(rt, "A", "determinations_changed", by="u")
    (current,) = active_duties(rt, "A")
    (row,) = _rows(rt).values()
    assert (row.deadline_id, row.trigger_event_id, row.subject_id) == (old_row, current.trigger.event_id, "R")
    assert (row.status, row.satisfied_by_event_id) == ("met", old_stop.event_id)
