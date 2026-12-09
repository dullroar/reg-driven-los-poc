"""Recipient-specific notice transport and receipt evidence."""

import hashlib
import json
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

import los.deadlines.notice_clocks  # noqa: F401 - register deadline functions
from los.errors import FactError
from los.notices.send import record_receipt, send_notice
from los.workflow.events import events_of


@pytest.fixture
def transport_rt(rt, monkeypatch):
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', ?, 'u')", (now,))
    for party in ("P1", "P2"):
        rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES (?, ?, 'u')", (party, now))
        rt.conn.execute(
            "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
            " VALUES (?, 'A', ?, ?, 'u')",
            (f"AP-{party}", party, now),
        )

    def render(_notice, data):
        if "text" not in data:
            raise FactError("Missing text")
        return SimpleNamespace(text=data["text"], data_snapshot=data, template_version="1")

    monkeypatch.setattr("los.notices.send.render", render)
    return rt


def send(rt, **kwargs):
    return send_notice(
        rt, "A", "N-01", recipient_party_ids=["P2", "P1"], method="us_mail", by="u", data={"text": "shared"}, **kwargs
    )


def test_recipient_data_and_send_event(transport_rt):
    data = {"P1": {"text": "score one"}, "P2": {"text": "score two"}}
    ids = send(transport_rt, data_by_recipient=data)
    for index, party in enumerate(("P2", "P1")):
        row = transport_rt.conn.execute(
            "SELECT * FROM communication WHERE communication_id = ?", (ids[index],)
        ).fetchone()
        assert (row["recipient_party_id"], row["is_copy"], row["content"]) == (party, index, data[party]["text"])
        assert json.loads(row["data_snapshot"]) == data[party]
        assert row["content_sha256"] == hashlib.sha256(row["content"].encode()).hexdigest()
    (event,) = events_of(transport_rt, "A", "EV-11")
    assert event.payload["communication_ids"] == ids


@pytest.mark.parametrize("data", [{"P1": {"text": "one"}}, {"P1": {}, "P2": {"text": "two"}}])
def test_invalid_recipient_data_writes_nothing(transport_rt, data):
    with pytest.raises(FactError):
        send(transport_rt, data_by_recipient=data)
    assert transport_rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0] == 0
    assert not events_of(transport_rt, "A", "EV-11")


def test_copy_receipt_does_not_start_or_reset_review_clock(transport_rt):
    original, copy = send(transport_rt)
    received = datetime(2027, 3, 4, tzinfo=UTC)
    record_receipt(transport_rt, copy, received, "actual", by="u")
    assert len(events_of(transport_rt, "A", "EV-11")) == 1
    record_receipt(transport_rt, original, received, "actual", by="u")
    receipt_events = [e for e in events_of(transport_rt, "A", "EV-11") if "received_at" in e.payload]
    assert [event.payload["communication_id"] for event in receipt_events] == [original]
    assert {e.payload["communication_id"] for e in events_of(transport_rt, "A", "notice_received:N-01")} == {
        original,
        copy,
    }
