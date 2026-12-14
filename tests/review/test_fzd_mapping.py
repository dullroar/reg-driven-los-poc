"""Flood mapping uses the one building and determination actually on file."""

import hashlib
import json
from datetime import UTC, date, datetime
from types import SimpleNamespace

from los.review import fzd

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)
ORIGIN = datetime(2027, 3, 8, 12, tzinfo=UTC)


def sample(monkeypatch):
    def fact(value, ident):
        return SimpleNamespace(value=value, fact_id=ident, collected_at="2027-03-02T12:00:00+00:00")

    facts = {
        ("loan", "l", "consummated_at"): fact(ORIGIN, 1),
        ("structure", "s", "structure_kind"): fact("building", 2),
        ("credit_request", "r", "term_months"): fact(360, 3),
        ("collateral_link", "link", "lien_position"): fact(1, 4),
        ("flood_determination", "f", "determination_date"): fact(date(2027, 3, 1), 5),
        ("flood_determination", "f", "in_sfha"): fact("Y", 6),
        ("flood_determination", "f", "structure_id"): fact("s", 7),
    }
    groups = {
        "credit_request": [{"id": "r"}],
        "collateral_link": [{"id": "link", "collateral_id": "c"}],
        "loan": [{"id": "l"}],
        "structure": [{"id": "s"}],
        "flood_determination": [{"id": "f"}],
    }

    def query(sql, args):
        name = next(name for name in groups if "FROM " + name + " " in sql)
        return SimpleNamespace(fetchall=lambda: groups[name])

    monkeypatch.setattr(
        fzd, "events_of", lambda *args: [SimpleNamespace(event_id=10, occurred_at=ORIGIN, recorded_at=ORIGIN)]
    )
    rt = SimpleNamespace(conn=SimpleNamespace(execute=query), store=SimpleNamespace(get=lambda *key: facts.get(key)))
    return rt, facts, groups


def mapped(rt):
    return fzd.flood_case(rt, "a", "r", "ref-request", NOW, b"secret")


def test_recorded_flood_facts(monkeypatch):
    rt, _, _ = sample(monkeypatch)
    case, evidence = mapped(rt)
    assert case["case"] == {
        "transaction_type": "make",
        "transaction_date": "2027-03-08",
        "term_months": 360,
        "lien_position": "first",
        "collateral": {"structure": "building"},
        "determination": {"date": "2027-03-01"},
        "sfha": {"in_sfha": True},
    }
    assert len(evidence) == 7


def test_changed_scope_and_missing_do_not_invent_findings(monkeypatch):
    rt, facts, groups = sample(monkeypatch)
    facts[("flood_determination", "f", "determination_date")].value = date(2027, 3, 9)
    case, _ = mapped(rt)
    assert "sfha" not in case["case"] and "determination" not in case["case"]
    facts[("flood_determination", "f", "determination_date")].value = date(2027, 3, 1)
    facts[("flood_determination", "f", "structure_id")].value = "another"
    case, _ = mapped(rt)
    assert "sfha" not in case["case"] and "determination" not in case["case"]
    groups["structure"].append({"id": "second"})
    assert mapped(rt) is None


def test_notice_requires_matching_recorded_request_building_and_communication(monkeypatch):
    rt, _, groups = sample(monkeypatch)
    send = datetime(2027, 3, 2, 12, tzinfo=UTC)
    payload = {
        "notice_id": "N-06",
        "credit_request_id": "r",
        "communication_ids": ["comm"],
        "method": "in_person",
        "sent_at": send.isoformat(),
    }
    sent = SimpleNamespace(event_id=11, occurred_at=send, recorded_at=send, payload=payload)
    close = SimpleNamespace(event_id=10, occurred_at=ORIGIN, recorded_at=ORIGIN)
    monkeypatch.setattr(fzd, "events_of", lambda rt, app, kind: [sent] if kind == "notice_sent:N-06" else [close])
    content = "notice"
    row = {
        "template_id": "N-06",
        "is_copy": 0,
        "method": "in_person",
        "sent_at": send.isoformat(),
        "created_at": send.isoformat(),
        "content": content,
        "content_sha256": hashlib.sha256(content.encode()).hexdigest(),
        "data_snapshot": json.dumps({"credit_request_id": "r", "flood_buildings": [{"structure_id": "s"}]}),
    }
    groups["communication"] = [row]
    case, proof = mapped(rt)
    assert case["case"]["notice"] == {"borrower_date": "2027-03-02"}
    assert any(item["field"] == "/notice/borrower_date" for item in proof)
    row["data_snapshot"] = json.dumps({"credit_request_id": "r", "flood_buildings": [{"structure_id": "other"}]})
    assert "notice" not in mapped(rt)[0]["case"]
    row["data_snapshot"] = json.dumps({"credit_request_id": "r", "flood_buildings": [{"structure_id": "s"}]})
    row["content_sha256"] = "broken"
    assert "notice" not in mapped(rt)[0]["case"]


def test_snapshot_wire_accepts_flood_evidence(seeded_rt, monkeypatch):
    from los.review.contract import _request, _wire
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, _, _ = sample(monkeypatch)
    mapper = fzd.flood_case
    monkeypatch.setattr(fzd, "flood_case", lambda rt, app, req, ref, now, key: mapper(fake, "a", "r", ref, now, key))
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=NOW)
    lock, docs, _ = _wire()
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )
