"""Dated notice rules use bound records while keeping independent duties visible."""

import json
import shutil
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from los.rules.base import evaluate
from los.suite_data import _canonical, _sha, read_los_setting
from tests.rules import test_ar06, test_ar18

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def release(rt, tmp_path):
    shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
    for name in ("manifest.json", "config/lending.json", "projections/los.json"):
        dest = tmp_path / "suite_data" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "suite_data" / name, dest)

    def attach(ctx, day):
        ctx.as_of = day
        ctx._source.setting = lambda key, selected_day, **kw: read_los_setting(
            rt.conn, key, selected_day, root=tmp_path, **kw
        )
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: rt.conn.execute(
            "SELECT bundle_id FROM rdd_binding WHERE singleton=1"
        ).fetchone()[0]
        return ctx

    def mutate(key, update):
        manifest_path = tmp_path / "suite_data/manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        for name in ("config/lending.json", "projections/los.json"):
            path = tmp_path / "suite_data" / name
            data = json.loads(path.read_bytes())
            setting = next(item for item in data["settings"] if item["key"] == key)
            update(setting["rows"][0])
            raw = _canonical(data)
            path.write_bytes(raw)
            entry = next(item for item in manifest["core"]["files"] if item["path"] == name)
            entry.update(bytes=len(raw), sha256=_sha(raw))
        bundle = _sha(_canonical(manifest["core"]))
        manifest["bundle_id"] = bundle
        raw_manifest = _canonical(manifest)
        manifest_path.write_bytes(raw_manifest)
        lock_path = tmp_path / "suite.lock.json"
        lock = json.loads(lock_path.read_bytes())
        lock.update(bundle_id=bundle, manifest_sha256=_sha(raw_manifest))
        lock_path.write_bytes(_canonical(lock))
        params = rt.conn.execute("SELECT parameters_json FROM rdd_release LIMIT 1").fetchone()[0]
        rt.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (bundle, json.dumps(lock), params))
        rt.conn.execute("UPDATE rdd_binding SET bundle_id=?", (bundle,))

    return attach, mutate


def test_notice_clock_uses_real_dated_source_and_keeps_counteroffer_independent(release):
    attach, mutate = release

    def run(day):
        return evaluate("AR-06", attach(test_ar06.context(purposes=("consumer",)), day), "APP1")

    selected = run(date(2026, 10, 7))
    assert selected.outcome == "regime_a"
    assert selected.details["notice_days"] == 30 and selected.details["counteroffer_days"] == 90
    assert selected.details["setting_evidence"][0]["row_id"] == "ecoa-action-notice-snapshot"
    unsupported = run(date(2027, 3, 3))
    assert unsupported.outcome == "indeterminate" and unsupported.details["notice_days"] is None
    assert unsupported.details["written_notice_with_reasons_floor"] is True
    assert unsupported.details["reduced_approval_policy"] == "selected"
    assert any(x["row_id"] == "d03-independent-counteroffer-clock" for x in unsupported.details["setting_evidence"])
    assert "setting:ecoa.action_notice_timing:verified_dated_row" in unsupported.missing_facts
    mutate("ecoa.action_notice_timing", lambda row: row["value"].update(completed_application_days="31"))
    changed = run(date(2026, 10, 7))
    assert changed.details["notice_days"] == 31 and changed.details["counteroffer_days"] == 90
    assert changed.details["setting_evidence"][0]["bundle_id"] != selected.details["setting_evidence"][0]["bundle_id"]


def test_business_revenue_boundary_scope_missing_and_mutation(release):
    attach, mutate = release

    def run(revenues):
        ctx = test_ar06.context(revenues=revenues, roles=["applicant", "co_applicant"])
        return evaluate("AR-06", attach(ctx, date(2026, 10, 7)), "APP1")

    assert run((Decimal("1000000"), Decimal("2000000"))).outcome == "regime_b"
    assert run((Decimal("1000000.01"), Decimal("2000000"))).outcome == "regime_c"
    assert run((None, Decimal("2000000"))).outcome == "indeterminate"
    mutate("ecoa.business_notice.revenue_boundary", lambda row: row.update(value="900000"))
    changed = run((Decimal("1000000"), Decimal("2000000")))
    assert changed.outcome == "regime_c"
    assert any(x["key"] == "ecoa.business_notice.revenue_boundary" for x in changed.details["setting_evidence"])
    assert evaluate("AR-06", test_ar06.context(revenues=(Decimal("1000000"),)), "APP1").outcome == "regime_b"


