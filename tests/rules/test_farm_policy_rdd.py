"""Dated farm rule selections from the bound LOS release."""

import json
import shutil
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

import los.rules  # noqa: F401
import los.suite_data as suite_data
from los.rules.base import RuleContext, evaluate
from los.rules.sources import DatabaseSource
from los.suite_data import _canonical, _sha, read_los_setting
from tests.reports.test_reports import APP, CR, PARTY, _determine, _fact, _row, hrt

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def farm(rt):
    hrt.__wrapped__(rt)
    for entity, key, attr, value in [
        ("application", APP, "notice_recipient_party_id", PARTY),
        ("application_party", "AP1", "signs_note", True),
        ("application_party", "AP1", "liability", "primary"),
        ("party", PARTY, "owns_agricultural_land", "Y"),
        ("party", PARTY, "produces_agricultural_products", "N"),
        ("party", PARTY, "date_of_birth", date(1992, 3, 3)),
        ("party", PARTY, "year_began_farming", 1990),
        ("financial_statement", "FS1", "period_end", date(2026, 12, 31)),
        ("financial_statement", "FS1", "gross_cash_farm_income", Decimal("349999.99")),
        ("credit_request", CR, "expected_closing_date", date(2027, 3, 3)),
        ("credit_request", CR, "fca_lending_authority", "producer"),
        (
            "credit_request",
            CR,
            "ybs_reporting_basis",
            {
                "filing_year": 2027,
                "lending_title": "title_i",
                "loan_type": "production_intermediate_term",
                "record_type": "loan",
                "filing_treatment": "included",
                "supporting_document": "synthetic scope",
            },
        ),
    ]:
        _fact(
            rt,
            entity,
            key,
            attr,
            value,
            source="system_derived" if attr == "gross_cash_farm_income" else "applicant_stated",
        )
    return rt


def run(rt, rule, subject, day):
    ctx = RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), day)
    return evaluate(rule, ctx, subject), ctx


def _mutate(rt, tmp_path, monkeypatch, key, transform):
    """Make and bind an internally consistent isolated synthetic release."""
    shutil.copy2(ROOT / "suite.lock.json", tmp_path / "suite.lock.json")
    for name in ("manifest.json", "config/lending.json", "projections/los.json"):
        dest = tmp_path / "suite_data" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "suite_data" / name, dest)
    manifest_path = tmp_path / "suite_data/manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for name in ("config/lending.json", "projections/los.json"):
        path = tmp_path / "suite_data" / name
        value = json.loads(path.read_bytes())
        setting = next(x for x in value["settings"] if x["key"] == key)
        transform(setting)
        raw = _canonical(value)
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
    monkeypatch.setattr(
        DatabaseSource,
        "matched_release",
        lambda self: (
            bundle
            if json.loads(
                self.conn.execute("SELECT lock_json FROM rdd_release WHERE bundle_id=?", (bundle,)).fetchone()[0]
            )
            == json.loads(lock_path.read_bytes())
            else None
        ),
    )
    monkeypatch.setattr(
        DatabaseSource,
        "setting",
        lambda self, key, as_of, **kw: read_los_setting(self.conn, key, as_of, root=tmp_path, **kw),
    )
    return bundle


def test_ybs_bound_income_boundaries_provenance_and_mutation(farm, tmp_path, monkeypatch):
    result, ctx = run(farm, "AR-14", CR, date(2027, 3, 3))
    assert result.outcome == "ybs"
    assert result.details["candidate_small"] is True
    assert result.details["candidate_income"] == "349999.99"
    assert result.details["experience_basis"] == "calendar_year_approximation"
    assert len(result.details["settings"]) == 4 and len(ctx.setting_reads) == 4
    assert result.details["small_income_guidance"] == "matched"
    assert result.details["local_threshold_matches_guidance"] is True
    _fact(farm, "financial_statement", "FS1", "gross_cash_farm_income", Decimal("350000.00"), source="system_derived")
    result, _ = run(farm, "AR-14", CR, date(2027, 3, 3))
    assert result.details["candidate_small"] is False
    _fact(farm, "financial_statement", "FS1", "gross_cash_farm_income", Decimal("349999.99"), source="system_derived")
    bundle = _mutate(
        farm,
        tmp_path,
        monkeypatch,
        "policy.native.ybs_small_max_income",
        lambda x: x["rows"][0].update(value="300000.00"),
    )
    result, _ = run(farm, "AR-14", CR, date(2027, 3, 3))
    assert result.details["candidate_small"] is False
    assert result.details["settings"][2]["bundle_id"] == bundle


