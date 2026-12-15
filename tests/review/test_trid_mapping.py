"""TRID is based on the sixth receipt and scoped disclosure records."""

import hashlib
import json
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace

from los.review import trid
from los.workflow.events import TRID_ELEMENTS

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)


def moment(day):
    return datetime(2027, 3, day, 12, tzinfo=UTC)


def event(n, day, payload):
    return SimpleNamespace(event_id=n, occurred_at=moment(day), recorded_at=moment(day), payload=payload)


def fact(value, ident):
    return SimpleNamespace(value=value, fact_id=ident, collected_at=moment(1).isoformat())


def sample(monkeypatch):
    facts = {
        ("credit_request", "r", "credit_form"): fact("closed_end", 1),
        ("collateral", "c", "collateral_type"): fact("dwelling_1_4", 2),
        ("loan", "l", "consummated_at"): fact(moment(8), 3),
        ("purpose_allocation", "p", "purpose_class"): fact("personal_family_household", 4),
        ("purpose_allocation", "p", "amount"): fact(Decimal("100000"), 5),
    }
    raw = "rendered notice"
    notice = {
        "communication_id": "n",
        "method": "us_mail",
        "sent_at": moment(5).isoformat(),
        "created_at": moment(5).isoformat(),
        "received_at": moment(6).isoformat(),
        "receipt_basis": "actual",
        "data_snapshot": json.dumps({"credit_request_id": "r"}),
        "content": raw,
        "content_sha256": hashlib.sha256(raw.encode()).hexdigest(),
    }
    events = {
        "EV-02": [event(i + 1, i + 1, {"element": el}) for i, el in enumerate(TRID_ELEMENTS)],
        "EV-03": [event(20, 6, {"last_element": TRID_ELEMENTS[-1]})],
        "EV-16": [event(21, 8, {})],
        "EV-05": [event(22, 5, {"communication_ids": ["n"]})],
        "notice_sent:N-08-CD": [],
        "notice_received:N-08-LE": [
            event(
                23,
                6,
                {
                    "notice_id": "N-08-LE",
                    "communication_id": "n",
                    "receipt_basis": "actual",
                    "receipt_note": "Signed receipt",
                    "received_at": moment(6).isoformat(),
                },
            )
        ],
    }

    def query(sql, args):
        if "FROM credit_request" in sql:
            values = [{"id": "r"}]
        elif "FROM collateral_link" in sql:
            values = [{"collateral_id": "c"}]
        elif "FROM loan " in sql:
            values = [{"id": "l"}]
        elif "FROM purpose_allocation" in sql:
            values = [{"id": "p"}]
        elif "FROM term_set" in sql:
            values = [{"term_set_id": 1, "amount": "100000", "recorded_at": moment(7).isoformat()}]
        elif "FROM communication" in sql:
            values = [notice] if args[1] == "N-08-LE" else []
        else:
            raise AssertionError(sql)
        return SimpleNamespace(fetchall=lambda: values)

    monkeypatch.setattr(trid, "events_of", lambda rt, app, kind=None: events.get(kind, []))
    rt = SimpleNamespace(conn=SimpleNamespace(execute=query), store=SimpleNamespace(get=lambda *key: facts.get(key)))
    return rt, facts, events, notice


def mapped(rt):
    return trid.timing_case(rt, "a", "r", "ref-request", NOW, b"secret")


def test_sixth_receipt_scoped_disclosure_and_purpose(monkeypatch):
    rt, _, _, _ = sample(monkeypatch)
    case, evidence = mapped(rt)
    assert case["case"]["application_received_date"] == "2027-03-06"
    assert case["case"]["consumer_purpose"] is True
    assert case["case"]["loan_estimate"] == {
        "delivery_date": "2027-03-05",
        "delivery_method": "mail",
        "receipt_date": "2027-03-06",
        "receipt_evidence_documented": True,
    }
    assert next(e for e in evidence if e["field"] == "/application_received_date")["event"] == "receipt"


def test_missing_or_changed_evidence_never_invents_receipt(monkeypatch):
    rt, facts, events, notice = sample(monkeypatch)
    events["EV-02"].pop()
    assert mapped(rt) is None
    events["EV-02"].append(event(6, 6, {"element": TRID_ELEMENTS[-1]}))
    notice["data_snapshot"] = json.dumps({"credit_request_id": "other"})
    facts[("purpose_allocation", "p", "amount")].value = Decimal("1")
    case, _ = mapped(rt)
    assert "loan_estimate" not in case["case"] and "consumer_purpose" not in case["case"]


