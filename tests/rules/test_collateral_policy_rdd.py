"""Bound collateral rules retain dated provenance and hold unsupported proof."""

import json
import shutil
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from los.rules.base import evaluate
from los.suite_data import _canonical, _sha, read_los_policy_adoption, read_los_setting
from tests.rules import test_ar13, test_ar16, test_ar19

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def release(rt, tmp_path):
    shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
    for name in ("manifest.json", "config/lending.json", "projections/los.json"):
        target = tmp_path / "suite_data" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "suite_data" / name, target)

    def attach(ctx, *, cev=False, hvcre=False):
        def setting(key, day, **kwargs):
            if key == "cev.fca.income_capacity_threshold":
                from los.suite_data import SelectedSetting

                # This synthetic repin changes the appraisal threshold only.
                # Preserve a separate, explicit income threshold for this fixture.
                return SelectedSetting(
                    key,
                    "synthetic-income-threshold",
                    matched(),
                    day.isoformat(),
                    "event_date",
                    "USD",
                    "decimal",
                    Decimal("250000"),
                    "synthetic test fixture",
                    "2026-12-07",
                    "2026-12-08",
                )
            return read_los_setting(rt.conn, key, day, root=tmp_path, **kwargs)

        def matched():
            row = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()
            return row[0] if row else None

        ctx._source.setting = setting
        if cev or hvcre:
            ctx._source.policy_adoption = lambda key, when, **kwargs: read_los_policy_adoption(
                rt.conn, key, when, root=tmp_path, **kwargs
            )
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = matched
        return ctx

    def mutate(key, update):
        manifest_path = tmp_path / "suite_data/manifest.json"
        manifest = json.loads(manifest_path.read_bytes())
        for name in ("config/lending.json", "projections/los.json"):
            path = tmp_path / "suite_data" / name
            data = json.loads(path.read_bytes())
            selected = next(item for item in data["settings"] if item["key"] == key)
            update(selected["rows"][0]["value"])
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


def test_cev_dated_boundary_and_changed_authenticated_setting(release):
    attach, mutate = release

    def run(amount, day=date(2026, 12, 7)):
        ctx = test_ar13.context(value=amount)
        ctx.as_of = day
        return evaluate("AR-13", attach(ctx, cev=True), "CL1")

    assert run("250000").outcome == "valuation"
    original = run("250000.01")
    assert original.outcome == "appraisal_licensed_or_certified"
    assert original.details["setting_evidence"]["row_id"] == "cev-appraisal-snapshot"
    assert run("250000.01", date(2026, 12, 8)).outcome == "indeterminate"
    mutate("cev.fca.appraisal_thresholds", lambda row: row.update(licensed_above_usd="300000"))
    changed = run("250000.01")
    assert changed.outcome == "valuation"
    assert changed.details["setting_evidence"]["bundle_id"] != original.details["setting_evidence"]["bundle_id"]


def test_flood_property_result_and_separate_origination_hold(release):
    attach, _ = release
    ctx = test_ar16.context(
        as_of=date(2026, 12, 10),
        determinations=[test_ar16.determination(determination_date=date(2026, 12, 10))],
        credit_request={
            "flood_escrow_transaction_date": date(2026, 12, 10),
            "flood_contents_collateral": {"pledged": False},
        },
    )
    result = test_ar16.run(attach(ctx))
    assert result.outcome == "indeterminate"
    assert result.details["notice_required"] is True
    assert result.details["required_coverage"] == "250000.00"
    assert result.details["origination_proof"] == "review"
    assert any("origination_occurrence" in x for x in result.missing_facts)
    assert any(x["row_id"] == "nfip-maxima-snapshot" for x in result.details["setting_evidence"])
    ctx._source._facts[("credit_request", "CR1")].pop("flood_contents_collateral")
    missing = test_ar16.run(ctx)
    assert (
        missing.outcome == "indeterminate" and "credit_request:CR1:flood_contents_collateral" in missing.missing_facts
    )
    assert missing.details["notice_required"] is True


