"""Cross-family proofs from the pinned and synthetic bound releases."""

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

from los.rules.base import evaluate
from tests.rules import test_ar19
from tests.rules import test_collateral_policy_rdd as collateral
from tests.rules import test_farm_policy_rdd as farm_policy

pytest_plugins = ("tests.rules.test_collateral_policy_rdd", "tests.rules.test_farm_policy_rdd")


def test_ybs_changed_threshold_and_provenance(farm, tmp_path, monkeypatch):
    farm_policy.test_ybs_bound_income_boundaries_provenance_and_mutation(farm, tmp_path, monkeypatch)


def test_territory_changed_county_and_provenance(farm, tmp_path, monkeypatch):
    farm_policy.test_territory_bound_charter_window_and_changed_county(farm, tmp_path, monkeypatch)


def test_eligibility_changed_ownership_and_provenance(farm, tmp_path, monkeypatch):
    farm_policy.test_processing_snapshot_and_changed_ownership(farm, tmp_path, monkeypatch)


def test_lending_limit_changed_base_and_hold(farm, tmp_path, monkeypatch):
    farm_policy.test_lending_base_mutation_stays_held(farm, tmp_path, monkeypatch)


def test_appraisal_changed_threshold_and_provenance(release):
    collateral.test_cev_dated_boundary_and_changed_authenticated_setting(release)


def test_flood_changed_maximum_and_provenance(release):
    collateral.test_flood_dated_maximum_mutation_and_contents_category(release)


def test_hvcre_changed_exclusion_and_source(release):
    attach, mutate = release

    def run():
        day = date(2026, 10, 7)
        ctx = test_ar19.context(
            as_of=day, credit_request={"expected_closing_date": day, "requested_amount": Decimal("499999.99")}
        )
        result = evaluate("AR-19", attach(ctx, hvcre=True), "CR1")
        return result, ctx

    original, _ = run()
    assert original.outcome == "not_hvcre" and original.details["exclusion"] == "small_loan"
    evidence = next(x for x in original.details["setting_evidence"] if x["key"] == "hvcre.definition.conditions")
    assert evidence["row_id"] == "hvcre-definition-snapshot"
    mutate("hvcre.definition.conditions", lambda row: row.update(small_loan_usd="400000"))
    changed, ctx = run()
    assert changed.outcome == "indeterminate"
    assert changed.missing_facts == ("setting:hvcre.exposure.risk_weight:verified_dated_row",)
    changed_row = next(x for x in ctx.setting_reads if x.key == "hvcre.definition.conditions")
    assert changed_row.bundle_id != evidence["bundle_id"]


def test_flood_escrow_actual_pin_and_missing_source(rt):
    collateral.test_flood_escrow_profile_uses_verified_dated_release(rt)


def test_hvcre_actual_pin_and_guidance(rt):
    collateral.test_hvcre_2027_guidance_and_definition_from_matched_release(rt)


def test_combined_fragment_keeps_predecessor_rows_and_reader_ids():
    root = Path(__file__).resolve().parents[2] / "docs"

    def read(name):
        with (root / name).open(newline="") as source:
            return list(csv.DictReader(source))

    combined = read("rdd-farm.csv")
    for row in read("rdd-farm-policy.csv"):
        assert any(
            item["setting_key"] == row["setting_key"]
            and item["selected_row"] == row["selected_row"]
            and item["test"] == row["test"]
            for item in combined
        )
    for row in read("rdd-collateral-policy.csv"):
        assert any(
            item["setting_key"] == row["key"]
            and item["selected_row"] == row["row_id"]
            and (not row["native_reader_id"] or item["native_reader_id"] == row["native_reader_id"])
            and item["test"] == row["test"]
            for item in combined
        )
