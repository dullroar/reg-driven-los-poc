"""Dated consumer rule reader checks."""

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from los.rules.base import evaluate
from los.suite_data import read_los_setting
from tests.rules import test_ar18

ROOT = Path(__file__).resolve().parents[2]
KEY = "lender.d18.no_assumed_proxy"


@pytest.mark.parametrize("collaterals", [(test_ar18.HOME,), (test_ar18.VEHICLE,)])
def test_fcra_no_assumed_proxy_dated_policy(rt, collaterals):
    ctx = test_ar18.context(collaterals=collaterals)
    ctx.as_of = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def read(key, day, **kw):
        return read_los_setting(rt.conn, key, day, root=ROOT, **kw)

    ctx._source.setting = read
    active = evaluate("AR-18", ctx, "CR1")
    assert active.details["policy_status"] == "selected"
    assert any(row["key"] == KEY for row in active.details["setting_evidence"])
    for value in (None, "allow proxy"):

        def altered(key, day, *, value=value, **kw):
            row = read(key, day, **kw)
            return (replace(row, value=value) if value is not None and row else None) if key == KEY else row

        ctx._source.setting = altered
        result = evaluate("AR-18", ctx, "CR1")
        assert result.outcome == active.outcome
        assert result.details["policy_status"] == "review"
        assert f"setting:{KEY}:verified_dated_row" in result.missing_facts
    ctx._source.setting = read
    ctx.as_of = date(2027, 3, 2)
    assert f"setting:{KEY}:verified_dated_row" in evaluate("AR-18", ctx, "CR1").missing_facts


def test_mla_order_period_checked_selection_and_holds(rt, tmp_path):
    from los.rules.ar21_mla_coverage import mla_coverage
    from tests.rules.test_product_policy_rdd import matched, repin, status_context

    first = tmp_path / "thirty"
    repin(rt, first, order_days=30)
    ctx = matched(status_context(), rt, first)
    result = mla_coverage(ctx, "R")
    assert result.outcome == "covered"
    assert result.details["safe_harbor"] == "not_established"
    assert any(row.key == "mla.active_duty.order_period" and row.value == 30 for row in ctx.setting_reads)

    second = tmp_path / "thirty_one"
    repin(rt, second, order_days=31)
    changed = mla_coverage(matched(status_context(), rt, second), "R")
    assert changed.outcome == "indeterminate"
    assert changed.details["consumers"][0]["status"] == "unknown"
    assert changed.details["consumers"][0]["safe_harbor"] == "not_established"
    assert changed.details["order_period_source"]["days"] == 31

    missing = matched(status_context(), rt, first)
    missing._source.binding_status = lambda: "matched"
    read = missing._source.setting
    missing._source.setting = lambda key, day, **kw: (
        None if key == "mla.active_duty.order_period" else read(key, day, **kw)
    )
    assert mla_coverage(missing, "R").details["basis"] == "source_unavailable"
    outside = matched(status_context(date(2026, 12, 8)), rt, first)
    outside._source.binding_status = lambda: "matched"
    assert mla_coverage(outside, "R").details["basis"] == "source_unavailable"


@pytest.mark.parametrize("form", ["closed_end", "open_end"])
def test_hmda_reporter_dated_selection_and_hold(rt, form):
    from tests.rules import test_ar08

    ctx = test_ar08.context(credit_form=form)
    ctx.as_of = date(2026, 12, 7)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def read(key, day, **kw):
        return read_los_setting(rt.conn, key, day, root=ROOT, **kw)

    ctx._source.setting = read
    key = f"policy.native.hmda_reporter_{form}"
    active = evaluate("AR-08", ctx, "CR1")
    assert active.outcome == ("reportable" if form == "closed_end" else "institution_not_a_reporter")
    assert any(row.key == key for row in ctx.setting_reads)

    def changed(name, day, **kw):
        row = read(name, day, **kw)
        return replace(row, value=not row.value) if name == key and row else row

    ctx._source.setting = changed
    result = evaluate("AR-08", ctx, "CR1")
    assert result.outcome == ("institution_not_a_reporter" if form == "closed_end" else "reportable")
    ctx._source.setting = lambda name, day, **kw: None if name == key else read(name, day, **kw)
    assert f"setting:{key}:verified_dated_row" in evaluate("AR-08", ctx, "CR1").missing_facts
    ctx._source.setting = read
    ctx.as_of = date(2025, 12, 31)
    assert f"setting:{key}:verified_dated_row" in evaluate("AR-08", ctx, "CR1").missing_facts