def test_flood_dated_maximum_mutation_and_contents_category(release):
    attach, mutate = release

    def run(contents):
        ctx = test_ar16.context(
            as_of=date(2026, 12, 10),
            determinations=[test_ar16.determination(determination_date=date(2026, 12, 10))],
            credit_request={"flood_escrow_transaction_date": date(2026, 12, 10), "flood_contents_collateral": contents},
        )
        return test_ar16.run(attach(ctx))

    contents = {
        "pledged": True,
        "building_id": "S1",
        "reference": "Synthetic schedule",
        "nfip_limit": "100000",
        "insurable_value": "80000",
    }
    initial = run(contents)
    assert initial.details["required_coverage"] == "330000.00"
    assert initial.details["contents"]["cap"] == "80000.00"
    invalid = run({**contents, "nfip_limit": "100001"})
    assert invalid.outcome == "indeterminate"
    assert "credit_request:CR1:flood_contents_collateral" in invalid.missing_facts
    mutate(
        "fzd.nfip.regular_program_maxima",
        lambda rows: next(
            row for row in rows if row.get("coverage") == "building" and row.get("property") == "single_family"
        ).update(maximum_usd="300000"),
    )
    changed = run(contents)
    assert changed.details["required_coverage"] == "380000.00"
    assert changed.details["setting_evidence"][0]["bundle_id"] != initial.details["setting_evidence"][0]["bundle_id"]
    assert changed.details["origination_proof"] == "review"


def test_hvcre_dated_exclusion_and_unsupported_date(release):
    attach, mutate = release

    def run(amount, day=date(2026, 10, 7)):
        ctx = test_ar19.context(
            as_of=day, credit_request={"expected_closing_date": day, "requested_amount": Decimal(amount)}
        )
        return evaluate("AR-19", attach(ctx, hvcre=True), "CR1")

    selected = run("499999.99")
    assert selected.outcome == "not_hvcre" and selected.details["exclusion"] == "small_loan"
    assert any(x["row_id"] == "hvcre-definition-snapshot" for x in selected.details["setting_evidence"])
    assert run("500000", date(2027, 3, 3)).outcome == "indeterminate"
    mutate("hvcre.definition.conditions", lambda row: row.update(small_loan_usd="400000"))
    assert run("499999.99").details.get("exclusion") != "small_loan"


def test_flood_escrow_profile_uses_verified_dated_release(rt):
    from dataclasses import replace

    from los.rules.flood_escrow import UNKNOWN, _lender_exception

    day = date(2027, 3, 3)
    ctx = test_ar16.context(as_of=day)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle

    def setting(key, when, **kwargs):
        return read_los_setting(rt.conn, key, when, root=ROOT, **kwargs)

    ctx._source.setting = setting
    assert _lender_exception(ctx, day) is False

    def missing_cutoff(key, when, **kwargs):
        return None if key == "fzd.flood_escrow.small_institution_assets" else setting(key, when, **kwargs)

    ctx._source.setting = missing_cutoff
    assert _lender_exception(ctx, day) == UNKNOWN

    def foreign_profile(key, when, **kwargs):
        row = setting(key, when, **kwargs)
        return replace(row, bundle_id="other") if key == "policy.native.flood_escrow_lender_profile" else row

    ctx._source.setting = foreign_profile
    assert _lender_exception(ctx, day) == UNKNOWN


def test_d12_fresh_order_applies_only_after_verified_adoption(rt):
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]

    def run(day):
        ctx = test_ar16.context(
            as_of=day,
            determinations=[test_ar16.determination(determination_date=day)],
            credit_request={"flood_escrow_transaction_date": day, "flood_contents_collateral": {"pledged": False}},
        )
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle
        ctx._source.setting = lambda key, when, **args: read_los_setting(rt.conn, key, when, root=ROOT, **args)
        ctx._source.policy_adoption = lambda key, when, **args: read_los_policy_adoption(
            rt.conn, key, when, root=ROOT, **args
        )
        return test_ar16.run(ctx)

    before = run(date(2027, 3, 1))
    assert before.details["origination_proof"] == "before_adoption"
    assert not any("flood_determination_origination_occurrence" in x for x in before.missing_facts)
    after = run(date(2027, 3, 3))
    assert after.outcome == "indeterminate"
    assert after.details["origination_proof"] == "review"
    assert any("flood_determination_origination_occurrence" in x for x in after.missing_facts)