def test_territory_bound_charter_window_and_changed_county(farm, tmp_path, monkeypatch):
    _row(farm, "address", "TERR1", party_id=PARTY)
    _fact(farm, "address", "TERR1", "address_type", "operations")
    _fact(farm, "address", "TERR1", "county_fips", "19153")
    day = date(2026, 12, 13)
    result, _ = run(farm, "AR-12", APP, day)
    assert result.outcome == "in_territory"
    with monkeypatch.context() as patch:
        patch.setattr(suite_data, "select_continuity_overlay", lambda *args: None)
        old, _ = run(farm, "AR-12", APP, day)
        assert old.outcome == "indeterminate" and old.details["candidate_territory"] == "in_territory"
        assert old.details["d05_policy"] == "review_required"
        assert run(farm, "AR-12", APP, date(2026, 12, 14))[0].outcome == "indeterminate"
    assert run(farm, "AR-12", APP, date(2026, 12, 14))[0].outcome == "in_territory"
    _mutate(
        farm,
        tmp_path,
        monkeypatch,
        "policy.native.chartered_territory",
        lambda x: x["rows"][1].update(value=[r for r in x["rows"][1]["value"] if r["county_fips"] != "19153"]),
    )
    changed = run(farm, "AR-12", APP, day)[0]
    assert changed.outcome == "indeterminate" and changed.details["candidate_territory"] == "board_policy_required"


def test_lending_limit_missing_separate_dated_proofs(farm, monkeypatch):
    _fact(farm, "party", PARTY, "existing_exposure", Decimal("30000000.01"))
    result, ctx = run(farm, "AR-15", APP, date(2027, 3, 3))
    assert result.outcome == "over_limit"
    assert result.details["limit"] == "30000000.00"
    assert any(x.key == "policy.native.lending_limit_base" for x in ctx.setting_reads)
    assert result.details["portfolio_reconciliation"] == "review_required"
    assert result.details["portfolio_reconciliation_missing"] == f"application:{APP}:portfolio_reconciliation"
    with monkeypatch.context() as patch:
        patch.setattr(suite_data, "select_continuity_overlay", lambda *args: None)
        old, _ = run(farm, "AR-15", APP, date(2027, 3, 3))
        assert "setting:llim.borrower.maximum_fraction:verified_dated_row" in old.missing_facts
        old, _ = run(farm, "AR-15", APP, date(2026, 12, 7))
        assert "setting:policy.native.lending_limit_base:verified_dated_row" in old.missing_facts
    result, _ = run(farm, "AR-15", APP, date(2027, 8, 1))
    assert "setting:policy.native.lending_limit_base:verified_dated_row" in result.missing_facts


def test_d15_request_portion_is_not_a_legal_decision(farm):
    _determine(farm, "AR-10", APP, "farmer_rancher_aquatic")
    _fact(farm, "application", APP, "speculation_attestation", "Y")
    _fact(farm, "party", PARTY, "farming_posture", "part_time")
    _row(farm, "purpose_allocation", "PA-FARM", credit_request_id=CR)
    _row(farm, "purpose_allocation", "PA-OTHER", credit_request_id=CR)
    _fact(farm, "credit_request", CR, "requested_amount", Decimal("100.00"))
    for key, amount, category in [("PA-FARM", "50.00", "agricultural"), ("PA-OTHER", "50.00", "business_commercial")]:
        _fact(farm, "purpose_allocation", key, "amount", Decimal(amount))
        _fact(farm, "purpose_allocation", key, "purpose_class", category)
    result, _ = run(farm, "AR-11", APP, date(2027, 3, 3))
    assert result.outcome == "part_time" and result.details["d15_review"]["d15_request_screen"] == "review"
    _fact(farm, "purpose_allocation", "PA-FARM", "amount", Decimal("50.01"))
    _fact(farm, "purpose_allocation", "PA-OTHER", "amount", Decimal("49.99"))
    result, _ = run(farm, "AR-11", APP, date(2027, 3, 3))
    assert result.outcome == "part_time" and result.details["d15_review"]["d15_request_screen"] == "above_half"
    assert result.details["d15_review"]["d15_aggregate_credit"] == "unavailable"
    _determine(farm, "AR-10", APP, "indeterminate")
    result, _ = run(farm, "AR-11", APP, date(2027, 3, 3))
    assert result.outcome == "indeterminate" and result.details["d15_request_screen"] == "above_half"
    assert run(farm, "AR-11", APP, date(2027, 3, 2))[0].outcome == "indeterminate"


