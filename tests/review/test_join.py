"""Protect the portfolio checker from omitted evidence and unsupported matches."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

from los.review.contract import DOMAINS

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "suite_data"
spec = importlib.util.spec_from_file_location("portfolio_fixture_checker", ROOT / "scripts/verify_rdd_portfolio.py")
assert spec is not None and spec.loader is not None
portfolio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(portfolio)


def _fixture_inputs():
    directory = json.loads((DATA / "contracts/directory.json").read_bytes())
    domains = json.loads((DATA / "vectors/domain-cases.json").read_bytes())["domains"]
    decisions = json.loads((DATA / "vectors/lender-mutations.json").read_bytes())["vectors"]
    return directory, domains, decisions


def test_fixture_inventory_authenticates_actual_release():
    assert portfolio.fixture_inventory()["contract_version"] == "1.1"


@pytest.mark.parametrize("mutation", ["missing", "unchanged", "hidden_failure", "invalid_link", "missing_decision"])
def test_fixture_inventory_rejects_scope_or_evidence_loss(mutation):
    directory, domains, decisions = _fixture_inputs()
    if mutation == "missing":
        domains.pop()
    if mutation == "unchanged":
        domains[0]["changed"]["case"] = copy.deepcopy(domains[0]["complete"]["case"])
    if mutation == "hidden_failure":
        domains[0]["insufficient"]["expected"] = domains[0]["complete"]["expected"]
    if mutation == "invalid_link":
        directory["domains"][0]["authority_url"] = "javascript:example"
    if mutation == "missing_decision":
        decisions.pop()
    with pytest.raises(ValueError):
        portfolio.validate_fixture_inventory(directory, domains, decisions)


def test_portfolio_rejects_repeated_held_domain_and_false_match():
    rows = [
        {"domain": key, "state": "not_run", "comparison": "not_run", "reason": "missing_evidence"} for key in DOMAINS
    ]
    body = {"domains": rows, "view": {"comparisons": []}}
    assert len(portfolio._case_state(body, "sample")) == len(DOMAINS)
    with pytest.raises(ValueError, match="missing native results"):
        portfolio.require_full_acceptance({"rows": rows})
    rows[0]["comparison"] = "match"
    with pytest.raises(ValueError, match="without matching proof"):
        portfolio._case_state(body, "sample")
    rows[-1]["domain"] = DOMAINS[0]
    with pytest.raises(ValueError, match="incomplete domain list"):
        portfolio._case_state(body, "sample")
