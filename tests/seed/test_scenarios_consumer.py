"""Tests of the consumer seed scenarios: load all seed folders, run the rules, compare `expected.csv`."""

import csv
from pathlib import Path

import pytest

from los.db.loader import load_seed
from los.rules import determinations
from los.rules.engine import run_rules, subjects

SEED = Path(__file__).resolve().parents[2] / "data" / "seed"
SCENARIOS = {
    "s01-rural-home": "s01-app-1",
    "s10-hpml-purchase": "s10-app-1",
    "s06-flood-home": "s06-app-1",
    "s09-hmda-home": "s09-app-1",
}
INDETERMINATE = "indeterminate"


@pytest.fixture
def loaded(rt):
    """The runtime with all seed folders loaded. The loader skips `expected.csv`."""
    load_seed(rt.conn, rt.catalog, rt.store, SEED)
    return rt


def _expected(scenario: str) -> list[dict[str, str]]:
    with (SEED / scenario / "expected.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


@pytest.mark.parametrize("scenario", sorted(SCENARIOS))
def test_scenario_gives_the_expected_outcomes(loaded, scenario):
    run_rules(loaded, SCENARIOS[scenario])
    expected = _expected(scenario)
    assert expected
    for row in expected:
        current = determinations.current(loaded.conn, row["rule_id"], row["subject_id"])
        assert current is not None, f"{row['rule_id']} {row['subject_id']}: no determination"
        assert current.outcome == row["outcome"], f"{row['rule_id']} {row['subject_id']}"


@pytest.mark.parametrize("scenario", sorted(SCENARIOS))
def test_scenario_has_no_unexpected_indeterminate(loaded, scenario):
    run_rules(loaded, SCENARIOS[scenario])
    allowed = {(r["rule_id"], r["subject_id"]) for r in _expected(scenario) if r["outcome"] == INDETERMINATE}
    application_id = SCENARIOS[scenario]
    ids = {
        subject
        for entity in ("application", "credit_request", "collateral", "collateral_link")
        for subject in subjects(loaded, application_id, entity)
    }
    found = {
        (row["rule_id"], row["subject_id"])
        for row in loaded.conn.execute(
            "SELECT rule_id, subject_id FROM determination WHERE superseded_at IS NULL AND outcome = ?",
            (INDETERMINATE,),
        )
        if row["subject_id"] in ids
    }
    assert found == allowed


def test_s10_hpml_thresholds(loaded):
    """AT-08 and AT-09: the stated APR gives spread 1.500 and an HPML, with a second appraisal."""
    run_rules(loaded, "s10-app-1")
    hpml = determinations.current(loaded.conn, "AR-05", "s10-cr-1")
    assert hpml is not None and hpml.outcome == "hpml"
    assert hpml.details["rate_spread"] == "1.500"
    assert hpml.details["second_appraisal_required"] is True


def test_s06_flood_coverage(loaded):
    """AT-15: a designated loan; coverage is the lesser of the loan and the NFIP maximum."""
    run_rules(loaded, "s06-app-1")
    flood = determinations.current(loaded.conn, "AR-16", "s06-cl-1")
    assert flood is not None
    assert flood.details["required_coverage"] == "250000.00"