def test_mixed_and_undecided_scope_stays_separate_from_policy(release):
    attach, _ = release
    mixed = test_ar06.context(purposes=("agricultural", "consumer"), revenues=(Decimal("2000000"),))
    assert evaluate("AR-06", attach(mixed, date(2026, 10, 7)), "APP1").outcome == "regime_a"
    unknown = test_ar06.context(purposes=("agricultural", None), revenues=(Decimal("2000000"),))
    result = evaluate("AR-06", attach(unknown, date(2027, 3, 3)), "APP1")
    assert result.outcome == "indeterminate" and "determination:AR-01:CR2" in result.missing_facts
    assert result.details["written_notice_with_reasons_floor"] is True


def test_score_route_is_proposal_per_person_and_legal_timing_stays_open(release):
    attach, mutate = release

    def run(day=date(2027, 3, 3)):
        ctx = test_ar18.context(others=(("co_applicant", {"CRPT2": True}),))
        return evaluate("AR-18", attach(ctx, day), "CR1")

    result = run()
    assert result.outcome == "score_disclosure_exception"
    assert result.details["credit_report_ids"] == ["CRPT1", "CRPT2"]
    assert result.details["proposed_route_only"] is True and result.details["delivery_status"] == "not_established"
    assert result.details["policy_status"] == "selected" and result.details["legal_timing_status"] == "review"
    assert "setting:fcra.risk_pricing.notice_timing:verified_dated_row" in result.missing_facts
    assert run(date(2027, 3, 2)).details["policy_status"] == "review"
    mutate("lender.d18.each_consumer_delivery", lambda row: row.update(value="unknown change"))
    assert run().details["policy_status"] == "review"


def test_bound_database_rule_uses_actual_source_and_keeps_missing_clock_visible(rt):
    from los.rules.base import RuleContext
    from los.rules.sources import DatabaseSource

    rt.conn.execute("INSERT INTO application (id,created_at,created_by) VALUES ('APP-BOUND','2026-10-01','test')")
    rt.conn.execute(
        "INSERT INTO credit_request (id,application_id,created_at,created_by) "
        "VALUES ('CR-BOUND','APP-BOUND','2026-10-01','test')"
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id,rule_version,subject_entity,subject_id,outcome,details,evaluated_at) "
        "VALUES ('AR-01','1','credit_request','CR-BOUND','consumer','{}','2026-10-07T00:00:00+00:00')"
    )
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    historical = evaluate("AR-06", RuleContext(source, date(2026, 10, 7)), "APP-BOUND")
    assert historical.outcome == "regime_a" and historical.details["notice_days"] == 30
    assert historical.details["setting_evidence"][0]["bundle_id"] == source.matched_release()
    current = evaluate("AR-06", RuleContext(source, date(2027, 3, 3)), "APP-BOUND")
    assert current.outcome == "regime_a" and current.details["notice_days"] == 30
    assert current.details["written_notice_with_reasons_floor"]
    assert any(x["row_id"] == "continuity-ecoa-action-notice-snapshot" for x in current.details["setting_evidence"])
    read = source.setting
    source.setting = lambda key, day, **kwargs: None if key == "ecoa.action_notice_timing" else read(key, day, **kwargs)
    unavailable = evaluate("AR-06", RuleContext(source, date(2027, 3, 3)), "APP-BOUND")
    assert unavailable.outcome == "indeterminate" and unavailable.details["written_notice_with_reasons_floor"]
    assert "setting:ecoa.action_notice_timing:verified_dated_row" in unavailable.missing_facts


def test_monitoring_firewall_and_per_applicant_refusal_stay_visible(rt):
    from los import monitoring
    from los.errors import RestrictedError
    from tests.test_monitoring import mrt, requested

    database = mrt.__wrapped__(rt)
    requested(database)
    monitoring.record(
        database, "APP1", "P1", {"applicant_declined": {"sex": True}}, by="u-officer", user_roles=["loan_officer"]
    )
    with pytest.raises(RestrictedError):
        monitoring.read(database, "APP1", "P1", by="u-under", user_roles=["underwriter"])
    found = monitoring.read(database, "APP1", "P1", by="u-comp", user_roles=["compliance"])
    assert found["applicant_declined"]["sex"] is True
    assert monitoring.access_log_of(database, "APP1")[-2].allowed is False


