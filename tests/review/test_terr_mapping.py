"""TERR maps recorded loan facts; a modeled charter needs an explicit fixture marker."""

from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace

from los.review import terr

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)
AT = datetime(2027, 3, 8, 12, tzinfo=UTC)


def sample(monkeypatch):
    def fact(value, fid):
        return SimpleNamespace(value=value, fact_id=fid, collected_at=AT.isoformat())

    facts = {
        ("loan", "l", "consummated_at"): fact(AT, 1),
        ("purpose_allocation", "p", "use_of_proceeds"): fact("operating_inputs", 2),
        ("purpose_allocation", "p", "amount"): fact(Decimal("100000"), 3),
        ("application_party", "ap", "role"): fact("applicant", 4),
        ("application_party", "ap", "liability"): fact("primary", 5),
        ("application_party", "ap", "signs_note"): fact(True, 6),
        ("address", "ad", "address_type"): fact("operations", 7),
        ("address", "ad", "county_fips"): fact("19151", 8),
    }
    marker = {"value": "r"}

    def query(sql, args):
        if "FROM credit_request" in sql:
            result = [{"id": "r"}]
        elif "FROM loan " in sql:
            result = [{"id": "l"}]
        elif "FROM purpose_allocation" in sql:
            result = [{"id": "p"}]
        elif "FROM term_set" in sql:
            result = [{"term_set_id": 1, "amount": "100000", "recorded_at": AT.isoformat()}]
        elif "FROM app_setting" in sql:
            result = [marker] if marker else []
        elif "FROM application_party" in sql:
            result = [{"id": "ap", "party_id": "person"}]
        elif "FROM address" in sql:
            result = [{"id": "ad"}]
        else:
            raise AssertionError(sql)
        return SimpleNamespace(fetchall=lambda: result, fetchone=lambda: result[0] if result else None)

    def select(conn, key, day, **kwargs):
        if key.endswith("institution_type"):
            return SimpleNamespace(value="ACA", bundle_id="bundle", row_id="institution")
        assert day == date(2026, 12, 13)
        return SimpleNamespace(value=[{"county_fips": "19151"}], bundle_id="bundle", row_id="charter")

    monkeypatch.setattr(terr, "read_los_setting", select)
    monkeypatch.setattr(terr, "events_of", lambda *args: [SimpleNamespace(event_id=9, occurred_at=AT, recorded_at=AT)])
    rt = SimpleNamespace(
        conn=SimpleNamespace(execute=query),
        store=SimpleNamespace(get=lambda *key: facts.get(key)),
        params=SimpleNamespace(get=lambda key, day: ("ACA", 1) if key == "institution_type" else ({"19151"}, 2)),
    )
    return rt, facts, marker


def mapped(rt):
    return terr.operating_case(rt, "a", "r", "ref-r", NOW, b"secret")


def test_modeled_charter_is_explicit_and_scoped(monkeypatch):
    rt, _, marker = sample(monkeypatch)
    case, evidence = mapped(rt)
    assert case["case"]["operations_location"] == "wholly_within"
    assert next(e for e in evidence if e["field"] == "/operations_location")["source_type"] == "derived"
    assert "similar_credit_institutions" not in case["case"]
    marker.clear()
    assert "operations_location" not in mapped(rt)[0]["case"]


def test_changed_county_and_incomplete_purpose_do_not_infer_scope(monkeypatch):
    rt, facts, _ = sample(monkeypatch)
    facts[("address", "ad", "county_fips")].value = "19169"
    assert "operations_location" not in mapped(rt)[0]["case"]
    facts[("purpose_allocation", "p", "amount")].value = Decimal("99999")
    assert mapped(rt) is None


def test_territory_wire_accepts_derived_fixture_scope(seeded_rt, monkeypatch):
    from los.review.contract import DOMAINS, _request, _wire, input_digest
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=NOW)
    fake, _, _ = sample(monkeypatch)
    case, evidence = terr.operating_case(fake, "a", "r", request["request_ref"], NOW, b"secret")
    request["cases"][DOMAINS.index("terr")] = case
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
