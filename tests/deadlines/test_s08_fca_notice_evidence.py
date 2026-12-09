"""FCA written notice and recipient-scoped actual receipt evidence."""

from datetime import timedelta
from types import SimpleNamespace

import pytest

from los.deadlines.fca_notice_evidence import (
    decision_notice_recipients,
    latest_actual_receipt,
    required_notice_recipients,
    valid_actual_receipt,
    written_notice_sends,
)
from los.notices.send import record_receipt, send_notice
from los.workflow.events import HANDLERS, events_of, record_event


@pytest.fixture
def case(rt, monkeypatch):
    monkeypatch.setitem(HANDLERS, "*", [])
    monkeypatch.setattr(
        "los.notices.send.render",
        lambda notice, data: SimpleNamespace(text="Decision notice", template_version="1", data_snapshot=data),
    )
    now = rt.clock.now().isoformat()
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A', ?, 'u')", (now,))
    for person in ("P1", "P2"):
        rt.conn.execute("INSERT INTO party (id, created_at, created_by) VALUES (?, ?, 'u')", (person, now))
        rt.conn.execute(
            "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
            " VALUES (?, 'A', ?, ?, 'u')",
            (f"AP-{person}", person, now),
        )
        rt.store.set("application_party", f"AP-{person}", "liability", "primary", source="seed", collected_by="u")
    decision(rt, "D1", "deny")
    return rt


def decision(rt, decision_id, result):
    rt.conn.execute(
        "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES (?, 'A', ?, 'u')",
        (decision_id, rt.clock.now().isoformat()),
    )
    rt.store.set("credit_decision", decision_id, "decision", result, source="seed", collected_by="u")
    record_event(rt, "A", "EV-10", by="u", payload={"decision_id": decision_id, "decision": result})


def send(rt, recipients=("P1", "P2"), decision_id="D1", result="deny"):
    return send_notice(
        rt,
        "A",
        "N-01",
        recipient_party_ids=list(recipients),
        method="us_mail",
        by="u",
        data={},
        event_details={"decision_id": decision_id, "decision": result},
    )


@pytest.mark.spec("DL-18")
def test_notice_requires_linked_written_communications_for_each_primary_applicant(case):
    assert required_notice_recipients(case, "A") == ["P1", "P2"]
    record_event(case, "A", "EV-11", by="u", payload={"decision_id": "D1", "decision": "deny"})
    assert written_notice_sends(case, "A", "D1") == {}
    send(case, ("P1",))
    assert set(written_notice_sends(case, "A", "D1")) == {"P1"}
    send(case, ("P2",))
    assert set(written_notice_sends(case, "A", "D1")) == {"P1", "P2"}
    decision(case, "D2", "approve")
    send(case, ("P1",), decision_id="D2", result="approve")
    assert set(written_notice_sends(case, "A", "D2")) == {"P1"}


@pytest.mark.spec("DL-19")
def test_actual_receipt_is_bound_to_decision_communication_and_person(case):
    original, copy = send(case)
    when = case.clock.now() + timedelta(days=1)
    record_receipt(case, copy, when, "actual", by="u")
    (copy_event,) = events_of(case, "A", "notice_received:N-01")
    assert valid_actual_receipt(case, "A", copy_event, party_id="P2")
    assert not valid_actual_receipt(case, "A", copy_event, party_id="P1")
    assert latest_actual_receipt(case, "A") is None
    assert latest_actual_receipt(case, "A", party_id="P2") == copy_event
    record_receipt(case, original, when, "presumed", by="u")
    presumed = events_of(case, "A", "EV-11")[-1]
    assert not valid_actual_receipt(case, "A", presumed)
    forged = record_event(
        case,
        "A",
        "EV-11",
        by="u",
        occurred_at=when,
        payload={
            "notice_id": "N-01",
            "communication_id": original,
            "received_at": when.isoformat(),
            "receipt_basis": "actual",
        },
    )
    assert not valid_actual_receipt(case, "A", forged)
    decision(case, "D2", "approve")
    assert latest_actual_receipt(case, "A", party_id="P2") is None
    assert latest_actual_receipt(case, "A", decision_id="D1", party_id="P2") == copy_event


@pytest.mark.spec("DL-19")
def test_receipt_of_an_earlier_valid_send_survives_a_retry(case):
    (original,) = send(case, ("P1",))
    send(case, ("P1",))
    record_receipt(case, original, case.clock.now() + timedelta(days=1), "actual", by="u")
    assert latest_actual_receipt(case, "A", party_id="P1") is not None


@pytest.mark.spec("DL-18", "DL-19")
def test_first_send_and_first_actual_receipt_are_preserved(case):
    (first,) = send(case, ("P1",))
    first_send = written_notice_sends(case, "A", "D1")["P1"]
    (second,) = send(case, ("P1",))
    assert written_notice_sends(case, "A", "D1")["P1"] == first_send
    when = case.clock.now() + timedelta(days=1)
    record_receipt(case, first, when, "actual", by="u")
    record_receipt(case, second, when + timedelta(days=10), "actual", by="u")
    assert latest_actual_receipt(case, "A", party_id="P1").payload["communication_id"] == first


def test_decision_recipient_snapshot_and_empty_application(case):
    event = record_event(
        case, "A", "EV-10", by="u", payload={"decision_id": "D1", "decision": "deny", "primary_applicant_ids": ["P2"]}
    )
    assert decision_notice_recipients(case, "A", event) == ["P2"]
    now = case.clock.now().isoformat()
    case.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('EMPTY', ?, 'u')", (now,))
    assert required_notice_recipients(case, "EMPTY") == []
    assert latest_actual_receipt(case, "EMPTY") is None


def test_nonreceipt_events_are_rejected_before_decision_lookup(case, monkeypatch):
    send(case, ("P1",))
    event = events_of(case, "A", "EV-11")[-1]
    monkeypatch.setattr("los.deadlines.fca_notice_evidence._decision", lambda *args: pytest.fail("decision lookup"))
    assert not valid_actual_receipt(case, "A", event, decision_id="D1")
