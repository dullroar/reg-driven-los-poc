"""Real release readers for the supported HPML and ATR boundaries."""

import json
import shutil
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from los.rules.ar22_ability_to_repay import _qm
from los.rules.base import RuleContext
from los.rules.sources import DatabaseSource
from los.suite_data import _canonical, _sha, read_los_setting
from tests.rules.test_ar05 import context, run

ROOT = Path(__file__).resolve().parents[2]


def matched(ctx, rt, root=None):
    database = DatabaseSource(rt.conn, rt.catalog, rt.params)
    if root is None:
        ctx._source.binding_status = database.binding_status
        ctx._source.setting = database.setting
    else:

        def read(key, day, **kwargs):
            return read_los_setting(rt.conn, key, day, root=root, **kwargs)

        ctx._source.setting = read
        ctx._source.binding_status = lambda: (
            "matched"
            if read(
                "hpml.rate_spread_thresholds",
                date(2026, 10, 7),
                unit="none",
                selector="rate_set_date",
                value_type="object",
            )
            else "review"
        )
    return ctx


def hpml_context(day, spread="1.5"):
    return context(
        as_of=day,
        credit_request={"expected_closing_date": day},
        pricing={"rate_set_date": day, "rate_spread": Decimal(spread)},
        params={
            f"conforming_limit.{day.year}.baseline_1_unit": Decimal("832750"),
            f"hpml_appraisal_exemption.{day.year}.amount": Decimal("34200"),
        },
    )


def synthetic_release(rt, tmp_path, *, spread=None, extend=False, exception_policy=None):
    tmp_path.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
    for name in ("manifest.json", "config/lending.json", "projections/los.json"):
        dest = tmp_path / "suite_data" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "suite_data" / name, dest)
    files = ("config/lending.json", "projections/los.json")
    for name in files:
        path = tmp_path / "suite_data" / name
        data = json.loads(path.read_bytes())
        item = next(row for row in data["settings"] if row["key"] == "hpml.rate_spread_thresholds")
        if spread is not None:
            item["rows"][0]["value"]["first_lien_at_or_below_limit"] = spread
        if extend:
            row = dict(item["rows"][0])
            row.update(id="synthetic-only-spread", start="2027-03-03", end="2027-03-04")
            item["rows"].append(row)
        if exception_policy is not None:
            item = next(row for row in data["settings"] if row["key"] == "lender.d09.independent_exception_support")
            item["rows"][0]["value"] = exception_policy
        path.write_bytes(_canonical(data))
    manifest_path = tmp_path / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for entry in manifest["core"]["files"]:
        if entry["path"] in files:
            raw = (tmp_path / "suite_data" / entry["path"]).read_bytes()
            entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    raw = _canonical(manifest)
    manifest_path.write_bytes(raw)
    lock_path = tmp_path / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(raw))
    lock_path.write_bytes(_canonical(lock))
    parameters = rt.conn.execute("SELECT parameters_json FROM rdd_release").fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), parameters))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))


@pytest.mark.spec("AR-05", "AR-22")
def test_bound_spread_boundary_historical_exemption_and_missing_year(rt, tmp_path):
    shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
    shutil.copytree(ROOT / "suite_data", tmp_path / "suite_data")
    day = date(2026, 10, 7)
    below = matched(hpml_context(day, "1.499"), rt)
    assert run(below).outcome == "not_hpml"
    at = matched(hpml_context(day), rt)
    result = run(at)
    assert result.outcome == "hpml" and result.details["escrow_exemption"] == "small_creditor"
    assert any(row.row_id == "hpml-spreads-snapshot" for row in at.setting_reads)
    assert any(row.row_id == "native-hpml-small-creditor-escrow-exempt" for row in at.setting_reads)
    next_day = matched(hpml_context(date(2026, 10, 8)), rt, tmp_path)
    assert run(next_day).outcome == "indeterminate"
    current = matched(hpml_context(date(2027, 3, 3)), rt, tmp_path)
    assert run(current).outcome == "indeterminate"