def test_large_flood_loan_does_not_need_origination_date_to_reject_small_loan_exemption(rt):
    from los.rules.ar16_flood import _exemption
    from los.rules.base import MissingFact

    day = date(2027, 3, 1)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx = test_ar16.context(as_of=day)
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, when, **args: read_los_setting(rt.conn, key, when, root=ROOT, **args)
    ctx._source._facts[("credit_request", "CR1")].pop("flood_escrow_transaction_date", None)
    ctx._source._facts[("credit_request", "CR1")]["note_amount"] = Decimal("5000.01")
    assert _exemption(ctx, "C1", "CR1") == ""
    ctx._source._facts[("credit_request", "CR1")]["note_amount"] = Decimal("5000.00")
    with pytest.raises(MissingFact, match="flood_escrow_transaction_date"):
        _exemption(ctx, "C1", "CR1")


def test_cev_income_threshold_is_independent_of_appraisal_threshold(rt):
    from dataclasses import replace

    day = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]

    def run(income_override=None):
        ctx = test_ar13.context(value="260000")
        ctx.as_of = day
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle

        def setting(key, when, **kwargs):
            selected = read_los_setting(rt.conn, key, when, root=ROOT, **kwargs)
            if key == "cev.fca.income_capacity_threshold" and income_override is not None:
                return replace(selected, value=income_override)
            return selected

        ctx._source.setting = setting
        ctx._source.policy_adoption = lambda key, when, **kwargs: read_los_policy_adoption(
            rt.conn, key, when, root=ROOT, **kwargs
        )
        return evaluate("AR-13", ctx, "CL1")

    original = run()
    assert original.outcome == "appraisal_licensed_or_certified"
    assert "collateral_link:CL1:income_capacity_basis" in original.missing_facts
    changed = run(Decimal("300000"))
    assert changed.outcome == original.outcome
    assert "collateral_link:CL1:income_capacity_basis" not in changed.missing_facts
    assert changed.details["income_capacity_documentation_required"] is False


def test_hvcre_2027_guidance_and_definition_from_matched_release(rt):
    day = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx = test_ar19.context(
        as_of=day, credit_request={"expected_closing_date": day, "requested_amount": Decimal("499999.99")}
    )
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, when, **args: read_los_setting(rt.conn, key, when, root=ROOT, **args)
    ctx._source.policy_adoption = lambda key, when, **args: read_los_policy_adoption(
        rt.conn, key, when, root=ROOT, **args
    )
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "not_hvcre" and result.details["exclusion"] == "small_loan"
    evidence = {row["key"]: row["row_id"] for row in result.details["setting_evidence"]}
    assert evidence["lender.d25.guidance_adoption_date"] == "d25-guidance-adoption-date"
    assert evidence["hvcre.fca.implementation_guidance"] == "continuity-hvcre-fca-guidance-2026"
    assert evidence["hvcre.definition.conditions"] == "continuity-hvcre-definition-snapshot"


def test_cev_synthetic_board_adoption_is_separate_evidence(rt):
    day = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx = test_ar13.context(value="250000")
    ctx.as_of = day
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, when, **args: read_los_setting(rt.conn, key, when, root=ROOT, **args)
    ctx._source.policy_adoption = lambda key, when, **args: read_los_policy_adoption(
        rt.conn, key, when, root=ROOT, **args
    )
    result = evaluate("AR-13", ctx, "CL1")
    board = result.details["board_adoption"]
    assert board["record_id"] == "BRD-2026-CEV-01"
    assert board["authority_class"] == "synthetic_demo_profile"
    assert board["source_url"] and board["counsel_review_required_before_production"] is True
    assert "bank_approval" not in board and "evaluator_independence" not in board
    real_setting = ctx._source.setting
    ctx._source.setting = lambda key, when, **args: (
        None if key == "policy.native.cev_board_adoption" else real_setting(key, when, **args)
    )
    missing = evaluate("AR-13", ctx, "CL1")
    assert missing.details["board_adoption"] == {"status": "review"}
    assert missing.outcome == result.outcome


