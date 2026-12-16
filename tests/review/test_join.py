"""Protect the portfolio checker from omitted evidence and unsupported matches."""

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from los.review.contract import DOMAINS

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "suite_data"
sys.path.insert(0, str(ROOT / "scripts"))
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


def test_farm_witness_requires_actual_entity_and_no_inferred_path(monkeypatch):
    import sys
    from contextlib import nullcontext
    from types import SimpleNamespace

    case = {"borrower_type": "legal_entity", "produces_agricultural_products": True}
    scoped = {
        "input_digest": "fixture-digest",
        "cases": [
            {"domain": "elig", "state": "ready", "case": case},
            {"domain": "terr", "state": "ready", "case": {"operations_location": "wholly_within"}},
            {
                "domain": "hvcre",
                "state": "ready",
                "case": {"credit_facility_amount": 425000},
            },
        ],
    }
    calls = []
    fake = SimpleNamespace(
        open_session=lambda database: nullcontext(object()),
        snapshot=lambda *args: scoped,
        _native_witness=lambda *args, **kwargs: calls.append((args, kwargs)),
    )
    monkeypatch.setitem(sys.modules, "verify_rdd_join", fake)
    portfolio._verify_farm_eligibility("database", "app", "request", {"input_digest": "fixture-digest"})
    assert len(calls) == 1 and calls[0][1] == {"march_fixture": True}
    case["eligibility_basis"] = "farmer"
    with pytest.raises(ValueError, match="inferred"):
        portfolio._verify_farm_eligibility("database", "app", "request", {"input_digest": "fixture-digest"})
    del case["eligibility_basis"]
    case["produces_agricultural_products"] = False
    with pytest.raises(ValueError, match="recorded eligibility facts"):
        portfolio._verify_farm_eligibility("database", "app", "request", {"input_digest": "fixture-digest"})


def test_farm_input_evidence_cannot_satisfy_cross_reader_parity():
    rows = [{"domain": key, "state": "review_required", "comparison": "not_run"} for key in DOMAINS]
    report = {"rows": rows, "native_checks": {"booked_farm elig": "recorded borrower evidence"}}
    with pytest.raises(ValueError, match="lacks a proven like-for-like comparison"):
        portfolio.require_full_acceptance(report)


def test_decision_results_order_and_reject_failure(monkeypatch):
    from types import SimpleNamespace

    import verify_rdd_decisions as decisions
    from verify_rdd_decisions import WITNESSES, run_witnesses

    monkeypatch.setattr(
        decisions,
        "_run_witness",
        lambda script, timeout: (0, "1 passed in 0.1s" if script.startswith("tests/") else "{}"),
    )
    monkeypatch.setattr(decisions, "_validate_output", lambda kind, stdout: None)
    rows = portfolio._decision_results(run_witnesses())
    assert [row["decision"] for row in rows] == list(portfolio.DECISIONS)
    assert all(row["status"] == "verified" and row["hold"] and row["witness"] for row in rows)
    assert len(rows) == len(WITNESSES) == 25
    monkeypatch.setattr(portfolio.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0))
    monkeypatch.setenv("RDD_REVIEW_PYTHON", "python")
    monkeypatch.setenv("RDD_REVIEW_ROOT", ".")
    report = {
        "rows": [{"domain": d, "state": "satisfied", "comparison": "match"} for d in DOMAINS],
        "native_checks": {},
        "decision_results": rows,
    }
    portfolio.require_full_acceptance(report)
    rows[0]["status"] = "failed"
    with pytest.raises(ValueError, match="D01 through D25"):
        portfolio.require_full_acceptance(report)


def test_decision_runner_rejects_skips(monkeypatch):
    import verify_rdd_decisions as decisions

    monkeypatch.setattr(decisions, "_run_witness", lambda script, timeout: (0, "1 passed, 1 skipped in 0.1s"))
    result = decisions.run_witnesses(only=["D02"])
    assert result[0]["state"] == "failed"
    assert result[0]["reason"] == "unexpected_output"
