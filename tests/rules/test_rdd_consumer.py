"""Cross-domain checks use the same verified offline release."""

from tests.rules import test_mortgage_policy_rdd, test_notice_policy_rdd, test_product_policy_rdd


def test_mortgage_and_notice_sources_share_matched_binding(rt):
    test_mortgage_policy_rdd.test_overlay_hpml_and_annual_sources(rt)
    test_notice_policy_rdd.test_score_route_reads_dated_fcra_timing_without_claiming_delivery(rt)
    test_notice_policy_rdd.test_vmi_unit_limit_is_independent_of_valuation_copy_scope(rt)


def test_mortgage_baseline_and_product_fail_closed_without_overlay(rt, monkeypatch):
    test_mortgage_policy_rdd.test_overlay_hpml_and_annual_sources(rt)
    test_product_policy_rdd.test_overlay_required_for_dated_product_sources(rt, monkeypatch)


def test_product_boundaries_and_changed_sources(rt):
    test_product_policy_rdd.test_construction_and_installment_changed_values(rt)
    test_product_policy_rdd.test_mla_typed_timing_and_mapr_are_separate_from_verified_status(rt)


def test_notice_identity_and_restricted_monitoring_remain_separate(rt):
    test_notice_policy_rdd.test_dated_demo_notice_identity_and_hmda_gaps(rt)
    test_notice_policy_rdd.test_monitoring_firewall_and_per_applicant_refusal_stay_visible(rt)


def test_missing_annual_sources_do_not_fall_back(rt, tmp_path):
    test_mortgage_policy_rdd.test_actual_qm_release_does_not_use_unadmitted_tiers_or_legacy_assets(rt, tmp_path)


def test_shared_binding_keeps_hpml_independent_of_missing_mla_source(rt):
    from datetime import date

    from los.rules.ar21_mla_coverage import mla_coverage
    from los.rules.sources import DatabaseSource

    day = date(2026, 12, 7)
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    mortgage = test_mortgage_policy_rdd.matched(test_mortgage_policy_rdd.hpml_context(day), rt)
    product = test_product_policy_rdd.matched(test_product_policy_rdd.status_context(day), rt)
    first_mortgage = test_mortgage_policy_rdd.run(mortgage)
    first_product = mla_coverage(product, "R")
    mortgage_row = next(x for x in mortgage.setting_reads if x.key == "hpml.rate_spread_thresholds")
    product_row = next(x for x in product.setting_reads if x.key == "mla.active_duty.order_period")
    assert first_mortgage.outcome == "hpml" and first_product.outcome == "covered"
    assert mortgage_row.bundle_id == product_row.bundle_id == source.matched_release()
    assert mortgage_row.authority_class == "regulatory_continuity" and mortgage_row.source_url
    assert product_row.row_id == "mla-order-period-snapshot" and product_row.source
    original = product._source.setting
    product._source.setting = lambda key, when, **kw: (
        None if key == "mla.active_duty.order_period" else original(key, when, **kw)
    )
    assert mla_coverage(product, "R").details["basis"] == "source_unavailable"
    assert test_mortgage_policy_rdd.run(mortgage).outcome == "hpml"
