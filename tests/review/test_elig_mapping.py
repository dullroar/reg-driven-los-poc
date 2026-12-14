"""Eligibility mapping selects one evidenced primary borrower."""

from datetime import UTC, datetime
from types import SimpleNamespace

from los.review import elig

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)


def sample():
    def fact(value, ident):
        return SimpleNamespace(value=value, fact_id=ident, collected_at="2027-03-01T12:00:00+00:00")

    facts = {
        ("credit_decision", "d", "decided_at"): fact(datetime(2027, 3, 3, 12, tzinfo=UTC), 1),
        ("application_party", "ap", "role"): fact("borrower", 2),
        ("application_party", "ap", "liability"): fact("primary", 3),
        ("application_party", "ap", "signs_note"): fact(True, 4),
        ("party", "p", "party_kind"): fact("individual", 5),
        ("party", "p", "citizenship_status"): fact("us_citizen", 8),
        ("party", "p", "produces_agricultural_products"): fact("Y", 6),
        ("party", "p", "owns_agricultural_land"): fact("N", 7),
    }
    groups = {
        "credit_request": [{"id": "r"}],
        "credit_decision": [{"id": "d", "created_at": "2027-03-03T12:00:00+00:00"}],
        "application_party": [{"id": "ap", "party_id": "p"}],
    }

    def query(sql, args):
        name = next(name for name in groups if "FROM " + name + " " in sql)
        return SimpleNamespace(fetchall=lambda: groups[name])

    rt = SimpleNamespace(conn=SimpleNamespace(execute=query), store=SimpleNamespace(get=lambda *key: facts.get(key)))
    return rt, facts, groups


def mapped(rt):
    return elig.eligibility_case(rt, "a", "r", "ref-request", NOW, b"secret")


def test_recorded_borrower_facts_do_not_invent_relied_path():
    rt, _, _ = sample()
    case, _ = mapped(rt)
    assert case["case"] == {
        "transaction_date": "2027-03-03",
        "borrower_type": "individual",
        "citizenship_status": "us_citizen",
        "owns_agricultural_land": False,
        "produces_agricultural_products": True,
    }


def test_changed_role_or_missing_facts_are_limited():
    rt, facts, _ = sample()
    del facts[("party", "p", "produces_agricultural_products")]
    facts[("party", "p", "citizenship_status")].value = "qualifying_visa"
    assert "produces_agricultural_products" not in mapped(rt)[0]["case"]
    assert "citizenship_status" not in mapped(rt)[0]["case"]
    facts[("application_party", "ap", "liability")].value = "secondary"
    assert mapped(rt) is None


def test_snapshot_wire_accepts_borrower_facts(seeded_rt, monkeypatch):
    from los.review.contract import _request, _wire
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    fake, _, _ = sample()
    mapper = elig.eligibility_case
    monkeypatch.setattr(
        elig, "eligibility_case", lambda rt, app, req, ref, now, key: mapper(fake, "a", "r", ref, now, key)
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
