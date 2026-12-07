"""The agricultural and commercial demonstration scenarios (s02 to s05, s07, s08).

For each scenario: load all seed folders into a new database, run the rules for the applications of the scenario,
and compare each row of `expected.csv` with the current determination. No determination of a scenario may be
`indeterminate` unless `expected.csv` says so.
"""

import csv
from pathlib import Path

import pytest

from los.db.loader import load_seed
from los.rules import determinations
from los.rules.engine import run_rules

SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed"
SCENARIOS = [
    "s02-ag-operating-llc",
    "s03-farm-real-estate",
    "s04-ybs-family",
    "s05-lending-limit-group",
    "s07-denied-review",
    "s08-hvcre-facility",
]


def _read(scenario: str, name: str) -> list[dict[str, str]]:
    with (SEED_DIR / scenario / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


@pytest.fixture
def ran_rt(rt):
    """A runtime with all of `data/seed` loaded and the rules run for every application of this step."""
    load_seed(rt.conn, rt.catalog, rt.store, SEED_DIR)
    for scenario in SCENARIOS:
        for row in _read(scenario, "application.csv"):
            run_rules(rt, row["id"])
    return rt


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_scenario_has_documents(scenario):
    assert (SEED_DIR / scenario / "README.md").is_file()
    assert (SEED_DIR / scenario / "expected.csv").is_file()


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_expected_outcomes(ran_rt, scenario):
    rows = _read(scenario, "expected.csv")
    assert rows
    for row in rows:
        current = determinations.current(ran_rt.conn, row["rule_id"], row["subject_id"])
        assert current is not None, f"{row['rule_id']} did not run for {row['subject_id']}"
        assert current.outcome == row["outcome"], f"{row['rule_id']} {row['subject_id']}: {current.rationale}"


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_no_unexpected_indeterminate(ran_rt, scenario):
    expected = {
        (r["rule_id"], r["subject_id"]) for r in _read(scenario, "expected.csv") if r["outcome"] == "indeterminate"
    }
    prefix = scenario.split("-")[0] + "-"
    rows = ran_rt.conn.execute(
        "SELECT rule_id, subject_id, missing_facts FROM determination"
        " WHERE superseded_at IS NULL AND outcome = 'indeterminate' AND subject_id LIKE ?",
        (prefix + "%",),
    ).fetchall()
    unexpected = [(r[0], r[1], r[2]) for r in rows if (r[0], r[1]) not in expected]
    assert not unexpected