def test_hvcre_property_ltv_uses_dated_category_and_holds_missing_or_changed_sources(rt):
    from dataclasses import replace

    day = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]

    def run(change=None):
        ctx = test_ar19.context(
            as_of=day, credit_request={"expected_closing_date": day, "borrower_contributed_capital": Decimal("600000")}
        )
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle

        def setting(key, when, **args):
            selected = read_los_setting(rt.conn, key, when, root=ROOT, **args)
            return change(selected) if key == "hvcre.appendix_a.ltv_limits" and change else selected

        ctx._source.setting = setting
        ctx._source.policy_adoption = lambda key, when, **args: read_los_policy_adoption(
            rt.conn, key, when, root=ROOT, **args
        )
        return evaluate("AR-19", ctx, "CR1")

    result = run()
    assert result.outcome == "not_hvcre" and result.details["ltv_limit_pct"] == "80", (
        result.missing_facts,
        result.rationale,
    )
    assert any(row["key"] == "hvcre.appendix_a.ltv_limits" for row in result.details["setting_evidence"])
    assert run(lambda _: None).outcome == "indeterminate"
    assert run(lambda row: replace(row, bundle_id="foreign")).outcome == "indeterminate"
    assert run(lambda row: replace(row, value=[])).outcome == "indeterminate"

    def lower(row):
        values = [dict(x) for x in row.value]
        next(x for x in values if x["category"] == "commercial_multifamily_other_nonresidential_construction")[
            "percent"
        ] = "40"
        return replace(row, value=values)

    assert run(lower).outcome == "hvcre"


def test_post_adoption_contents_requires_bound_building_category(rt):
    from los.rules.ar16_flood import contents_scope
    from los.rules.base import MissingFact

    day = date(2027, 3, 3)
    ctx = test_ar16.context(
        as_of=day,
        credit_request={
            "flood_contents_collateral": {
                "pledged": True,
                "building_id": "B1",
                "nfip_limit": "100000",
                "insurable_value": "80000",
                "reference": "synthetic",
            }
        },
    )
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, when, **args: read_los_setting(rt.conn, key, when, root=ROOT, **args)
    ctx._source.policy_adoption = lambda key, when, **args: read_los_policy_adoption(
        rt.conn, key, when, root=ROOT, **args
    )
    building = {"building_id": "B1", "status": "designated_loan"}
    with pytest.raises(MissingFact):
        contents_scope(ctx, "CR1", [building])
    assert contents_scope(ctx, "CR1", [{**building, "nfip_limit_key": "residential_1_4_building"}]) == {
        "building_id": "B1",
        "cap": "80000.00",
    }


def test_hvcre_new_origination_on_implementation_day_uses_guidance(rt):
    day = date(2026, 1, 1)
    ctx = test_ar19.context(
        as_of=day, credit_request={"expected_closing_date": day, "requested_amount": Decimal("499999.99")}
    )
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, when, **args: read_los_setting(rt.conn, key, when, root=ROOT, **args)
    ctx._source.policy_adoption = lambda key, when, **args: read_los_policy_adoption(
        rt.conn, key, when, root=ROOT, **args
    )
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "not_hvcre" and result.details["exclusion"] == "small_loan"
    evidence = {row["key"]: row["row_id"] for row in result.details["setting_evidence"]}
    assert evidence["hvcre.fca.implementation_guidance"] == "hvcre-fca-guidance-2026"
    assert evidence["hvcre.definition.conditions"] == "continuity-hvcre-definition-snapshot"