def test_valuation_notice_dated_source_and_independent_calendar_scope(rt):
    from dataclasses import replace

    from tests.rules import test_ar07

    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx = test_ar07.context()
    from datetime import UTC, datetime

    ctx._source._facts[("collateral", "C1")]["residential_units"] = 4
    ctx._source._facts[("application", "APP1")] = {"received_at": datetime(2027, 3, 1, 18, tzinfo=UTC)}
    ctx.as_of = date(2027, 3, 3)
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def real(key, day, **kwargs):
        return read_los_setting(rt.conn, key, day, root=ROOT, **kwargs)

    ctx._source.setting = real
    result = evaluate("AR-07", ctx, "CR1")
    assert result.outcome == "applies" and result.details["valuation_timing_source"] == "selected"
    assert result.details["valuation_timing_evidence"]["row_id"] == "continuity-ecoa-valuation-snapshot"
    assert result.details["notice_calendar"] == "creditor_open_business_days"
    assert result.details["delivery_calendar"] == "specific_business_days"
    ctx._source.setting = lambda key, day, **kwargs: None
    missing = evaluate("AR-07", ctx, "CR1")
    assert missing.outcome == "applies" and missing.details["valuation_timing_source"] == "review"
    assert "setting:ecoa.valuation_copy_requirements:verified_dated_row" in missing.missing_facts
    ctx._source.setting = lambda key, day, **kwargs: replace(real(key, day, **kwargs), value={})
    assert evaluate("AR-07", ctx, "CR1").details["valuation_timing_source"] == "review"


def test_score_route_reads_dated_fcra_timing_without_claiming_delivery(rt):
    day = date(2027, 3, 3)
    ctx = test_ar18.context(others=(("co_applicant", {"CRPT2": True}),))
    ctx.as_of = day
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, selected_day, **kw: read_los_setting(rt.conn, key, selected_day, root=ROOT, **kw)
    result = evaluate("AR-18", ctx, "CR1")
    assert result.details["legal_timing_status"] == "selected"
    assert result.details["delivery_status"] == "not_established"
    assert result.details["credit_report_ids"] == ["CRPT1", "CRPT2"]
    assert any(row["row_id"] == "continuity-fcra-risk-notice-snapshot" for row in result.details["setting_evidence"])
    read = ctx._source.setting
    ctx._source.setting = lambda key, selected_day, **kw: (
        None if key == "fcra.risk_pricing.notice_timing" else read(key, selected_day, **kw)
    )
    assert evaluate("AR-18", ctx, "CR1").details["legal_timing_status"] == "review"


def test_dated_demo_notice_identity_and_hmda_gaps(rt):
    from los.notices.render import _param
    from los.reports.hmda_transmittal import profile
    from los.services.credit_bureau import _parameter
    from los.suite_data import read_los_setting

    selected = read_los_setting(
        rt.conn,
        "policy.native.ecoa_agency_name_address",
        rt.clock.now().date(),
        unit="none",
        selector="effective_date",
        value_type="text",
    )
    assert selected is not None and _param(rt, "ecoa_agency_name_address") == selected.value
    bureau = read_los_setting(
        rt.conn,
        "policy.native.credit_bureau_name",
        rt.clock.today(),
        unit="none",
        selector="effective_date",
        value_type="text",
    )
    assert bureau is not None and bureau.authority_class == "synthetic_demo_profile"
    assert _parameter(rt, "credit_bureau_name") == bureau.value
    report = profile(rt, "2027")
    assert "lei" not in report and "contact_name" not in report and "tax_id" not in report


def test_matched_identity_reader_never_falls_back_when_source_missing(rt, monkeypatch):
    import los.suite_data
    from los.errors import ControlError, FactError
    from los.notices.render import _param
    from los.reports.hmda_transmittal import profile
    from los.services.credit_bureau import _parameter

    monkeypatch.setattr(los.suite_data, "read_los_setting", lambda *args, **kwargs: None)
    with pytest.raises(ControlError):
        _param(rt, "ecoa_agency_name_address")
    with pytest.raises(FactError):
        _parameter(rt, "credit_bureau_name")
    assert "lei" not in profile(rt, "2027")