def test_hmda_small_amount_checked_selection_and_hold(rt):
    from decimal import Decimal

    from tests.rules import test_ar08

    ctx = test_ar08.context(amount="499.99")
    ctx.as_of = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def read(key, day, **kw):
        return read_los_setting(rt.conn, key, day, root=ROOT, **kw)

    ctx._source.setting = read
    key = "hmda.excluded.small_amount"
    assert evaluate("AR-08", ctx, "CR1").details["exclusion_reason"] == "under_minimum_amount"
    assert any(row.key == key for row in ctx.setting_reads)

    def changed(name, day, **kw):
        row = read(name, day, **kw)
        return replace(row, value=Decimal("400")) if name == key and row else row

    ctx._source.setting = changed
    assert evaluate("AR-08", ctx, "CR1").outcome == "reportable"
    ctx._source.setting = lambda name, day, **kw: None if name == key else read(name, day, **kw)
    assert f"setting:{key}:verified_dated_row" in evaluate("AR-08", ctx, "CR1").missing_facts


@pytest.mark.parametrize(
    "key", ["lender.d13.draft_only", "lender.d13.no_partial_exemption", "lender.d13.quarterly_annual_review"]
)
def test_hmda_d13_policy_adoption_and_review(rt, key):
    from los.suite_data import PolicyAdoption, read_los_policy_adoption
    from tests.rules import test_ar08

    ctx = test_ar08.context()
    ctx.as_of = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, day, **kw: read_los_setting(rt.conn, key, day, root=ROOT, **kw)

    def adoption(key, day, **kw):
        return read_los_policy_adoption(rt.conn, key, day, root=ROOT, **kw)

    ctx._source.policy_adoption = adoption
    result = evaluate("AR-08", ctx, "CR1")
    assert result.outcome == "reportable"
    assert result.details["d13_policy_status"] == "selected"
    assert result.details["reporting_boundary"] == "draft_only_synthetic_identifier"
    assert result.details["partial_exemption"] == "not_claimed"
    assert result.details["compliance_review"] == "quarterly_and_annual_required"

    def changed(name, day, **kw):
        row = adoption(name, day, **kw)
        return replace(row, selected=replace(row.selected, value="claim exemption")) if name == key else row

    ctx._source.policy_adoption = changed
    result = evaluate("AR-08", ctx, "CR1")
    assert result.outcome == "reportable" and result.details["d13_policy_status"] == "review"
    assert f"setting:{key}:verified_dated_policy" in result.missing_facts
    ctx._source.policy_adoption = lambda name, day, **kw: (
        PolicyAdoption("review") if name == key else adoption(name, day, **kw)
    )
    assert f"setting:{key}:verified_dated_policy" in evaluate("AR-08", ctx, "CR1").missing_facts
    ctx._source.policy_adoption = adoption
    ctx.as_of = date(2027, 3, 2)
    before = evaluate("AR-08", ctx, "CR1")
    assert before.outcome == "reportable" and "d13_policy_status" not in before.details


@pytest.mark.parametrize("key", ["lender.d03.independent_counteroffer_clock", "lender.d03.written_all_business_sizes"])
def test_ecoa_d03_policy_adoption(rt, key):
    from los.suite_data import PolicyAdoption, read_los_policy_adoption
    from tests.rules import test_ar06

    ctx = test_ar06.context(revenues=(test_ar06.OVER,))
    ctx.as_of = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda name, day, **kw: read_los_setting(rt.conn, name, day, root=ROOT, **kw)

    def adoption(name, day, **kw):
        return read_los_policy_adoption(rt.conn, name, day, root=ROOT, **kw)

    ctx._source.policy_adoption = adoption
    result = evaluate("AR-06", ctx, "APP1")
    assert result.outcome == "regime_c" and result.details["d03_policy_status"] == "selected"
    assert result.details["reasons_request_days"] == 60
    assert result.details["institution_notice_days"] == 30

    def changed(name, day, **kw):
        row = adoption(name, day, **kw)
        return replace(row, selected=replace(row.selected, value="unsupported")) if name == key else row

    ctx._source.policy_adoption = changed
    assert f"setting:{key}:verified_dated_policy" in evaluate("AR-06", ctx, "APP1").missing_facts
    ctx._source.policy_adoption = lambda name, day, **kw: (
        PolicyAdoption("review") if name == key else adoption(name, day, **kw)
    )
    assert evaluate("AR-06", ctx, "APP1").details["d03_policy_status"] == "review"
    ctx._source.policy_adoption = adoption
    ctx.as_of = date(2027, 3, 2)
    assert "d03_policy_status" not in evaluate("AR-06", ctx, "APP1").details