def test_processing_snapshot_and_changed_ownership(farm, tmp_path, monkeypatch):
    for key, value in (
        ("party_kind", "legal_entity"),
        ("formation_jurisdiction", "us_state"),
        ("owns_agricultural_land", "N"),
        ("produces_agricultural_products", "N"),
        ("pm_direct_extension_of_eligible_operation", "N"),
        ("pm_eligible_ownership_pct", Decimal("0.25")),
        ("pm_eligible_voting_or_management_control", "N"),
        ("pm_throughput_supplied_pct", Decimal("0.20")),
        ("pm_board_or_management_representation", "Y"),
        ("furnishes_farm_related_services", "N"),
    ):
        _fact(farm, "party", PARTY, key, value)
    day = date(2026, 12, 7)
    result, _ = run(farm, "AR-10", APP, day)
    assert result.outcome == "processing_marketing" and result.details["path"] == "pm_25_20_representation"
    assert result.details["settings"][0]["key"] == "elig.processing_marketing.ownership"
    with monkeypatch.context() as patch:
        patch.setattr(suite_data, "select_continuity_overlay", lambda *args: None)
        assert run(farm, "AR-10", APP, date(2026, 12, 8))[0].outcome == "indeterminate"
    assert run(farm, "AR-10", APP, date(2026, 12, 8))[0].outcome == "processing_marketing"
    _mutate(
        farm,
        tmp_path,
        monkeypatch,
        "elig.processing_marketing.ownership",
        lambda x: x["rows"][0]["value"].update(minority_min_percent="30"),
    )
    assert run(farm, "AR-10", APP, day)[0].outcome == "ineligible"


def test_lending_base_mutation_stays_held(farm, tmp_path, monkeypatch):
    _fact(farm, "party", PARTY, "existing_exposure", Decimal("20000000.01"))
    day = date(2027, 3, 3)
    baseline, ctx = run(farm, "AR-15", APP, day)
    base = next(x.value for x in ctx.setting_reads if x.key == "policy.native.lending_limit_base")
    assert base == Decimal("200000000")
    assert baseline.details["portfolio_reconciliation"] == "review_required"
    assert baseline.details["portfolio_reconciliation_missing"] == f"application:{APP}:portfolio_reconciliation"
    _mutate(
        farm,
        tmp_path,
        monkeypatch,
        "policy.native.lending_limit_base",
        lambda x: x["rows"][1].update(value="210000000.00"),
    )
    changed, _ = run(farm, "AR-15", APP, day)
    assert changed.outcome == "indeterminate" and changed.details["candidate_base"] == "210000000.00"
    assert "setting:llim.borrower.maximum_fraction:verified_dated_row" in changed.missing_facts
    assert changed.details["internal_warning"] == "unavailable"


def test_ybs_ignores_later_statement_and_keeps_scope_hold(farm):
    _row(farm, "financial_statement", "LATER", party_id=PARTY)
    _fact(farm, "financial_statement", "LATER", "period_end", date(2027, 12, 31))
    _fact(farm, "financial_statement", "LATER", "gross_cash_farm_income", Decimal("900000.00"), source="system_derived")
    result, _ = run(farm, "AR-14", CR, date(2027, 3, 3))
    assert result.outcome == "ybs" and result.details["candidate_income"] == "349999.99"


def test_d15_unrecognized_policy_is_held(farm, tmp_path, monkeypatch):
    _determine(farm, "AR-10", APP, "farmer_rancher_aquatic")
    _fact(farm, "application", APP, "speculation_attestation", "Y")
    _fact(farm, "party", PARTY, "farming_posture", "part_time")
    _mutate(
        farm,
        tmp_path,
        monkeypatch,
        "lender.d15.request_proceeds_screen",
        lambda x: x["rows"][0].update(value="unrecognized alternative policy"),
    )
    result, _ = run(farm, "AR-11", APP, date(2027, 3, 3))
    assert result.outcome == "part_time"
    missing = result.details["d15_review"]["missing_facts"]
    assert "setting:lender.d15.request_proceeds_screen:supported_dated_row" in missing


def test_broken_active_binding_holds(farm):
    original = farm.conn.execute("SELECT bundle_id,lock_json,parameters_json FROM rdd_release LIMIT 1").fetchone()
    other = "f" * 64
    farm.conn.execute("INSERT INTO rdd_release VALUES (?, ?, ?)", (other, original[1], original[2]))
    farm.conn.execute("UPDATE rdd_binding SET bundle_id=?", (other,))
    for rule, subject in (("AR-10", APP), ("AR-11", APP), ("AR-12", APP), ("AR-14", CR), ("AR-15", APP)):
        result, _ = run(farm, rule, subject, date(2027, 3, 3))
        assert result.outcome == "indeterminate"