def test_synthetic_repin_changes_real_rule_and_current_policy_holds(rt, tmp_path):
    base = tmp_path / "base"
    synthetic_release(rt, base, spread="1.6", extend=True)
    source_day = matched(hpml_context(date(2026, 10, 7)), rt, base)
    result = run(source_day)
    assert result.outcome == "not_hpml" and result.details["threshold"] == "1.6"
    assert source_day.setting_reads[0].row_id == "hpml-spreads-snapshot"
    current = matched(hpml_context(date(2027, 3, 3), "1.6"), rt, base)
    result = run(current)
    assert result.outcome == "hpml" and result.details["escrow_required"] is True
    assert {r.row_id for r in current.setting_reads} >= {
        "synthetic-only-spread",
        "d09-default-exemption",
        "d09-independent-exception-support",
    }
    changed = tmp_path / "changed"
    synthetic_release(rt, changed, spread="1.6", extend=True, exception_policy="unsupported policy")
    result = run(matched(hpml_context(date(2027, 3, 3), "1.6"), rt, changed))
    assert result.outcome == "hpml" and result.details["escrow_required"] is None
    assert "parameter:lender.d09:policy_review" in result.missing_facts


def test_actual_qm_release_does_not_use_unadmitted_tiers_or_legacy_assets(rt, tmp_path):
    shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
    shutil.copytree(ROOT / "suite_data", tmp_path / "suite_data")
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    source.setting = lambda key, day, **kw: read_los_setting(rt.conn, key, day, root=tmp_path, **kw)
    ctx = RuleContext(source, date(2026, 12, 7))
    data = {
        "application_date": "2026-12-07",
        "consummation_date": "2026-12-07",
        "term_months": 360,
        "negative_amortization": False,
        "interest_only": False,
        "balloon": False,
        "substantially_equal": True,
        "forward_commitment": False,
    }
    assert _qm(ctx, data, {})[0] == "unresolved"
    assert [r.row_id for r in ctx.setting_reads] == ["atr-qm-term-reader-snapshot"]
    assert not ctx.params_read
    assert ctx.setting("atr.qm.annual_amounts", unit="none", selector="consummation_date", value_type="object") is None
    assert (
        ctx.setting("atr.qm.points_fees_tiers", unit="none", selector="consummation_date", value_type="table") is None
    )
    assert (
        ctx.setting(
            "atr.qm.small_creditor.asset_threshold",
            unit="USD",
            selector="consummation_date",
            value_type="decimal",
            as_of=date(2027, 3, 3),
        )
        is None
    )


def test_overlay_hpml_and_annual_sources(rt):
    day = date(2027, 3, 3)
    ctx = matched(hpml_context(day), rt)
    result = run(ctx)
    assert result.outcome == "hpml"
    assert result.details["escrow_required"] is True
    spread = next(row for row in ctx.setting_reads if row.key == "hpml.rate_spread_thresholds")
    assert spread.authority_class == "regulatory_continuity" and spread.source_url
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    for key, typ in [("atr.qm.annual_amounts", "object"), ("atr.qm.points_fees_tiers", "table")]:
        selected = source.setting(key, day, unit="none", selector="consummation_date", value_type=typ)
        assert selected and selected.authority_class == "federal_published_2027"
    grace = source.setting(
        "atr.qm.small_creditor.asset_threshold.grace",
        day,
        unit="none",
        selector="consummation_date",
        value_type="object",
    )
    assert grace.value["application_before"] == "2027-04-01"
    assert grace.value["assets_as_of"] == "2025-12-31"