@pytest.mark.parametrize(
    ("key", "field"),
    [
        ("ecoa.business_notice.reasons_request_days", "reasons_request_days"),
        ("policy.native.regime_c_notice_days", "institution_notice_days"),
    ],
)
def test_ecoa_regime_c_dated_days(rt, key, field):
    from tests.rules import test_ar06

    ctx = test_ar06.context(revenues=(test_ar06.OVER,))
    ctx.as_of = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def read(name, day, **kw):
        return read_los_setting(rt.conn, name, day, root=ROOT, **kw)

    ctx._source.setting = read
    assert field in evaluate("AR-06", ctx, "APP1").details
    ctx._source.setting = lambda name, day, **kw: (
        replace(read(name, day, **kw), value=42) if name == key else read(name, day, **kw)
    )
    assert evaluate("AR-06", ctx, "APP1").details[field] == 42
    ctx._source.setting = lambda name, day, **kw: None if name == key else read(name, day, **kw)
    assert f"setting:{key}:verified_dated_row" in evaluate("AR-06", ctx, "APP1").missing_facts


@pytest.mark.parametrize(
    "key",
    [
        "lender.d23.lawful_marital_basis",
        "lender.d23.marital_terms",
        "lender.d23.no_narrative_answers",
        "lender.d23.uncertain_inquiry_review",
        "lender.d23.voluntary_response",
    ],
)
def test_vmi_d23_inquiry_controls(rt, key):
    from los.suite_data import PolicyAdoption, read_los_policy_adoption
    from tests.rules import test_ar07

    ctx = test_ar07.context(collaterals=[])
    ctx.as_of = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def adoption(name, day, **kw):
        return read_los_policy_adoption(rt.conn, name, day, root=ROOT, **kw)

    ctx._source.policy_adoption = adoption
    result = evaluate("AR-07", ctx, "CR1")
    assert result.outcome == "does_not_apply" and result.details["d23_policy_status"] == "selected"
    assert result.details["marital_inquiry"] == "review_lawful_basis_before_inquiry"
    assert result.details["marital_terms"] == ("married", "unmarried", "separated")
    assert result.details["monitoring_response"] == "voluntary_no_narrative"
    assert result.details["uncertain_inquiry"] == "specialist_review"

    def changed(name, day, **kw):
        row = adoption(name, day, **kw)
        return replace(row, selected=replace(row.selected, value="unsupported")) if name == key else row

    ctx._source.policy_adoption = changed
    assert f"setting:{key}:verified_dated_policy" in evaluate("AR-07", ctx, "CR1").missing_facts
    ctx._source.policy_adoption = lambda name, day, **kw: (
        PolicyAdoption("review") if name == key else adoption(name, day, **kw)
    )
    assert evaluate("AR-07", ctx, "CR1").details["d23_policy_status"] == "review"
    ctx._source.policy_adoption = adoption
    ctx.as_of = date(2027, 3, 2)
    assert "d23_policy_status" not in evaluate("AR-07", ctx, "CR1").details


