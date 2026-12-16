"""Synthetic AR-15 boundaries through real application and fact operations."""

from decimal import Decimal

import pytest

from tests.api.test_relationships import borrower, credit_request, determination, new_application, ok


@pytest.mark.parametrize(
    ("total", "legal", "hold"),
    [
        ("20000000.00", "within_limit", False),
        ("20000000.01", "within_limit", True),
        ("30000000.00", "within_limit", True),
        ("30000000.01", "over_limit", True),
    ],
)
def test_recorded_exposure_and_commitment_have_separate_exact_boundaries(api, total, legal, hold):
    app = new_application(api)
    exposure = Decimal(total) - Decimal("1000000.00")
    party = borrower(
        api, app, {"party_kind": "individual", "legal_name": "Synthetic borrower", "existing_exposure": str(exposure)}
    )
    request = credit_request(api, app, "1000000.00")
    borrower_facts = ok(api.get(f"/entities/party/{party}/facts", "u-officer"))["facts"]
    request_facts = ok(api.get(f"/entities/credit_request/{request}/facts", "u-officer"))["facts"]
    result = determination(api, app, "AR-15")
    assert Decimal(borrower_facts["existing_exposure"]["value"]) == exposure
    assert Decimal(request_facts["requested_amount"]["value"]) == Decimal("1000000.00")
    assert Decimal(result["details"]["borrower_total"]) == Decimal(total)
    assert Decimal(result["details"]["limit"]) == Decimal("30000000.00")
    assert result["outcome"] == legal
    assert result["details"]["over_internal_hold_limit"] is hold
    assert f"party:{party}:existing_exposure" in result["facts_read"]
    assert f"credit_request:{request}:requested_amount" in result["facts_read"]


@pytest.mark.parametrize(
    ("total", "native_outcome"),
    [
        ("20000000.00", "satisfied"),
        ("20000000.01", "satisfied"),
        ("30000000.00", "satisfied"),
        ("30000000.01", "not_satisfied"),
    ],
)
def test_native_synthetic_complete_file_uses_the_recorded_amounts(api, total, native_outcome):
    """Compare arithmetic only; the complete-file facts are explicit fixture assumptions."""
    import json
    import os
    import subprocess
    from pathlib import Path

    root = os.environ.get("RDD_D16_REVIEWER")
    python = os.environ.get("RDD_D16_REVIEWER_PYTHON")
    revision = os.environ.get("RDD_D16_REVIEWER_REVISION")
    if not all((root, python, revision)):
        pytest.skip("D16 native replay requires the pinned local reviewer and interpreter")
    root = Path(root)
    actual = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    assert actual == revision
    assert not subprocess.check_output(["git", "-C", str(root), "status", "--porcelain"], text=True).strip()
    assert (root / "suite.lock.json").read_bytes() == (
        Path(__file__).resolve().parents[2] / "suite.lock.json"
    ).read_bytes()
    app = new_application(api)
    exposure = Decimal(total) - Decimal("1000000.00")
    party = borrower(
        api, app, {"party_kind": "individual", "legal_name": "Synthetic borrower", "existing_exposure": str(exposure)}
    )
    request = credit_request(api, app, "1000000.00")
    facts = ok(api.get(f"/entities/party/{party}/facts", "u-officer"))["facts"]
    request_facts = ok(api.get(f"/entities/credit_request/{request}/facts", "u-officer"))["facts"]
    observed = {"existing": facts["existing_exposure"]["value"], "new": request_facts["requested_amount"]["value"]}
    child = """import json,sys
from decimal import Decimal
from compliance_mcp.llim.rules import evaluate_llim
observed=json.load(sys.stdin)
existing,new=Decimal(observed["existing"]),Decimal(observed["new"])
case={"review_date":"2027-03-01","loan_date":"2027-03-01","lender_kind":"direct_lender_association",
 "transaction_kind":"commitment","borrower_kind":"other","limit_base_amount":Decimal("200000000"),
 "limit_base_as_of_date":"2027-02-28","new_amount":new,"total_in_file":existing+new,
 "borrower_loans":[{"id":"synthetic-aggregate","unpaid_balance":existing,"undisbursed_commitment":0,
 "charged_off_uncollected":0,"in_total":True}],"purchased_interests":[],"related_borrowers":[],
 "exclusion_claims":[],"excess_from_merger_or_acquisition":False}
result=evaluate_llim(case)
print(json.dumps({r["rule_id"]:r["outcome"] for r in result["rule_results"]}))
"""
    result = subprocess.run(
        [python, "-c", child],
        cwd=root,
        input=json.dumps(observed),
        text=True,
        capture_output=True,
        timeout=30,
        check=True,
    )
    outcome = json.loads(result.stdout)
    assert outcome["LLIM-LIMIT"] == native_outcome
    assert outcome["LLIM-TOTAL-INCLUSIONS"] == "satisfied"
