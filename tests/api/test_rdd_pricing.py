"""Pinned FHFA source selection for the HPML limit."""

import pytest

from los.errors import FactError
from los.services.valuation import _fhfa_limit


@pytest.mark.parametrize(
    ("year", "county", "amount"),
    [(2026, "01001", "832750"), (2026, "15003", "1249125"), (2027, "01001", "855400"), (2027, "15003", "1283100")],
)
def test_fhfa_county_rows(year, county, amount):
    assert _fhfa_limit(year, county, 1)[0] == amount


def test_unknown_county_is_not_a_baseline():
    with pytest.raises(FactError):
        _fhfa_limit(2027, "00000", 1)


def test_bound_national_baseline_is_checked_before_any_first_lien_branch(db_path):
    from datetime import date
    from decimal import Decimal

    from los.params import release_evidence
    from los.rules.ar05_hpml import _threshold
    from los.rules.base import MissingFact, Result, RuleContext, evaluate
    from los.rules.sources import DatabaseSource
    from los.runtime import close_runtime
    from tests.api.test_decisions import runtime

    rt = runtime(db_path)
    request, collateral, pricing = "s01-cr-1", "s01-col-1", "s01-pt-1"
    rate_date = date(2027, 3, 1)

    def set_amount(amount):
        rt.store.set(
            "credit_request",
            request,
            "requested_amount",
            Decimal(amount),
            source="applicant_stated",
            collected_by="setup",
            change_reason="Synthetic pricing test",
        )

    def threshold(day=rate_date):
        ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today())
        return _threshold(ctx, request, True, day, collateral, pricing)

    try:
        bundle, status, _ = release_evidence(rt.conn, [])
        assert bundle and status == "matched"
        set_amount("855399.99")
        assert threshold()[0] == Decimal("1.500")
        set_amount("855400.00")
        assert threshold()[0] == Decimal("1.500")
        set_amount("840000.00")
        with pytest.raises(MissingFact, match="hpml_limit_evidence"):
            threshold(date(2026, 6, 1))
        set_amount("900000.00")
        with pytest.raises(MissingFact, match="hpml_limit_evidence"):
            threshold()
        rt.conn.execute(
            "INSERT INTO pricing_terms (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            (pricing, request, rt.clock.now().isoformat(), "setup"),
        )
        for field, value in {
            "rate_set_date": rate_date,
            "rate_type": "fixed",
            "rate_spread": Decimal("2.000"),
            "apr": Decimal("8.550"),
            "apor": Decimal("6.550"),
            "apor_table_date": date(2027, 2, 22),
            "apor_term_used": 30,
            "apor_comparable_term_months": 360,
        }.items():
            rt.store.set(
                "pricing_terms",
                pricing,
                field,
                value,
                source="system_derived",
                collected_by="setup",
                change_reason="Synthetic comparable product",
            )
        rt.conn.execute(
            "UPDATE annual_table SET value = '1000000.00' WHERE table_name = 'conforming_limit' "
            "AND year = 2027 AND key = 'baseline_1_unit'"
        )
        source = DatabaseSource(rt.conn, rt.catalog, rt.params)
        source.hpml_apor_matches = lambda *args: True
        source.outcome = lambda rule, subject: (
            Result("covered") if rule == "AR-03" else Result("evaluated", details={"principal_dwelling_reg_z": True})
        )
        context = RuleContext(source, rt.clock.today())
        result = evaluate("AR-05", context, request)
        assert result.outcome == "indeterminate"
        assert any("verified_release" in item for item in result.missing_facts)
        assert (
            next(item for item in context.parameter_reads if item["name"].startswith("conforming_limit."))["as_of"]
            == rate_date.isoformat()
        )
        rt.conn.execute(
            "UPDATE annual_table SET value = '855400.00' WHERE table_name = 'conforming_limit' "
            "AND year = 2027 AND key = 'baseline_1_unit'"
        )
        rt.store.set(
            "collateral",
            collateral,
            "county_fips",
            "15003",
            source="applicant_stated",
            collected_by="setup",
            change_reason="Synthetic pricing test",
        )
        amount, digest = _fhfa_limit(2027, "15003", 1)
        rt.store.set(
            "credit_request",
            request,
            "hpml_limit_evidence",
            {
                "collateral_id": collateral,
                "county_fips": "15003",
                "units": 1,
                "year": 2027,
                "rate_set_date": rate_date.isoformat(),
                "pricing_terms_id": pricing,
                "amount": amount,
                "source_sha256": digest,
                "bundle_id": bundle,
            },
            source="system_derived",
            collected_by="setup",
            change_reason="Synthetic FHFA evidence",
        )
        assert threshold()[0] == Decimal("1.500")
        set_amount("1300000.00")
        assert threshold()[0] == Decimal("2.500")
        set_amount("900000.00")
        rt.store.set(
            "collateral",
            collateral,
            "county_fips",
            "01001",
            source="applicant_stated",
            collected_by="setup",
            change_reason="Synthetic pricing test",
        )
        rt.conn.execute(
            "UPDATE annual_table SET value = '1000000.00' WHERE table_name = 'conforming_limit' "
            "AND year = 2027 AND key = 'baseline_1_unit'"
        )
        with pytest.raises(MissingFact, match="verified_release"):
            threshold()
        set_amount("500000.00")
        with pytest.raises(MissingFact, match="verified_release"):
            threshold()
        # A matching value with stale provenance also requires review.
        rt.conn.execute(
            "UPDATE annual_table SET value = '855400.00', source = 'stale' WHERE table_name = 'conforming_limit' "
            "AND year = 2027 AND key = 'baseline_1_unit'"
        )
        with pytest.raises(MissingFact, match="verified_release"):
            threshold()
        rt.conn.execute("DELETE FROM rdd_binding")
        assert threshold()[0] == Decimal("1.500")
    finally:
        close_runtime(rt)