def test_d05_partial_scoped_attestation_and_unknown_policy(farm, tmp_path, monkeypatch):
    _fact(farm, "credit_request", CR, "credit_form", "closed_end")
    _fact(farm, "credit_request", CR, "product_id", "term_real_estate")
    review = {
        "application_id": APP,
        "credit_request_id": CR,
        "borrower_party_id": PARTY,
        "credit_form": "closed_end",
        "product_id": "term_real_estate",
        "counties": ["19153"],
        "institution_ids": [],
        "institutions_complete": True,
        "reviewed_by": "reviewer",
        "reviewed_at": "2027-03-03T09:00:00-07:00",
    }
    _fact(farm, "application", APP, "territory_review", review)
    with monkeypatch.context() as patch:
        patch.setattr(suite_data, "select_continuity_overlay", lambda *args: None)
        result, _ = run(farm, "AR-12", APP, date(2027, 3, 3))
    assert result.outcome == "indeterminate"
    assert result.details["d05_scope_observation"] == "attested_identity_matches"
    assert result.details["d05_clearance"] == "review_required"
    _mutate(
        farm,
        tmp_path,
        monkeypatch,
        "lender.d05.peer_search_scope",
        lambda x: x["rows"][0].update(value="unrecognized policy"),
    )
    result, _ = run(farm, "AR-12", APP, date(2027, 3, 3))
    assert result.details["d05_scope_observation"] == "review"


def test_ybs_age_and_experience_proxy_boundaries(farm):
    _fact(farm, "party", PARTY, "year_began_farming", 2017)
    result, _ = run(farm, "AR-14", CR, date(2027, 3, 3))
    assert result.details["candidate_young"] is True
    assert result.details["candidate_beginning"] is True
    assert result.outcome == "ybs"
    assert result.details["joined_evidence_status"] == "review_required"
    _fact(farm, "party", PARTY, "date_of_birth", date(1991, 3, 3))
    _fact(farm, "party", PARTY, "year_began_farming", 2016)
    result, _ = run(farm, "AR-14", CR, date(2027, 3, 3))
    assert result.details["candidate_young"] is False
    assert result.details["candidate_beginning"] is False
    assert result.details["experience_basis"] == "calendar_year_approximation"
    assert result.outcome == "ybs"
    assert result.details["joined_evidence_status"] == "review_required"


@pytest.mark.parametrize(
    ("key", "change"),
    [
        ("llim.exposure_and_base", {"operator": "ge"}),
        ("llim.exposure_and_base", {"percent": "16"}),
        ("llim.related_borrower.attribution", {"stock_percent": "49"}),
        ("llim.related_borrower.attribution", {"voting_percent": "not a number"}),
        ("llim.related_borrower.attribution", None),
    ],
)
def test_lending_authorities_disagreement_holds(farm, monkeypatch, key, change):
    _fact(farm, "party", PARTY, "existing_exposure", Decimal("30000000.01"))
    day = date(2027, 3, 3)
    baseline, ctx = run(farm, "AR-15", APP, day)
    assert baseline.outcome == "over_limit"
    reads = {row.key: row for row in ctx.setting_reads}
    assert reads["llim.exposure_and_base"].row_id == "continuity-llim-exposure-snapshot"
    assert reads["llim.related_borrower.attribution"].row_id == "continuity-llim-attribution-snapshot"
    original = DatabaseSource.setting

    def altered(source, setting_key, as_of, **kwargs):
        row = original(source, setting_key, as_of, **kwargs)
        if setting_key == key and row is not None:
            return None if change is None else replace(row, value={**row.value, **change})
        return row

    monkeypatch.setattr(DatabaseSource, "setting", altered)
    result, _ = run(farm, "AR-15", APP, day)
    assert result.outcome == "indeterminate"
    assert "setting:llim.authorities:verified_agreement" in result.missing_facts


def test_ybs_sole_undated_income_is_only_local_proxy(farm, monkeypatch):
    original = DatabaseSource.fact

    def undated(source, entity, key, attribute):
        if entity == "financial_statement" and key == "FS1" and attribute == "period_end":
            return None
        return original(source, entity, key, attribute)

    monkeypatch.setattr(DatabaseSource, "fact", undated)
    day = date(2027, 3, 3)
    result, _ = run(farm, "AR-14", CR, day)
    assert result.outcome == "ybs"
    assert result.details["income_basis"] == "sole_undated_statement_unverified_proxy"
    assert "ybs:completed_year_period:verified" in result.details["joined_evidence_missing"]
    _row(farm, "financial_statement", "FS2", party_id=PARTY)
    _fact(farm, "financial_statement", "FS2", "period_end", date(2028, 1, 1))
    _fact(farm, "financial_statement", "FS2", "gross_cash_farm_income", Decimal("1"), source="system_derived")
    result, _ = run(farm, "AR-14", CR, day)
    assert result.outcome == "indeterminate"
    assert f"party:{PARTY}:financial_statement" in result.missing_facts
    _fact(farm, "financial_statement", "FS2", "period_end", date(2026, 12, 30))
    _fact(farm, "financial_statement", "FS2", "gross_cash_farm_income", Decimal("400000"), source="system_derived")
    result, _ = run(farm, "AR-14", CR, day)
    assert result.details["candidate_income"] == "400000.00"
    assert result.details["income_completed_year_evidence"] == "selected_dated_statement"