@pytest.mark.parametrize("key", ["policy.native.qualified_mortgage_lending", "lender.d17.documented_portfolio_qm"])
def test_atr_portfolio_policy_checked_and_held(rt, key):
    from los.rules.ar22_ability_to_repay import _portfolio_policy_hold
    from los.rules.base import RuleContext
    from los.suite_data import PolicyAdoption, read_los_policy_adoption

    ctx = RuleContext.for_test(as_of=date(2027, 3, 3))
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def read(name, day, **kw):
        return read_los_setting(rt.conn, name, day, root=ROOT, **kw)

    def adoption(name, day, **kw):
        return read_los_policy_adoption(rt.conn, name, day, root=ROOT, **kw)

    ctx._source.setting = read
    ctx._source.policy_adoption = adoption
    assert not _portfolio_policy_hold(ctx, ctx.as_of)
    if key.startswith("policy.native"):
        ctx._source.setting = lambda name, day, **kw: replace(read(name, day, **kw), value=False)
    else:

        def changed(name, day, **kw):
            row = adoption(name, day, **kw)
            return replace(row, selected=replace(row.selected, value="unsupported"))

        ctx._source.policy_adoption = changed
    assert any(key in item for item in _portfolio_policy_hold(ctx, ctx.as_of))
    ctx._source.setting = lambda name, day, **kw: None
    ctx._source.policy_adoption = lambda name, day, **kw: PolicyAdoption("review")
    assert any(key in item for item in _portfolio_policy_hold(ctx, ctx.as_of))
    ctx._source.setting, ctx._source.policy_adoption = read, adoption
    assert not _portfolio_policy_hold(ctx, date(2027, 3, 2))
    assert any("qualified_mortgage_lending" in item for item in _portfolio_policy_hold(ctx, date(2025, 12, 31)))


def test_atr_authenticated_annual_asset_dates(rt):
    from decimal import Decimal

    key = "atr.qm.small_creditor.asset_threshold"
    args = {"unit": "USD", "selector": "consummation_date", "value_type": "decimal"}
    read = lambda day: read_los_setting(rt.conn, key, day, root=ROOT, **args)  # noqa: E731
    assert read(date(2025, 12, 31)).value == Decimal("2717000000")
    for day in range(1, 7):
        assert read(date(2026, 1, day)) is None
    assert read(date(2026, 1, 7)).value == Decimal("2785000000")
    assert read(date(2027, 3, 3)).value == Decimal("2885000000")
    grace = read_los_setting(
        rt.conn,
        key + ".grace",
        date(2027, 3, 3),
        root=ROOT,
        unit="none",
        selector="consummation_date",
        value_type="object",
    )
    assert grace.value["application_before"] == "2027-04-01"
    assert grace.value["threshold_usd"] == "2785000000"


def test_atr_policy_hold_through_evaluate(rt, monkeypatch):
    from los.rules import ar22_ability_to_repay as atr
    from los.rules import atr_evidence_scope
    from los.rules.base import Result, RuleContext
    from los.suite_data import PolicyAdoption

    monkeypatch.setattr(atr, "assess_coverage", lambda *_: Result("covered", details={"scope": "covered"}))
    monkeypatch.setattr(atr_evidence_scope, "current", lambda *_: True)
    monkeypatch.setattr(atr, "calculate", lambda *_: {"status": "complete", "income_components": []})
    monkeypatch.setattr(atr, "_qm", lambda *_: ("qualified", "safe_harbor", {}))
    evidence = {
        "dti": {},
        "factors": dict.fromkeys(
            ("employment", "simultaneous_loan", "mortgage_obligations", "credit_history"), "verified"
        ),
        "qm": {"consummation_date": "2027-03-03"},
    }
    ctx = RuleContext.for_test(facts={("credit_request", "R"): {"atr_evidence": evidence}}, as_of=date(2027, 3, 3))
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, day, **kw: read_los_setting(rt.conn, key, day, root=ROOT, **kw)
    ctx._source.policy_adoption = lambda *_args, **_kw: PolicyAdoption("review")
    result = evaluate("AR-22", ctx, "R")
    assert result.outcome == "indeterminate"
    assert result.details["general_atr_complete"] is True
    assert result.details["presumption"] is None
    assert "setting:lender.d17.documented_portfolio_qm:verified_dated_policy" in result.missing_facts


@pytest.mark.parametrize("key", ["ecoa.action_notice_timing", "ecoa.business_notice.revenue_boundary"])
def test_ecoa_source_missing_and_out_of_window(rt, key):
    from tests.rules import test_ar06

    ctx = test_ar06.context(revenues=(test_ar06.OVER,))
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx.as_of = date(2026, 10, 7)
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def read(name, day, **kw):
        return read_los_setting(rt.conn, name, day, root=ROOT, **kw)

    ctx._source.setting = read
    assert evaluate("AR-06", ctx, "APP1").outcome == "regime_c"
    ctx._source.setting = lambda name, day, **kw: None if name == key else read(name, day, **kw)
    assert f"setting:{key}:verified_dated_row" in evaluate("AR-06", ctx, "APP1").missing_facts
    ctx._source.setting = read
    if key.endswith("revenue_boundary"):
        # Keep the timing source active to isolate the revenue source date.
        ctx._source.setting = lambda name, day, **kw: read(name, date(2026, 10, 7) if name != key else day, **kw)
    ctx.as_of = date(2025, 1, 1)
    assert f"setting:{key}:verified_dated_row" in evaluate("AR-06", ctx, "APP1").missing_facts


