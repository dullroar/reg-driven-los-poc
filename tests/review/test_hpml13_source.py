"""The optional county basis must still match the selected current source facts."""

from datetime import date, datetime
from types import SimpleNamespace

from los.review.hpml import county_limit_scope


def test_selected_county_is_bound_to_exact_current_facts(monkeypatch):
    from los import params
    from los.services import valuation

    now = datetime.fromisoformat("2027-03-03T09:00:00-06:00")
    at = "2027-03-01T09:00:00-06:00"

    def fact(value, ident, *, source="staff_observed"):
        return SimpleNamespace(value=value, fact_id=ident, collected_at=at, source=source)

    selection = {
        "collateral_id": "c",
        "county_fips": "08013",
        "units": 1,
        "year": 2027,
        "rate_set_date": "2027-03-01",
        "pricing_terms_id": "p",
        "amount": "885500",
        "source_sha256": "hash",
        "bundle_id": "bundle",
    }
    facts = {
        ("collateral", "c", "county_fips"): fact("08013", 1),
        ("collateral", "c", "residential_units"): fact(1, 2),
        ("pricing_terms", "p", "rate_set_date"): fact(date(2027, 3, 1), 3),
        ("credit_request", "r", "hpml_limit_evidence"): fact(selection, 4, source="system_derived"),
        ("loan", "l", "consummated_at"): fact(datetime.fromisoformat("2027-03-02T09:00:00-06:00"), 5),
    }

    def query(sql, args):
        if "collateral_link" in sql:
            rows = [{"collateral_id": "c"}]
        elif "pricing_terms" in sql:
            rows = [{"id": "p"}]
        elif "FROM loan" in sql:
            rows = [{"id": "l"}]
        else:
            raise AssertionError(sql)
        return SimpleNamespace(fetchall=lambda: rows)

    rt = SimpleNamespace(conn=SimpleNamespace(execute=query), store=SimpleNamespace(get=lambda *args: facts.get(args)))
    monkeypatch.setattr(params, "release_evidence", lambda *args: ("bundle", "matched", []))
    monkeypatch.setattr(valuation, "_fhfa_limit", lambda *args: ("885500", "hash"))
    hpml = ({"case": {"rate_set_date": "2027-03-01", "units": 1, "lien_position": "first"}}, [])

    def read():
        return county_limit_scope(rt, "r", "ref-request", now, b"secret", hpml)

    supplement, amount, evidence = read()
    assert supplement == {"property_state_fips": "08", "property_county_fips": "013"}
    assert amount == 885500 and len(evidence) == 4
    common = ("subject_ref", "request_ref", "source_ref", "source_version", "effective_at", "recorded_at")
    assert len({tuple(item[name] for name in common) for item in evidence}) == 1
    facts[("collateral", "c", "county_fips")].value = "08031"
    assert read() is None
    facts[("collateral", "c", "county_fips")].value = "08013"
    facts[("collateral", "c", "county_fips")].fact_id = 6
    assert read() is None  # a same-time re-recording is newer than the selection
    facts[("collateral", "c", "county_fips")].fact_id = 1
    selection["source_sha256"] = "other"
    assert read() is None
    selection["source_sha256"] = "hash"
    monkeypatch.setattr(params, "release_evidence", lambda *args: ("bundle", "checkout_mismatch", []))
    assert read() is None
