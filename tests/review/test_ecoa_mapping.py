"""Scoped ECOA action evidence must come from the selected LOS records."""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from los.review.ecoa import action_case

NOW = datetime.fromisoformat("2027-03-10T12:00:00+00:00")


def fact(value, ident, collected="2027-03-03T12:00:00+00:00"):
    return SimpleNamespace(value=value, fact_id=ident, collected_at=collected)


class Connection:
    def __init__(self):
        self.requests = [{"id": "r"}]
        self.decisions = [{"id": "d", "created_at": "2027-03-03T12:00:00+00:00"}]
        self.notices = [
            {"communication_id": "n", "sent_at": "2027-03-04T12:00:00+00:00", "created_at": "2027-03-04T12:00:00+00:00"}
        ]

    def execute(self, query, args):
        assert args == ("a",)
        rows = (
            self.requests
            if "FROM credit_request" in query
            else self.decisions
            if "FROM credit_decision" in query
            else self.notices
        )
        return SimpleNamespace(fetchall=lambda: rows)


def runtime():
    facts = {
        ("application", "a", "received_at"): fact(datetime(2027, 3, 1, 12, tzinfo=UTC), 1),
        ("credit_decision", "d", "decision"): fact("deny", 2),
        ("credit_decision", "d", "decided_at"): fact(datetime(2027, 3, 3, 12, tzinfo=UTC), 3),
    }
    return SimpleNamespace(conn=Connection(), store=SimpleNamespace(get=lambda *key: facts.get(key))), facts


@pytest.fixture(autouse=True)
def scoped_written_notice_fixture(monkeypatch):
    """Provide explicit decision-linked send proof for this module's fake runtime."""
    from los.deadlines import fca_notice_evidence

    original = fca_notice_evidence.written_notice_sends
    original_decision = fca_notice_evidence._decision
    original_recipients = fca_notice_evidence.decision_notice_recipients

    def written(rt, app, decision_id, *, communication_id=None):
        if isinstance(rt.conn, Connection):
            if app != "a" or decision_id != "d" or communication_id not in (None, "n"):
                return {}
            sent = datetime.fromisoformat("2027-03-04T12:00:00+00:00")
            return {"p": SimpleNamespace(event_id=10, occurred_at=sent, recorded_at=sent)}
        return original(rt, app, decision_id, communication_id=communication_id)

    def decision(rt, app, decision_id):
        if isinstance(rt.conn, Connection):
            at = datetime.fromisoformat("2027-03-03T12:00:00+00:00")
            return SimpleNamespace(occurred_at=at, recorded_at=at)
        return original_decision(rt, app, decision_id)

    def recipients(rt, app, event):
        return ["p"] if isinstance(rt.conn, Connection) else original_recipients(rt, app, event)

    monkeypatch.setattr(fca_notice_evidence, "written_notice_sends", written)
    monkeypatch.setattr(fca_notice_evidence, "_decision", decision)
    monkeypatch.setattr(fca_notice_evidence, "decision_notice_recipients", recipients)


def mapped(rt):
    # The aggregate regression imports this module with runpy, without pytest fixtures.
    from unittest.mock import patch

    sent = datetime.fromisoformat("2027-03-04T12:00:00+00:00")
    decided = datetime.fromisoformat("2027-03-03T12:00:00+00:00")
    event = SimpleNamespace(event_id=10, occurred_at=sent, recorded_at=sent)
    proof = {
        "_decision": lambda *_args: SimpleNamespace(occurred_at=decided, recorded_at=decided),
        "decision_notice_recipients": lambda *_args: ["p"],
        "written_notice_sends": lambda *_args, **_kwargs: {"p": event},
    }
    with patch.multiple("los.deadlines.fca_notice_evidence", **proof):
        return action_case(rt, "a", "r", "ref-request", NOW, b"test-secret")


def test_recorded_denial_and_notice_and_fact_lineage():
    rt, _ = runtime()
    result, evidence = mapped(rt)
    assert result["case"] == {
        "application_received_date": "2027-03-01",
        "decision_type": "denied",
        "decision_date": "2027-03-03",
        "review_date": "2027-03-10",
        "notice": {"sent": True, "date": "2027-03-04"},
    }
    assert next(e for e in evidence if e["field"] == "/application_received_date")["meaning"] == "application_receipt"
    assert all(e["request_ref"] == "ref-request" for e in evidence)


def test_changed_and_missing_evidence_remains_limited(monkeypatch):
    monkeypatch.setattr("los.review.ecoa.events_of", lambda *args: [])
    rt, facts = runtime()
    facts[("credit_decision", "d", "decision")].value = "counteroffer"
    assert mapped(rt)[0]["case"]["counteroffer"]["notice_sent"] is True
    rt.conn.notices = []
    assert "counteroffer" not in mapped(rt)[0]["case"]
    rt.conn.requests.append({"id": "another"})
    assert mapped(rt) is None
    rt.conn.requests.pop()
    del facts[("credit_decision", "d", "decided_at")]
    assert mapped(rt) is None


def test_mapped_case_satisfies_wire_contract(seeded_rt, monkeypatch):
    from los.review.contract import DOMAINS, _request, _wire, input_digest
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=NOW)
    rt, _ = runtime()
    case, evidence = action_case(rt, "a", "r", request["request_ref"], NOW, b"test-secret")
    request["cases"][DOMAINS.index("ecoa")] = case
    request["evidence"].extend(evidence)
    request["input_digest"] = input_digest(request)
    lock, docs, _ = _wire()
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )


