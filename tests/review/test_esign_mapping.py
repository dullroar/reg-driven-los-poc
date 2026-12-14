"""Electronic consent is tied to the actual recipient and communication."""

import json
from datetime import UTC, datetime
from types import SimpleNamespace

from los.review import esign

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)


def moment(day):
    return datetime(2027, 3, day, 12, tzinfo=UTC)


def sample(monkeypatch):
    row = {
        "communication_id": "n",
        "recipient_party_id": "p",
        "template_id": "N-08-LE",
        "sent_at": moment(5).isoformat(),
        "created_at": moment(5).isoformat(),
        "data_snapshot": json.dumps({"credit_request_id": "r"}),
    }
    consent = {
        "evidence_id": "e",
        "occurred_at": moment(2).isoformat(),
        "recorded_at": moment(4).isoformat(),
        "evidence": json.dumps(
            {"affirmative": True, "electronic_confirmation": True, "confirmation_at": moment(3).isoformat()}
        ),
    }

    def query(sql, args):
        return SimpleNamespace(
            fetchall=lambda: (
                [row] if "FROM communication WHERE" in sql else [] if "kind='withdrawal'" in sql else [consent]
            )
        )

    monkeypatch.setattr(
        esign,
        "events_of",
        lambda *args: [
            SimpleNamespace(occurred_at=moment(5), recorded_at=moment(5), payload={"communication_ids": ["n"]})
        ],
    )
    fact = SimpleNamespace(value="individual", fact_id=1, collected_at=moment(1).isoformat())
    rt = SimpleNamespace(conn=SimpleNamespace(execute=query), store=SimpleNamespace(get=lambda *args: fact))
    trid = ({"case": {"loan_estimate": {"delivery_method": "electronic"}}}, [])
    return rt, trid, row, consent


def mapped(rt, trid):
    return esign.consent_case(rt, "a", "r", trid, "ref-r", NOW, b"secret")


def test_linked_consent_has_no_unproved_compliance_claim(monkeypatch):
    rt, trid, _, _ = sample(monkeypatch)
    case, evidence = mapped(rt, trid)
    assert case["case"]["recipient_is_individual"] is True
    assert case["case"]["consent"]["confirmation_date"] == "2027-03-03"
    assert "writing_required" not in case["case"] and "electronic_record_used" not in case["case"]
    assert next(e for e in evidence if e["field"] == "/consent/affirmative")["source_type"] == "attestation"


def test_wrong_scope_and_unrecorded_confirmation_are_withheld(monkeypatch):
    rt, trid, row, consent = sample(monkeypatch)
    row["data_snapshot"] = json.dumps({"credit_request_id": "other"})
    assert mapped(rt, trid) is None
    row["data_snapshot"] = json.dumps({"credit_request_id": "r"})
    consent["recorded_at"] = moment(2).isoformat()
    assert mapped(rt, trid) is None


def test_snapshot_wire_accepts_linked_consent(seeded_rt, monkeypatch):
    from los.review.contract import _request, _wire
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, trid, _, _ = sample(monkeypatch)
    mapper = esign.consent_case
    monkeypatch.setattr(
        esign, "consent_case", lambda rt, app, req, src, ref, now, key: mapper(fake, "a", "r", trid, ref, now, key)
    )
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=NOW)
    lock, docs, _ = _wire()
    _request(
        request,
        lock,
        docs["contracts/request-1.1.schema.json"],
        docs["contracts/ybs-evidence-1.1.schema.json"],
        docs["contracts/native/ybs.json"],
    )


def test_withdrawal_requires_explicit_scope_and_separate_recorded_times(monkeypatch):
    import json
    from types import SimpleNamespace

    monkeypatch.setattr(esign, "_withdrawal_policy", lambda *_: True)
    received = moment(6)
    row = {
        "evidence_id": "w",
        "occurred_at": received.isoformat(),
        "received_at": received.isoformat(),
        "effective_at": moment(7).isoformat(),
        "recorded_at": moment(8).isoformat(),
        "notice_ids": json.dumps(["N-08-LE"]),
    }
    rt = SimpleNamespace(conn=SimpleNamespace(execute=lambda *args: SimpleNamespace(fetchall=lambda: [row])))
    case, evidence = {}, []
    esign._withdrawal(
        rt, "a", "p", "N-08-LE", moment(3), NOW, case, lambda *args, **kwargs: evidence.append((args, kwargs))
    )
    assert case["withdrawal"] == {"withdrew": True, "received_date": "2027-03-06", "effective_date": "2027-03-07"}
    assert len(evidence) == 3
    row["notice_ids"] = json.dumps(["N-08-CD"])
    case.clear()
    esign._withdrawal(rt, "a", "p", "N-08-LE", moment(3), NOW, case, lambda *args, **kwargs: None)
    assert "withdrawal" not in case
    row["notice_ids"] = json.dumps(["N-08-LE"])
    row["effective_at"] = moment(9).isoformat()
    esign._withdrawal(rt, "a", "p", "N-08-LE", moment(3), NOW, case, lambda *args, **kwargs: None)
    assert "withdrawal" not in case


def test_same_day_withdrawal_keeps_times_only_in_evidence(monkeypatch):
    import json
    from types import SimpleNamespace

    monkeypatch.setattr(esign, "_withdrawal_policy", lambda *_: True)
    received = moment(6)
    effective = received.replace(minute=2)
    recorded = received.replace(minute=5)
    row = {
        "evidence_id": "w",
        "occurred_at": received.isoformat(),
        "received_at": received.isoformat(),
        "effective_at": effective.isoformat(),
        "recorded_at": recorded.isoformat(),
        "notice_ids": json.dumps(["N-08-LE"]),
    }
    rt = SimpleNamespace(conn=SimpleNamespace(execute=lambda *args: SimpleNamespace(fetchall=lambda: [row])))
    case, evidence = {}, []
    esign._withdrawal(
        rt, "a", "p", "N-08-LE", moment(3), NOW, case, lambda *args, **kwargs: evidence.append((args, kwargs))
    )
    assert case["withdrawal"]["received_date"] == case["withdrawal"]["effective_date"] == "2027-03-06"
    assert evidence[1][0][2] == received and evidence[2][0][2] == effective