def test_hvcre_undated_candidate_is_separate_from_origination(rt):
    from dataclasses import replace
    from datetime import datetime
    from zoneinfo import ZoneInfo

    day = date(2027, 3, 3)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]

    def context():
        ctx = test_ar19.context(
            as_of=day, credit_request={"expected_closing_date": None, "borrower_contributed_capital": Decimal("600000")}
        )
        ctx._source.binding_status = lambda: "matched"
        ctx._source.matched_release = lambda: bundle
        ctx._source.setting = lambda key, when, **args: read_los_setting(rt.conn, key, when, root=ROOT, **args)
        ctx._source.policy_adoption = lambda key, when, **args: read_los_policy_adoption(
            rt.conn, key, when, root=ROOT, **args
        )
        return ctx

    ctx = context()
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "not_hvcre" and result.details["exclusion"] == "contributed_capital"
    assert result.details["origination_date_basis"] == "unverified_evaluation_proxy"
    assert result.details["origination_date_review"] == "review_required"
    assert result.details["candidate_terms_relationship"] == "review_required"
    assert "transaction_date" not in result.details

    ctx = context()
    fact = ctx._source._facts[("credit_request", "CR1")]
    fact["hvcre_capital_evidence"] = {**fact["hvcre_capital_evidence"], "loan_amount": "1999999"}
    assert evaluate("AR-19", ctx, "CR1").outcome == "indeterminate"

    ctx = context()
    setting = ctx._source.setting

    def lower_ltv(key, when, **kwargs):
        row = setting(key, when, **kwargs)
        if row is not None and key == "hvcre.appendix_a.ltv_limits":
            values = [dict(value) for value in row.value]
            next(x for x in values if x["category"] == "commercial_multifamily_other_nonresidential_construction")[
                "percent"
            ] = "40"
            return replace(row, value=values)
        return row

    ctx._source.setting = lower_ltv
    assert evaluate("AR-19", ctx, "CR1").outcome == "indeterminate"

    ctx = context()
    ctx._source._children[("credit_request", "CR1", "loan")] = ["L1"]
    ctx._source._facts[("loan", "L1")] = {"consummated_at": datetime(2028, 1, 1, tzinfo=ZoneInfo("America/Chicago"))}
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:consistent_origination_date" in result.missing_facts


def test_hvcre_prefers_actual_loan_date_and_holds_inconsistent_dates(rt):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    day = date(2027, 3, 4)
    bundle = rt.conn.execute("SELECT bundle_id FROM rdd_binding WHERE singleton=1").fetchone()[0]
    ctx = test_ar19.context(
        as_of=day, credit_request={"expected_closing_date": day, "borrower_contributed_capital": Decimal("600000")}
    )
    ctx._source.binding_status = lambda: "matched"
    ctx._source.matched_release = lambda: bundle
    ctx._source.setting = lambda key, when, **args: read_los_setting(rt.conn, key, when, root=ROOT, **args)
    ctx._source.policy_adoption = lambda key, when, **args: read_los_policy_adoption(
        rt.conn, key, when, root=ROOT, **args
    )
    ctx._source._children[("credit_request", "CR1", "loan")] = ["L1"]
    ctx._source._facts[("loan", "L1")] = {"consummated_at": datetime(2027, 3, 3, tzinfo=ZoneInfo("America/Chicago"))}
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "not_hvcre", result
    assert result.details["transaction_date"] == "2027-03-03"
    assert result.details["origination_date_basis"] == "actual_consummation"
    ctx._source._children[("credit_request", "CR1", "loan")].append("L2")
    ctx._source._facts[("loan", "L2")] = {"consummated_at": datetime(2027, 3, 2, tzinfo=ZoneInfo("America/Chicago"))}
    result = evaluate("AR-19", ctx, "CR1")
    assert result.outcome == "indeterminate"
    assert "credit_request:CR1:consistent_origination_date" in result.missing_facts