@pytest.mark.operation("valuations.select_hpml_limit")
def test_limit_operation_resolves_source_and_denies_generic_write(api, db_path):
    from tests.api.test_decisions import set_fact

    set_fact(db_path, "collateral", "s01-col-1", "county_fips", "15003")
    priced = api.post(
        "/credit-requests/s01-cr-1/pricing",
        {"terms": {"note_rate": "8.050", "rate_type": "fixed", "rate_set_date": "2027-03-01"}},
        "u-officer",
    )
    assert priced.status_code == 200, priced.text
    path = "/credit-requests/s01-cr-1/hpml-limit"
    assert api.post(path, {"collateral_id": "s01-col-1"}, "u-officer").status_code == 403
    selected = api.post(path, {"collateral_id": "s01-col-1"}, "u-comp")
    assert selected.status_code == 200, selected.text
    assert selected.json()["fact_id"] > 0
    forged = api.post(
        "/entities/credit_request/s01-cr-1/facts",
        {"values": {"hpml_limit_evidence": "{}"}, "source": "document"},
        "u-comp",
    )
    assert forged.status_code == 422


def test_story_county_two_unit_released_fhfa_row():
    amount, digest = _fhfa_limit(2027, "19169", 2)
    assert amount == "1095250"
    assert digest == "e51647a55f183588a8c6848daf6e25affb0b36f9d9695ebe9efad51573e5398c"


@pytest.mark.parametrize(
    ("rate_set_date", "change_policy", "expected"),
    [("2027-03-03", False, 200), ("2027-03-02", True, 200), ("2027-03-03", True, 422)],
)
def test_limit_operation_selects_policy_at_the_rate_set_date(
    api, db_path, tmp_path, monkeypatch, rate_set_date, change_policy, expected
):
    from los.runtime import close_runtime
    from tests.api.test_decisions import runtime, set_fact
    from tests.test_rdd_retention_committee import synthetic_release

    set_fact(db_path, "collateral", "s01-col-1", "county_fips", "15003")
    assert api.post("/clock", {"now": "2027-03-04T09:00:00-06:00"}, "u-admin").status_code == 200
    priced = api.post(
        "/credit-requests/s01-cr-1/pricing",
        {"terms": {"note_rate": "8.050", "rate_type": "fixed", "rate_set_date": rate_set_date}},
        "u-officer",
    )
    assert priced.status_code == 200, priced.text
    if change_policy:
        rt = runtime(db_path)
        try:
            release = tmp_path / "release"
            release.mkdir()
            synthetic_release(rt, release, monkeypatch, value="limit at consummation", key="lender.d10.rate_set_limit")
        finally:
            close_runtime(rt)

    result = api.post("/credit-requests/s01-cr-1/hpml-limit", {"collateral_id": "s01-col-1"}, "u-comp")
    assert result.status_code == expected, result.text
    if expected == 200:
        assert result.json()["fact_id"] > 0
    else:
        assert "limit-at-rate-set policy" in result.json()["error"]["message"]