def test_vmi_unit_limit_is_independent_of_valuation_copy_scope(rt):
    from dataclasses import replace

    from tests.rules import test_ar07

    day = date(2027, 3, 3)
    ctx = test_ar07.context()
    from datetime import UTC, datetime

    ctx._source._facts[("collateral", "C1")]["residential_units"] = 4
    ctx._source._facts[("application", "APP1")] = {"received_at": datetime(2027, 3, 1, 18, tzinfo=UTC)}
    ctx.as_of = day
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def source(key, when, **kwargs):
        return read_los_setting(rt.conn, key, when, root=ROOT, **kwargs)

    ctx._source.setting = source
    result = evaluate("AR-07", ctx, "CR1")
    assert result.details["appraisal_copies_required"] is True
    assert result.details["monitoring_information_required"] is True
    ctx._source.setting = lambda key, when, **kw: (
        replace(source(key, when, **kw), value=3) if key == "vmi.dwelling.maximum_units" else source(key, when, **kw)
    )
    changed = evaluate("AR-07", ctx, "CR1")
    assert changed.details["appraisal_copies_required"] is True
    assert changed.details["monitoring_information_required"] is False
    ctx._source.setting = lambda key, when, **kw: (
        None if key == "vmi.dwelling.maximum_units" else source(key, when, **kw)
    )
    missing = evaluate("AR-07", ctx, "CR1")
    assert missing.details["appraisal_copies_required"] is True
    assert missing.details["monitoring_information_required"] is None
    assert "setting:vmi.dwelling.maximum_units:verified_dated_row" in missing.missing_facts


def test_hmda_minimum_reads_dated_setting_and_holds_missing(rt):
    from dataclasses import replace

    from tests.rules import test_ar08

    day = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx = test_ar08.context(amount="499.99")
    ctx.as_of = day
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def source(key, when, **kw):
        return read_los_setting(rt.conn, key, when, root=ROOT, **kw)

    ctx._source.setting = source
    assert evaluate("AR-08", ctx, "CR1").details["exclusion_reason"] == "under_minimum_amount"
    assert any(row.row_id == "continuity-hmda-small-amount-snapshot" for row in ctx.setting_reads)
    ctx._source.setting = lambda key, when, **kw: (
        replace(source(key, when, **kw), value=Decimal("400"))
        if key == "hmda.excluded.small_amount"
        else source(key, when, **kw)
    )
    assert evaluate("AR-08", ctx, "CR1").outcome == "reportable"
    ctx._source.setting = lambda key, when, **kw: (
        None if key == "hmda.excluded.small_amount" else source(key, when, **kw)
    )
    assert "setting:hmda.excluded.small_amount:verified_dated_row" in evaluate("AR-08", ctx, "CR1").missing_facts


def test_fcra_render_sources_preserve_factor_and_missing_boundaries(rt, monkeypatch):
    from dataclasses import replace

    import los.suite_data
    from los.errors import ControlError
    from los.notices.render import _fcra_notice_sources, _key_factors

    ordinary, inquiry = _fcra_notice_sources(rt)
    assert (ordinary, inquiry) == (4, 5)
    assert len(_key_factors(["a", "b", "c", "d", "inquiries"], ordinary, inquiry)) == 5
    source = los.suite_data.read_los_setting
    monkeypatch.setattr(
        los.suite_data,
        "read_los_setting",
        lambda conn, key, *a, **kw: None if key == "fcra.information_request.timing" else source(conn, key, *a, **kw),
    )
    with pytest.raises(ControlError):
        _fcra_notice_sources(rt)
    monkeypatch.setattr(
        los.suite_data,
        "read_los_setting",
        lambda conn, key, *a, **kw: (
            replace(source(conn, key, *a, **kw), value={})
            if key == "fcra.credit_score.maximum_key_factors"
            else source(conn, key, *a, **kw)
        ),
    )
    with pytest.raises(ControlError):
        _fcra_notice_sources(rt)
