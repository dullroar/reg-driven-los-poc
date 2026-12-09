"""Timing of each consumer's score notice route."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from los.deadlines import score_delivery
from los.deadlines.score_duties import ScoreDuty

NOW = datetime(2026, 3, 1, tzinfo=UTC)


def event(event_id, kind, at=NOW, **payload):
    return SimpleNamespace(event_id=event_id, event_type=kind, occurred_at=at, payload=payload)


def setup_match(rt, monkeypatch, route, *, evidence=None, send_at=NOW, extra=()):
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', ?, 'u')", (now,))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('R', 'A', ?, 'u')", (now,)
    )
    trigger = event(2, "score_duty_opened", NOW - timedelta(hours=1))
    duty = ScoreDuty(trigger, "R", "P", "N-13" if route.startswith("n13") else "N-12", "x", route, 1)
    basis = event(1, "score_notice_basis_recorded", NOW - timedelta(hours=2), evidence=evidence or {})
    send = event(
        3,
        "risk_based_pricing_notice_sent",
        send_at,
        credit_request_id="R",
        score_duty_id=2,
        score_notice_route=route,
        score_notice_basis_id=1,
        communication_ids=["C"],
    )
    events = [basis, trigger, send, *extra]
    monkeypatch.setattr(score_delivery, "events_of", lambda *args: events)
    monkeypatch.setattr(score_delivery, "_communication", lambda *args: "C")
    return duty, send


@pytest.mark.spec("DL-30")
def test_d_can_precede_approval_and_equal_closing(rt, monkeypatch):
    duty, sent = setup_match(rt, monkeypatch, "n13_d", extra=[event(4, "EV-16")])
    assert score_delivery.matching_stop(rt, "A", duty, [duty]) == sent


@pytest.mark.spec("DL-30")
def test_f_needs_response_or_specific_review(rt, monkeypatch):
    evidence = {
        "score_requested_at": (NOW - timedelta(hours=1)).isoformat(),
        "agency_responded_at": (NOW - timedelta(minutes=1)).isoformat(),
        "promptness_reviewed": True,
        "promptness_reviewed_for": (NOW + timedelta(minutes=1)).isoformat(),
    }
    duty, _ = setup_match(rt, monkeypatch, "n13_f", evidence=evidence)
    assert score_delivery.matching_stop(rt, "A", duty, [duty]) is None
    evidence["promptness_reviewed_for"] = NOW.isoformat()
    assert score_delivery.matching_stop(rt, "A", duty, [duty]) is not None
    evidence["agency_responded_at"] = (NOW + timedelta(minutes=1)).isoformat()
    assert score_delivery.matching_stop(rt, "A", duty, [duty]) is None


@pytest.mark.spec("DL-30")
def test_n12_requires_approval_and_review_never_matches(rt, monkeypatch):
    duty, _ = setup_match(rt, monkeypatch, "n12_no_score")
    assert score_delivery.matching_stop(rt, "A", duty, [duty]) is None
    unknown = ScoreDuty(duty.trigger, "R", "P", "N-12", "x", "review", 1)
    assert score_delivery.matching_stop(rt, "A", unknown, [unknown]) is None


@pytest.mark.spec("DL-30")
def test_basis_change_opens_only_that_consumers_new_occurrence(rt):
    from los.deadlines.score_duties import active_duties
    from los.services.score_notice_basis import record_basis
    from tests.deadlines.test_score_duty_regression import _setup

    _setup(rt)
    before = {d.party_id: d for d in active_duties(rt, "A")}
    assert {d.route for d in before.values()} == {"review"}
    now = rt.clock.now().isoformat()
    rt.conn.execute(
        "INSERT INTO credit_report (id, party_id, created_at, created_by) VALUES ('REP', 'P1', ?, 'u')", (now,)
    )
    evidence = {"route": "n12", "report_id": "REP", "score_used": False}
    basis = record_basis(rt, "A", "R", "P1", evidence, by="u")
    after = {d.party_id: d for d in active_duties(rt, "A")}
    assert after["P1"].route == "n12_no_score"
    assert after["P1"].basis_id == basis
    assert after["P1"].trigger.event_id != before["P1"].trigger.event_id
    assert after["P2"] == before["P2"]
    assert record_basis(rt, "A", "R", "P1", evidence, by="u") == basis
    assert {d.party_id: d for d in active_duties(rt, "A")} == after