def test_joined_qm_demo_apor_and_grace(rt):
    from los.calc.apor import lookup_apor

    day = date(2027, 3, 3)
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    schedule = source.setting(
        "hpml.apor.synthetic_schedule", day, unit="none", selector="rate_set_date", value_type="object"
    )
    assert schedule and schedule.value["synthetic_extrapolated"] is True
    rate = schedule.value["rates"]["ref-apor-fixed-30-year"]
    # Explicit test-only injection; production reads still require an independent table row.
    rt.conn.execute("DELETE FROM apor WHERE table_date = '2027-03-01' AND rate_type = 'fixed' AND term_years = 30")
    rt.conn.execute(
        "INSERT INTO apor (table_date, rate_type, term_years, apor) VALUES (?, 'fixed', 30, ?)", ("2027-03-01", rate)
    )
    assert lookup_apor(rt.conn, "fixed", 30, day) == (Decimal(rate), date(2027, 3, 1))
    facts = {
        ("credit_request", "R"): {"term_months": 360},
        ("pricing_terms", "P"): {
            "rate_set_date": day,
            "apr": Decimal("9.99"),
            "apor": Decimal(rate),
            "rate_type": "fixed",
            "apor_comparable_term_months": 360,
            "apor_term_used": 30,
            "apor_table_date": date(2027, 3, 1),
        },
    }
    ctx = RuleContext.for_test(as_of=day, facts=facts, children={("credit_request", "R", "pricing_terms"): ["P"]})
    ctx._source.setting = source.setting
    ctx._source.binding_status = source.binding_status
    ctx._source.hpml_apor_matches = source.hpml_apor_matches
    dti = {
        "loan": {"principal": "200000", "term_months": 360, "source": "terms", "verification": "verified"},
        "income": [
            {"description": "income", "amount": "6000", "months": 1, "source": "payroll", "verification": "verified"}
        ],
        "debts": [],
        "income_complete": True,
        "debt_complete": True,
    }
    qm = {
        "application_date": "2027-03-01",
        "consummation_date": "2027-03-03",
        "term_months": 360,
        "negative_amortization": False,
        "interest_only": False,
        "balloon": False,
        "substantially_equal": True,
        "forward_commitment": False,
        "note_amount": "200000",
        "total_loan_amount": "200000",
        "points_and_fees": "5000",
        "assets_by_year": {"2025": "2784999999", "2026": "3000000000"},
        "transferred_counts_by_year": {"2025": 2000, "2026": 2000},
        "five_year_max_rate": "0.09",
        "apr": "9.99",
        "apor": rate,
    }
    assert _qm(ctx, qm, dti, "R")[0] == "qualified"
    tiers = ctx.setting("atr.qm.rate_spread_tiers", unit="none", selector="consummation_date", value_type="table")
    assert tiers and isinstance(tiers.value, list) and tiers.authority_class == "federal_published_2027"
    original_setting = ctx._source.setting

    def altered_tiers(key, day, **kwargs):
        selected = original_setting(key, day, **kwargs)
        return replace(selected, value=[]) if key == "atr.qm.rate_spread_tiers" and selected else selected

    from dataclasses import replace

    ctx._source.setting = altered_tiers
    assert _qm(ctx, qm, dti, "R")[0] == "qualified"
    ctx._source.setting = original_setting
    assert any(r.key.endswith(".grace") for r in ctx.setting_reads)
    assert _qm(ctx, {**qm, "assets_by_year": {"2025": "2785000000", "2026": "3000000000"}}, dti, "R")[0] == "non_qm"
    assert _qm(ctx, {**qm, "assets_by_year": {"2026": "2884999999"}}, dti, "R")[0] == "qualified"
    assert (
        _qm(ctx, {**qm, "consummation_date": "2027-04-01", "application_date": "2027-04-01"}, dti, "R")[0] == "non_qm"
    )
    facts[("pricing_terms", "P")]["apor_table_date"] = date(2027, 2, 1)
    assert _qm(ctx, qm, dti, "R")[0] == "unresolved"


def test_reconciliation_uses_checked_tolerances(rt):
    from dataclasses import replace

    from los.services.atr import _supplemental_reconciliation

    day = date(2027, 3, 3)
    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), day)
    calc = {"dti_percent": "32.30", "residual_income": "4062.28"}
    review = {
        "independent_reconciliation": {
            "document_id": "doc",
            "reviewed_by": "reviewer",
            "dti_percent": "32.35",
            "residual_income": "4062.78",
        }
    }
    assert _supplemental_reconciliation(ctx, {}, calc, {"doc"})["status"] == "not_provided"
    assert _supplemental_reconciliation(ctx, review, calc, set())["status"] == "review_required"
    assert _supplemental_reconciliation(ctx, review, calc, {"doc"}, by="analyst")["status"] == "agrees"
    assert (
        _supplemental_reconciliation(
            ctx, {"independent_reconciliation": {"document_id": []}}, calc, {"doc"}, by="analyst"
        )["status"]
        == "review_required"
    )
    assert (
        _supplemental_reconciliation(ctx, {**review, "document_id": "doc"}, calc, {"doc"}, by="analyst")["status"]
        == "review_required"
    )
    original = ctx._source.setting

    def changed(key, day, **kwargs):
        selected = original(key, day, **kwargs)
        return replace(selected, value=Decimal("0.04")) if key.endswith("tolerance_points") and selected else selected

    ctx._source.setting = changed
    assert _supplemental_reconciliation(ctx, review, calc, {"doc"}, by="analyst")["status"] == "review_required"


