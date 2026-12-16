"""HMDA mapping uses actual scoped action and only a locked FIG spread."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace

from los.review import hmda

NOW = datetime(2027, 3, 10, 12, tzinfo=UTC)
DAY = date(2027, 3, 8)
AT = datetime(2027, 3, 8, 12, tzinfo=UTC)


def sample(monkeypatch):
    def fact(value, fid):
        return SimpleNamespace(value=value, fact_id=fid, source="system_derived", collected_at=AT.isoformat())

    facts = {
        ("application", "a", "action_taken"): fact("originated", 1),
        ("application", "a", "action_taken_date"): fact(DAY, 2),
        ("pricing_terms", "p", "rate_spread"): fact(Decimal("1.720"), 3),
        ("pricing_terms", "p", "apr"): fact(Decimal("9.000"), 4),
        ("pricing_terms", "p", "apor"): fact(Decimal("7.280"), 5),
        ("pricing_terms", "p", "apor_table_date"): fact(date(2027, 3, 1), 6),
        ("pricing_terms", "p", "apor_term_used"): fact(30, 7),
        ("pricing_terms", "p", "rate_set_date"): fact(date(2027, 3, 3), 8),
        ("pricing_terms", "p", "rate_type"): fact("fixed", 9),
    }
    locked = [
        {
            "built_at": AT.isoformat(),
            "locked_at": NOW.isoformat(),
            "action_date": DAY.isoformat(),
            "spread": "1.720",
            "lineage": json.dumps([{"kind": "fact", "id": 3}]),
        }
    ]

    def query(sql, args):
        assert 'SELECT r."row"' not in sql
        return SimpleNamespace(fetchall=lambda: locked if "hmda_register_row" in sql else [{"id": "p"}])

    rt = SimpleNamespace(
        conn=SimpleNamespace(execute=query),
        store=SimpleNamespace(get=lambda *key: facts.get(key)),
        params=SimpleNamespace(get=lambda *args: ("Y", 1)),
    )
    monkeypatch.setattr(
        hmda,
        "events_of",
        lambda *args: [SimpleNamespace(event_id=1, occurred_at=AT, recorded_at=AT, payload={"to": "booked"})],
    )
    monkeypatch.setattr(
        hmda, "read_los_setting", lambda *args, **kwargs: SimpleNamespace(value=True, bundle_id="bundle", row_id="row")
    )

    def proof(field):
        return {
            "domain": "hpml",
            "field": field,
            "subject_ref": "ref-r",
            "request_ref": "ref-r",
            "source_type": "record",
            "source_ref": "ref-source",
            "source_version": "ref-version",
            "effective_at": AT.isoformat(),
            "recorded_at": AT.isoformat(),
            "event": "other",
            "purpose": "consumer",
            "meaning": "other",
            "unit": "none",
        }

    fields = [
        "/closed_end",
        "/secured_by_principal_dwelling",
        "/principal_obligation",
        "/rate_set_date",
        "/apr",
        "/apor",
        "/apor_reference/table_date",
        "/apor_reference/product",
        "/apor_reference/source",
    ]
    mortgage = (
        {
            "case": {
                "closed_end": True,
                "secured_by_principal_dwelling": True,
                "principal_obligation": Decimal("285000.00"),
                "rate_set_date": "2027-03-03",
                "apr": Decimal("9.000"),
                "apor": Decimal("7.280"),
                "apor_reference": {"table_date": "2027-03-01", "product": "ref-product", "source": "ref-source"},
            }
        },
        [proof(field) for field in fields],
    )
    return rt, facts, locked, mortgage


def scoped_inputs(mortgage, request_ref):
    slot, evidence = mortgage
    evidence = [{**item, "request_ref": request_ref, "subject_ref": request_ref} for item in evidence]
    proof = {**evidence[0], "domain": "trid", "field": "/consummation_date", "unit": "date", "event": "consummation"}
    return ({"case": {"consummation_date": "2027-03-08"}}, [proof]), (slot, evidence)


def mapped(rt, mortgage):
    trid, mortgage = scoped_inputs(mortgage, "ref-r")
    return hmda.mortgage_case(rt, "a", "r", "ref-r", NOW, b"secret", trid, mortgage, None)


def test_booked_case_and_locked_fig_are_bounded(monkeypatch):
    rt, _, _, mortgage = sample(monkeypatch)
    case, evidence = mapped(rt, mortgage)
    assert case["case"]["amount"] == 285000 and type(case["case"]["amount"]) is int
    assert case["case"]["reported_rate_spread"] == Decimal("1.720")
    assert next(e for e in evidence if e["field"] == "/reported_rate_spread")["meaning"] == "rate_spread"
    assert "lar" not in case["case"]


def test_missing_locked_or_stale_lineage_and_scope_stay_absent(monkeypatch):
    rt, facts, locked, mortgage = sample(monkeypatch)
    facts[("pricing_terms", "p", "apr")].collected_at = NOW.isoformat()
    assert "reported_rate_spread" not in mapped(rt, mortgage)[0]["case"]
    facts[("pricing_terms", "p", "apr")].collected_at = AT.isoformat()
    locked[0]["lineage"] = json.dumps([{"kind": "fact", "id": 999}])
    assert "reported_rate_spread" not in mapped(rt, mortgage)[0]["case"]
    locked.clear()
    assert "reported_rate_spread" not in mapped(rt, mortgage)[0]["case"]
    facts[("application", "a", "action_taken")].value = "denied"
    assert mapped(rt, mortgage) is None


def test_hmda_case_and_evidence_satisfy_wire(seeded_rt, monkeypatch):
    from los.review.contract import DOMAINS, _request, _wire, input_digest
    from los.review.snapshot import snapshot

    monkeypatch.setenv("RDD_REVIEW_REF_KEY", "synthetic-key-for-this-test-only-123")
    request = snapshot(seeded_rt, "s01-app-1", "s01-cr-1", "examiner", as_of=NOW)
    fake, _, _, mortgage = sample(monkeypatch)
    trid, mortgage = scoped_inputs(mortgage, request["request_ref"])
    case, evidence = hmda.mortgage_case(fake, "a", "r", request["request_ref"], NOW, b"secret", trid, mortgage, None)
    for item in evidence:
        item["request_ref"] = request["request_ref"]
    request["cases"][DOMAINS.index("hmda")] = case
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
