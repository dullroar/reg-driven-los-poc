"""HVCRE receives the single actual collateral and originated amount."""

from datetime import UTC, datetime
from types import SimpleNamespace

from los.review import hvcre

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)
AT = datetime(2027, 3, 8, 12, tzinfo=UTC)


def sample(monkeypatch):
    def fact(value, fid):
        return SimpleNamespace(value=value, fact_id=fid, collected_at=AT.isoformat())

    facts = {("loan", "l", "consummated_at"): fact(AT, 1), ("collateral", "c", "collateral_type"): fact("crops", 2)}
    links = [{"collateral_id": "c"}]

    def query(sql, args):
        if "FROM credit_request" in sql:
            result = [{"id": "r"}]
        elif "FROM loan " in sql:
            result = [{"id": "l"}]
        elif "FROM collateral_link" in sql:
            result = links
        elif "FROM term_set" in sql:
            result = [{"term_set_id": 1, "amount": "425000.00", "recorded_at": AT.isoformat()}]
        else:
            raise AssertionError(sql)
        return SimpleNamespace(fetchall=lambda: result, fetchone=lambda: result[0] if result else None)

    monkeypatch.setattr(hvcre, "events_of", lambda *args: [SimpleNamespace(event_id=9, occurred_at=AT, recorded_at=AT)])
    rt = SimpleNamespace(conn=SimpleNamespace(execute=query), store=SimpleNamespace(get=lambda *key: facts.get(key)))
    return rt, facts, links


def mapped(rt):
    return hvcre.facility_case(rt, "a", "r", "ref-r", NOW, b"secret")


def test_recorded_crops_and_originated_amount(monkeypatch):
    rt, _, _ = sample(monkeypatch)
    case, evidence = mapped(rt)
    assert case["case"] == {
        "loan_date": "2027-03-08",
        "credit_facility_amount": 425000,
    }
    assert len(evidence) == 2


def test_changed_or_ambiguous_collateral_is_not_inferred(monkeypatch):
    rt, facts, links = sample(monkeypatch)
    facts[("collateral", "c", "collateral_type")].value = "dwelling_1_4"
    assert mapped(rt)[0]["case"]["secured_by_land_or_improved_real_property"] is True
    facts[("collateral", "c", "collateral_type")].value = "manufactured_home"
    assert mapped(rt) is None
    links.append({"collateral_id": "other"})
    assert mapped(rt) is None


def test_recorded_loan_date_requires_matching_consummation_event(monkeypatch):
    rt, facts, _ = sample(monkeypatch)
    original_query = rt.conn.execute
    event = SimpleNamespace(event_id=9, occurred_at=AT, recorded_at=AT)
    monkeypatch.setattr(hvcre, "events_of", lambda *args: [event])

    def query(sql, args):
        if "FROM term_set" in sql:
            row = {"term_set_id": 1, "amount": "425000.00", "recorded_at": event.occurred_at.isoformat()}
            return SimpleNamespace(fetchone=lambda: row)
        return original_query(sql, args)

    rt.conn.execute = query
    for day in ("2024-12-31", "2025-01-01", "2025-12-31", "2026-01-01", "2026-01-02"):
        instant = datetime.fromisoformat(day + "T12:00:00+00:00")
        event.occurred_at = event.recorded_at = instant
        facts[("loan", "l", "consummated_at")].value = instant
        for fact in facts.values():
            fact.collected_at = instant.isoformat()
        case, _ = mapped(rt)
        assert case["case"]["loan_date"] == day
        assert "material_change_after_closing" not in case["case"]
    event.occurred_at = datetime(2026, 1, 1, 12, tzinfo=UTC)
    assert mapped(rt) is None
    monkeypatch.setattr(hvcre, "events_of", lambda *args: [])
    assert mapped(rt) is None


def test_hvcre_wire_uses_only_scoped_facts(seeded_rt, monkeypatch):
    from los.review.contract import DOMAINS, _request, _wire, input_digest
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=NOW)
    rt, _, _ = sample(monkeypatch)
    case, evidence = hvcre.facility_case(rt, "a", "r", request["request_ref"], NOW, b"secret")
    request["cases"][DOMAINS.index("hvcre")] = case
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