def test_matched_appraisal_amount_changes_exemption(rt):
    from dataclasses import replace

    from los.rules.ar05_hpml import _appraisal_exemption

    day = date(2027, 3, 3)
    ctx = matched(hpml_context(day), rt)
    original = ctx._source.setting
    first = _appraisal_exemption(ctx, "CR1", "C1", day)

    def changed(key, day, **kwargs):
        selected = original(key, day, **kwargs)
        return (
            replace(selected, value=Decimal("999999999"))
            if key == "hpml.appraisal.small_loan_exemption" and selected
            else selected
        )

    ctx._source.setting = changed
    assert first != "small_loan"
    assert _appraisal_exemption(ctx, "CR1", "C1", day) == "small_loan"


def test_resale_uses_bound_threshold(rt):
    from dataclasses import replace

    from los.rules.ar05_hpml import _resale_appraisal

    day = date(2027, 3, 3)
    ctx = RuleContext.for_test(
        as_of=day,
        facts={
            ("collateral", "C"): {
                "seller_acquisition_date": date(2027, 1, 1),
                "contract_date": day,
                "seller_acquisition_price": Decimal("100000"),
                "contract_price": Decimal("115000"),
            }
        },
    )
    matched(ctx, rt)
    assert _resale_appraisal(ctx, "R", "C")[0] is True
    original = ctx._source.setting

    def changed(key, as_of, **kwargs):
        selected = original(key, as_of, **kwargs)
        if key == "hpml.resale_appraisal_conditions" and selected:
            rows = [dict(r) for r in selected.value]
            rows[0]["days_max"] = "60"
            rows[1]["days_min"] = "61"
            return replace(selected, value=rows)
        return selected

    ctx._source.setting = changed
    from los.rules.base import MissingFact

    with pytest.raises(MissingFact):
        _resale_appraisal(ctx, "R", "C")


def test_income_authority_checked_by_factor_review(rt, monkeypatch):
    from dataclasses import replace

    from los.errors import FactError
    from los.services import atr

    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), date(2027, 3, 3))
    monkeypatch.setattr(atr.atr_evidence_scope, "obligors", lambda ctx, request: {"B"})
    review = {
        "income_review": {"document_id": "d", "future_changes_considered": True},
        "employment": [],
        "credit_history": [{"party_id": "B", "document_id": "d"}],
        "current_debt": [{"party_id": "B", "document_id": "d"}],
        "simultaneous_loan": {"document_id": "d", "included": False},
        "mortgage_obligations": {"document_id": "d", "included": False},
    }
    calculation = {"income_components": [], "debt_components": []}
    assert atr._check_factors(ctx, "R", review, calculation, {"d"})["income_or_assets"] == "verified"
    original = ctx._source.setting

    def changed(key, day, **kwargs):
        selected = original(key, day, **kwargs)
        return replace(selected, value={}) if key == "atr.repayment.income_assets_evidence" and selected else selected

    ctx._source.setting = changed
    with pytest.raises(FactError, match="dated income"):
        atr._check_factors(ctx, "R", review, calculation, {"d"})


def test_missing_closing_uses_checked_threshold_only_for_large_loan(rt):
    from los.rules.ar05_hpml import _appraisal_exemption
    from los.rules.base import MissingFact

    day = date(2027, 3, 3)
    large = matched(hpml_context(day), rt)
    large._source._facts[("credit_request", "CR1")].pop("expected_closing_date")
    assert _appraisal_exemption(large, "CR1", "C1", day) == ""
    small = matched(hpml_context(day), rt)
    small._source._facts[("credit_request", "CR1")].pop("expected_closing_date")
    small._source._facts[("credit_request", "CR1")]["requested_amount"] = Decimal("1")
    with pytest.raises(MissingFact):
        _appraisal_exemption(small, "CR1", "C1", day)


def test_matched_hpml_records_rate_source_receipt(rt):
    day = date(2027, 3, 3)
    ctx = matched(hpml_context(day), rt)
    result = run(ctx)
    receipt = result.details["threshold_receipt"]
    selected = next(row for row in ctx.setting_reads if row.key == "hpml.rate_spread_thresholds")
    assert receipt["row_id"] == selected.row_id and receipt["bundle_id"] == selected.bundle_id
    assert receipt["as_of"] == day.isoformat() and receipt["threshold"] == result.details["threshold"]
    assert receipt["pricing_id"] and receipt["link_id"]