def test_snapshot_reuses_same_action_and_notice_for_brr(seeded_rt, monkeypatch):
    from los.review import ecoa
    from los.review.contract import _request, _wire
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, _ = runtime()
    monkeypatch.setattr(
        ecoa, "action_case", lambda rt, app, req, ref, now, key: action_case(fake, "a", "r", ref, now, key)
    )
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=NOW)
    cases = {item["domain"]: item for item in request["cases"]}
    assert cases["brr"]["case"]["decision"] == "denied"
    assert cases["brr"]["case"]["decision_date"] == cases["ecoa"]["case"]["decision_date"]
    assert cases["brr"]["case"]["decision_notice"] == cases["ecoa"]["case"]["notice"]
    evidence = {(item["domain"], item["field"]): item for item in request["evidence"]}
    assert evidence["brr", "/decision_notice/date"]["source_ref"] == evidence["ecoa", "/notice/date"]["source_ref"]
    lock, docs, _ = _wire()
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )


def test_counteroffer_acceptance_is_scoped_to_decision_and_request(monkeypatch):
    rt, facts = runtime()
    facts[("credit_decision", "d", "decision")].value = "counteroffer"
    accepted = SimpleNamespace(
        event_id=42, occurred_at=NOW, recorded_at=NOW, payload={"decision_id": "d", "approved_request_ids": ["r"]}
    )
    monkeypatch.setattr("los.review.ecoa.events_of", lambda *args: [accepted])
    case, evidence = mapped(rt)
    assert case["case"]["counteroffer"]["accepted"] is True
    assert any(e["field"] == "/counteroffer/accepted" for e in evidence)
    accepted.payload["decision_id"] = "other"
    assert "accepted" not in mapped(rt)[0]["case"]["counteroffer"]
    accepted.payload["decision_id"] = "d"
    accepted.payload["approved_request_ids"] = ["other"]
    assert "accepted" not in mapped(rt)[0]["case"]["counteroffer"]


def test_combined_notice_and_explicit_decline_share_scoped_evidence(monkeypatch):
    rt, facts = runtime()
    facts[("credit_decision", "d", "decision")].value = "counteroffer"
    trigger = SimpleNamespace(event_id=50, occurred_at=NOW, recorded_at=NOW, payload={"decision_id": "d"})
    sent = SimpleNamespace(event_id=49, occurred_at=NOW, recorded_at=NOW)
    declined = SimpleNamespace(
        event_id=51,
        occurred_at=NOW,
        recorded_at=NOW,
        payload={"from": "counter_offered", "to": "denied", "reason": "Counteroffer refused."},
    )
    events = {"counteroffer_notified": [trigger], "counteroffer_accepted": [], "state_changed": [declined]}
    monkeypatch.setattr("los.review.ecoa.events_of", lambda rt, app, kind: events[kind])
    monkeypatch.setattr("los.deadlines.notice_clocks.combined_counteroffer_notice", lambda *args: sent)
    slot, evidence = mapped(rt)
    assert slot["case"]["counteroffer"] == {"notice_sent": True, "notice_date": "2027-03-10", "accepted": False}
    assert slot["case"]["notice"] == {"sent": True, "date": "2027-03-10"}
    evidence = {e["field"]: e for e in evidence}
    assert evidence["/notice/date"]["source_ref"] == evidence["/counteroffer/notice_date"]["source_ref"]
    assert evidence["/counteroffer/accepted"]["source_ref"] != evidence["/notice/date"]["source_ref"]
    events["state_changed"] = []
    assert "accepted" not in mapped(rt)[0]["case"]["counteroffer"]
    monkeypatch.setattr("los.deadlines.notice_clocks.combined_counteroffer_notice", lambda *args: None)
    assert "notice" not in mapped(rt)[0]["case"]
    events["state_changed"] = [declined, declined]
    assert "accepted" not in mapped(rt)[0]["case"]["counteroffer"]


def test_decline_is_not_inferred_from_expiry_or_conflicting_acceptance(monkeypatch):
    rt, facts = runtime()
    facts[("credit_decision", "d", "decision")].value = "counteroffer"
    transition = SimpleNamespace(
        event_id=51,
        occurred_at=NOW,
        recorded_at=NOW,
        payload={"from": "counter_offered", "to": "denied", "reason": "The counteroffer expired."},
    )
    accepted = SimpleNamespace(
        event_id=52,
        occurred_at=NOW,
        recorded_at=NOW,
        payload={"decision_id": "d", "approved_request_ids": ["r"]},
    )
    events = {"counteroffer_notified": [], "counteroffer_accepted": [], "state_changed": [transition]}
    monkeypatch.setattr("los.review.ecoa.events_of", lambda rt, app, kind: events[kind])
    assert "accepted" not in mapped(rt)[0]["case"]["counteroffer"]
    transition.payload["reason"] = "Counteroffer refused."
    events["counteroffer_accepted"] = [accepted]
    assert "accepted" not in mapped(rt)[0]["case"]["counteroffer"]
    events["counteroffer_accepted"] = []
    transition.recorded_at = NOW.replace(day=11)
    assert "accepted" not in mapped(rt)[0]["case"]["counteroffer"]