def test_hmda_small_amount_out_of_window(rt):
    from tests.rules import test_ar08

    ctx = test_ar08.context()
    ctx.as_of = date(2025, 12, 31)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def read(name, day, **kw):
        selected_day = date(2026, 10, 7) if name.startswith("policy.native.hmda_reporter") else day
        return read_los_setting(rt.conn, name, selected_day, root=ROOT, **kw)

    ctx._source.setting = read
    assert "setting:hmda.excluded.small_amount:verified_dated_row" in evaluate("AR-08", ctx, "CR1").missing_facts


def test_ecoa_valuation_source_hold_keeps_copy_duty(rt):
    from tests.rules import test_ar07

    ctx = test_ar07.context()
    ctx.as_of = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    key = "ecoa.valuation_copy_requirements"

    def read(name, day, **kw):
        return read_los_setting(rt.conn, name, day, root=ROOT, **kw)

    ctx._source.setting = read
    result = evaluate("AR-07", ctx, "CR1")
    assert result.details["appraisal_copies_required"] is True
    assert result.details["valuation_timing_source"] == "selected"
    ctx._source.setting = lambda name, day, **kw: (
        replace(read(name, day, **kw), value={}) if name == key else read(name, day, **kw)
    )
    changed = evaluate("AR-07", ctx, "CR1")
    assert changed.details["appraisal_copies_required"] is True
    assert changed.details["valuation_timing_source"] == "review"
    ctx._source.setting = lambda name, day, **kw: None if name == key else read(name, day, **kw)
    assert f"setting:{key}:verified_dated_row" in evaluate("AR-07", ctx, "CR1").missing_facts
    ctx._source.setting = read
    ctx.as_of = date(2025, 1, 1)
    assert f"setting:{key}:verified_dated_row" in evaluate("AR-07", ctx, "CR1").missing_facts


def test_atr_asset_threshold_authenticated_repin(rt, tmp_path):
    import json
    import shutil
    from decimal import Decimal

    from los.rules.ar22_ability_to_repay import asset_test
    from los.suite_data import _canonical, _sha

    shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
    for name in ("manifest.json", "config/lending.json", "projections/los.json"):
        target = tmp_path / "suite_data" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "suite_data" / name, target)
    manifest_path = tmp_path / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    key = "atr.qm.small_creditor.asset_threshold"
    for name in ("config/lending.json", "projections/los.json"):
        path = tmp_path / "suite_data" / name
        data = json.loads(path.read_bytes())
        item = next(x for x in data["settings"] if x["key"] == key)
        next(row for row in item["rows"] if row["id"] == "small-creditor-assets-2026")["value"] = "2000000000"
        raw = _canonical(data)
        path.write_bytes(raw)
        entry = next(x for x in manifest["core"]["files"] if x["path"] == name)
        entry.update(bytes=len(raw), sha256=_sha(raw))
    bundle = _sha(_canonical(manifest["core"]))
    manifest["bundle_id"] = bundle
    raw = _canonical(manifest)
    manifest_path.write_bytes(raw)
    lock_path = tmp_path / "suite.lock.json"
    lock = json.loads(lock_path.read_bytes())
    lock.update(bundle_id=bundle, manifest_sha256=_sha(raw))
    lock_path.write_bytes(_canonical(lock))
    params = rt.conn.execute("SELECT parameters_json FROM rdd_release LIMIT 1").fetchone()[0]
    rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), params))
    rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))
    row = read_los_setting(
        rt.conn, key, date(2026, 6, 1), root=tmp_path, unit="USD", selector="consummation_date", value_type="decimal"
    )
    assert row.bundle_id == bundle and row.value == Decimal("2000000000")
    assert asset_test(date(2026, 4, 1), date(2026, 6, 1), {2025: "2500000000"}, {2025: row.value}) is False