def test_receipt_requires_the_correct_event_and_actual_documented_basis(monkeypatch):
    rt, _, events, notice = sample(monkeypatch)
    receipt = events["notice_received:N-08-LE"].pop()
    events["EV-14"] = [receipt]
    assert "receipt_date" not in mapped(rt)[0]["case"]["loan_estimate"]
    events["notice_received:N-08-LE"] = [receipt]
    receipt.payload["notice_id"] = "N-08-CD"
    assert "receipt_date" not in mapped(rt)[0]["case"]["loan_estimate"]
    receipt.payload["notice_id"] = "N-08-LE"
    receipt.payload["receipt_note"] = " "
    assert "receipt_date" not in mapped(rt)[0]["case"]["loan_estimate"]
    receipt.payload["receipt_note"] = "Signed receipt"
    notice["receipt_basis"] = "presumed"
    assert "receipt_date" not in mapped(rt)[0]["case"]["loan_estimate"]


def test_closing_disclosure_receipt_requires_ev14_and_the_matching_notice(monkeypatch):
    rt, _, events, notice = sample(monkeypatch)
    cd = {**notice, "communication_id": "cd"}
    execute = rt.conn.execute

    def query(sql, args):
        if "FROM communication" in sql and args[1] == "N-08-CD":
            return SimpleNamespace(fetchall=lambda: [cd])
        return execute(sql, args)

    rt.conn.execute = query
    events["notice_sent:N-08-CD"] = [event(30, 5, {"communication_ids": ["cd"]})]
    receipt = event(
        31,
        6,
        {
            "notice_id": "N-08-CD",
            "communication_id": "cd",
            "receipt_basis": "actual",
            "receipt_note": "Acknowledged",
            "received_at": moment(6).isoformat(),
        },
    )
    events["notice_received:N-08-LE"].append(receipt)
    assert "receipt_date" not in mapped(rt)[0]["case"]["closing_disclosure"]
    events["EV-14"] = [receipt]
    assert mapped(rt)[0]["case"]["closing_disclosure"]["receipt_date"] == "2027-03-06"
    receipt.payload["notice_id"] = "N-08-LE"
    assert "receipt_date" not in mapped(rt)[0]["case"]["closing_disclosure"]


def test_snapshot_wire_accepts_trid_evidence(seeded_rt, monkeypatch):
    from los.review.contract import _request, _wire
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, _, _, _ = sample(monkeypatch)
    mapper = trid.timing_case
    monkeypatch.setattr(trid, "timing_case", lambda rt, app, req, ref, now, key: mapper(fake, "a", "r", ref, now, key))
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=NOW)
    lock, docs, _ = _wire()
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )


def test_future_dated_record_does_not_establish_actual_completion(monkeypatch):
    rt, _, events, _ = sample(monkeypatch)
    events["EV-02"][-1].recorded_at = moment(5)
    assert mapped(rt) is None


def test_pending_event_requires_six_receipts_and_no_closing(monkeypatch):
    rt, _, events, _ = sample(monkeypatch)
    execute = rt.conn.execute
    rt.conn.execute = lambda sql, args: (
        SimpleNamespace(fetchall=lambda: []) if "FROM loan " in sql else execute(sql, args)
    )
    events["EV-16"] = []
    assert trid.awaiting_consummation(rt, "a", "r", NOW)
    events["EV-02"].pop()
    assert not trid.awaiting_consummation(rt, "a", "r", NOW)
    events["EV-02"].append(event(6, 6, {"element": TRID_ELEMENTS[-1]}))
    events["EV-16"] = [event(21, 8, {})]
    assert not trid.awaiting_consummation(rt, "a", "r", NOW)


def test_pending_state_is_wire_valid(seeded_rt, monkeypatch):
    from los.review.contract import _request, _wire
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    monkeypatch.setattr(trid, "timing_case", lambda *args: None)
    monkeypatch.setattr(trid, "awaiting_consummation", lambda *args: True)
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner")
    entry = next(e for e in request["cases"] if e["domain"] == "trid")
    assert entry == {"domain": "trid", "state": "missing", "reason": "pending_event"}
    lock, docs, _ = _wire()
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )
