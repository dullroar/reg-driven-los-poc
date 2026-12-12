"""Approval communication must match a consumer, request and time."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from los.deadlines.score_approval import approval_communicated

NOW = datetime(2027, 3, 1, 15, tzinfo=UTC)


def event(number, kind, **payload):
    return SimpleNamespace(event_id=number, event_type=kind, occurred_at=NOW, payload=payload)


def setup_file(rt):
    now = NOW.isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', ?, 'u')", (now,))
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('R', 'A', ?, 'u')", (now,)
    )
    rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P', ?, 'u')", (now,))
    rt.conn.execute(
        "INSERT INTO communication (communication_id, application_id, template_id, template_version,"
        " recipient_party_id, is_copy, method, sent_at, content, content_sha256, created_at, created_by)"
        " VALUES ('C', 'A', 'N-01', '1', 'P', 0, 'us_mail', ?, 'text', ?, ?, 'u')",
        (now, "a" * 64, now),
    )


@pytest.mark.spec("DL-30")
def test_approval_is_recipient_and_request_scoped_and_ordered(rt, monkeypatch):
    setup_file(rt)
    decision = event(1, "EV-10", decision_id="D", decision="approve", approved_request_ids=["R"])
    communication = event(
        3,
        "EV-11",
        decision_id="D",
        decision="approve",
        notice_id="N-01",
        communication_ids=["C"],
        sent_at=NOW.isoformat(),
    )
    monkeypatch.setattr("los.deadlines.score_approval.events_of", lambda *args: [decision, communication])
    assert approval_communicated(rt, "A", "R", "P", NOW)
    assert not approval_communicated(rt, "A", "R", "other", NOW)
    assert not approval_communicated(rt, "A", "other", "P", NOW)
    assert not approval_communicated(rt, "A", "R", "P", NOW, before_event_id=2)
    assert approval_communicated(rt, "A", "R", "P", NOW, before_event_id=4)


@pytest.mark.spec("DL-30")
def test_accepted_counteroffer_needs_a_prior_communication_to_the_consumer(rt, monkeypatch):
    setup_file(rt)
    send = event(
        2,
        "EV-11",
        decision_id="D",
        decision="counteroffer",
        notice_id="N-01",
        communication_ids=["C"],
        sent_at=NOW.isoformat(),
    )
    accepted = event(3, "counteroffer_accepted", decision_id="D", approved_request_ids=["R"])
    events = [event(1, "EV-10", decision_id="D", decision="counteroffer"), send, accepted]
    monkeypatch.setattr("los.deadlines.score_approval.events_of", lambda *args: events)
    assert approval_communicated(rt, "A", "R", "P", NOW)
    assert not approval_communicated(rt, "A", "R", "other", NOW)
    assert not approval_communicated(rt, "A", "R", "P", NOW, before_event_id=3)
    accepted.payload["approved_request_ids"] = ["other"]
    assert not approval_communicated(rt, "A", "R", "P", NOW)


@pytest.mark.spec("DL-30")
def test_legacy_fallback_requires_one_modeled_individual_borrower_and_one_request(rt, monkeypatch):
    setup_file(rt)
    now = NOW.isoformat()
    rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP', 'A', 'P', ?, 'u')",
        (now,),
    )
    rt.store.set("application_party", "AP", "role", "applicant", source="applicant_stated", collected_by="u")
    rt.store.set("party", "P", "party_kind", "individual", source="applicant_stated", collected_by="u")
    legacy = event(1, "EV-11", decision="approve")
    monkeypatch.setattr("los.deadlines.score_approval.events_of", lambda *args: [legacy])
    assert approval_communicated(rt, "A", "R", "P", NOW)
    rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('R2', 'A', ?, 'u')", (now,)
    )
    assert not approval_communicated(rt, "A", "R", "P", NOW)


@pytest.mark.spec("DL-30")
def test_legacy_linked_approval_accepts_only_missing_scope_with_existing_consumer(rt, monkeypatch):
    setup_file(rt)
    rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP', 'A', 'P', ?, 'u')",
        (NOW.isoformat(),),
    )
    rt.store.set("application_party", "AP", "role", "applicant", source="applicant_stated", collected_by="u")
    rt.store.set("party", "P", "party_kind", "individual", source="applicant_stated", collected_by="u")
    decision = event(1, "EV-10", decision_id="D", decision="approve")
    send = event(
        2,
        "EV-11",
        decision_id="D",
        decision="approve",
        notice_id="N-01",
        communication_ids=["C"],
        sent_at=NOW.isoformat(),
    )
    monkeypatch.setattr("los.deadlines.score_approval.events_of", lambda *args: [decision, send])
    assert approval_communicated(rt, "A", "R", "P", NOW)
    decision.payload["approved_request_ids"] = []
    assert not approval_communicated(rt, "A", "R", "P", NOW)
    del decision.payload["approved_request_ids"]
    decision.payload["credit_request_id"] = "other"
    assert not approval_communicated(rt, "A", "R", "P", NOW)
    del decision.payload["credit_request_id"]
    decision.occurred_at = NOW - timedelta(days=1)
    assert not approval_communicated(rt, "A", "R", "P", NOW)


@pytest.mark.spec("DL-30")
def test_legacy_approval_does_not_cover_a_later_created_request(rt, monkeypatch):
    setup_file(rt)
    rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP', 'A', 'P', ?, 'u')",
        (NOW.isoformat(),),
    )
    rt.store.set("application_party", "AP", "role", "applicant", source="applicant_stated", collected_by="u")
    rt.store.set("party", "P", "party_kind", "individual", source="applicant_stated", collected_by="u")
    legacy = event(1, "EV-11", decision="approve")
    legacy.occurred_at = NOW - timedelta(days=1)
    monkeypatch.setattr("los.deadlines.score_approval.events_of", lambda *args: [legacy])
    assert not approval_communicated(rt, "A", "R", "P", NOW)
