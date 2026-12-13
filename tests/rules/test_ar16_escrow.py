"""Each flood escrow exception needs its own evidence and policy scope."""

import json
from datetime import date
from decimal import Decimal

import pytest

from los.rules.base import Result, evaluate
from tests.rules.test_ar16 import context, run
from tests.rules.test_ar16_loan_flood import context as loan_context

pytestmark = pytest.mark.spec("AR-16", "164", "DL-29")


def escrow_context(*, request=None, link=None, purpose="consumer", profile=None):
    return context(
        credit_request=request,
        link=link,
        purpose=purpose,
        params={"flood_escrow_lender_profile": json.dumps(profile if profile is not None else {"claim": False})},
    )


def escrow_result(ctx):
    return run(ctx).details


@pytest.mark.parametrize(
    ("request_facts", "link", "purpose", "basis"),
    [
        ({}, {}, "agricultural", "business_agricultural"),
        (
            {},
            {"lien_position": 2, "senior_lien_flood_coverage_adequate": "Y"},
            "consumer",
            "subordinate_senior_coverage",
        ),
        ({"home_equity_line": True}, {}, "consumer", "home_equity_line"),
        ({"term_months": 12}, {}, "consumer", "short_term"),
        (
            {
                "flood_escrow_payment_status": {
                    "days_past_due": 90,
                    "prior_nonperforming": False,
                    "permanently_modified": False,
                    "fully_cured": False,
                }
            },
            {},
            "consumer",
            "nonperforming",
        ),
    ],
)
def test_escrow_exceptions_are_explicit(request_facts, link, purpose, basis):
    result = escrow_result(escrow_context(request=request_facts, link=link, purpose=purpose))
    assert result["escrow_required"] is False
    assert basis in result["escrow_policies"][0]["exception_bases"]


def test_escrow_association_does_not_except_required_borrower_supplement():
    ctx = escrow_context()
    ctx._source._children[("collateral", "C1", "insurance_policy")] = ["GROUP", "BORROWER"]
    ctx._source._facts[("insurance_policy", "GROUP")] = {
        "policy_kind": "nfip",
        "building_coverage": Decimal("150000"),
        "building_allocations": {"S1": "150000"},
        "effective_date": date(2027, 1, 1),
        "expiry_date": date(2028, 1, 1),
        "flood_escrow_association_provider": "Y",
        "flood_escrow_common_expense": "Y",
    }
    ctx._source._facts[("insurance_policy", "BORROWER")] = {
        "building_coverage": Decimal("100000"),
        "building_allocations": {"S1": "100000"},
        "effective_date": date(2027, 1, 1),
        "expiry_date": date(2028, 1, 1),
    }
    result = escrow_result(ctx)
    assert result["escrow_required"] is True
    entries = {item["policy_id"]: item for item in result["escrow_policies"]}
    assert entries["GROUP"]["exception_bases"] == ["association_policy"]
    assert entries["BORROWER"]["escrow_required"] is True


def test_escrow_complete_group_policy_does_not_turn_optional_policy_into_required_coverage():
    ctx = escrow_context()
    ctx._source._children[("collateral", "C1", "insurance_policy")] = ["GROUP", "OPTIONAL"]
    for name, amount in (("GROUP", "250000"), ("OPTIONAL", "100000")):
        ctx._source._facts[("insurance_policy", name)] = {
            "building_coverage": Decimal(amount),
            "building_allocations": {"S1": amount},
            "effective_date": date(2027, 1, 1),
            "expiry_date": date(2028, 1, 1),
        }
    ctx._source._facts[("insurance_policy", "GROUP")].update(
        flood_escrow_association_provider="Y", flood_escrow_common_expense="Y", policy_kind="nfip"
    )
    result = escrow_result(ctx)
    assert result["escrow_required"] is False
    assert [item["policy_id"] for item in result["escrow_policies"]] == ["GROUP"]


def test_escrow_duplicate_active_group_policy_cannot_fill_the_required_shortfall_twice():
    ctx = escrow_context()
    ctx._source._children[("collateral", "C1", "insurance_policy")] = ["GROUP1", "GROUP2", "BORROWER"]
    for name in ("GROUP1", "GROUP2"):
        ctx._source._facts[("insurance_policy", name)] = {
            "carrier": "Example Carrier",
            "policy_number": " 123 ",
            "policy_kind": "nfip",
            "building_coverage": Decimal("150000"),
            "building_allocations": {"S1": "150000"},
            "effective_date": date(2027, 1, 1),
            "expiry_date": date(2028, 1, 1),
            "flood_escrow_association_provider": "Y",
            "flood_escrow_common_expense": "Y",
        }
    ctx._source._facts[("insurance_policy", "GROUP2")]["carrier"] = "example carrier"
    ctx._source._facts[("insurance_policy", "BORROWER")] = {
        "carrier": "Other Carrier",
        "policy_number": "999",
        "building_coverage": Decimal("100000"),
        "building_allocations": {"S1": "100000"},
        "effective_date": date(2027, 1, 1),
        "expiry_date": date(2028, 1, 1),
    }
    result = run(ctx)
    assert result.outcome == "indeterminate"
    assert result.details["escrow_required"] == "Unknown"


def test_escrow_unproved_association_claim_needs_review():
    ctx = context(
        collateral={"association_paid_flood_policy": True}, params={"flood_escrow_lender_profile": '{"claim":false}'}
    )
    assert escrow_result(ctx)["escrow_required"] == "Unknown"


@pytest.mark.parametrize("basis", [None, "mutual_aid"])
def test_escrow_association_private_coverage_needs_supported_acceptance(basis):
    ctx = escrow_context()
    ctx._source._children[("collateral", "C1", "insurance_policy")] = ["GROUP"]
    ctx._source._facts[("insurance_policy", "GROUP")] = {
        "policy_kind": "private",
        "private_policy_basis": basis,
        "building_coverage": Decimal("250000"),
        "building_allocations": {"S1": "250000"},
        "effective_date": date(2027, 1, 1),
        "expiry_date": date(2028, 1, 1),
        "flood_escrow_association_provider": "Y",
        "flood_escrow_common_expense": "Y",
    }
    assert escrow_result(ctx)["escrow_required"] == "Unknown"


def test_escrow_unknown_lender_claim_does_not_turn_off_escrow():
    result = escrow_result(escrow_context(profile={"claim": True}))
    assert result["escrow_required"] == "Unknown"


def test_escrow_small_lender_requires_all_historical_evidence():
    profile = {
        "claim": True,
        "assets_by_year": {"2025": "999999999", "2026": "1100000000"},
        "prior_law_required_escrow": False,
        "prior_consistent_escrow_policy": False,
    }
    result = escrow_result(escrow_context(profile=profile))
    assert result["escrow_required"] is False
    assert "small_lender" in result["escrow_policies"][0]["exception_bases"]


@pytest.mark.parametrize("other", [None, "Unknown"])
def test_escrow_one_proved_low_asset_year_suffices(other):
    assets = {"2025": "999999999"}
    if other is not None:
        assets["2026"] = other
    profile = {
        "claim": True,
        "assets_by_year": assets,
        "prior_law_required_escrow": False,
        "prior_consistent_escrow_policy": False,
    }
    assert escrow_result(escrow_context(profile=profile))["escrow_required"] is False


def test_escrow_no_proved_low_asset_year_needs_both_years():
    profile = {
        "claim": True,
        "assets_by_year": {"2025": "1000000000"},
        "prior_law_required_escrow": False,
        "prior_consistent_escrow_policy": False,
    }
    assert escrow_result(escrow_context(profile=profile))["escrow_required"] == "Unknown"


@pytest.mark.parametrize(("day", "expected"), [(date(2027, 6, 30), False), (date(2027, 7, 1), True)])
def test_escrow_small_lender_changed_status_july_boundary(day, expected):
    profile = {
        "claim": True,
        "assets_by_year": {"2024": "900000000", "2025": "1000000000", "2026": "1000000000"},
        "prior_law_required_escrow": False,
        "prior_consistent_escrow_policy": False,
    }
    ctx = escrow_context(request={"flood_escrow_transaction_date": day}, profile=profile)
    assert escrow_result(ctx)["escrow_required"] is expected


def test_escrow_small_lender_lacks_prior_qualification_needs_review():
    profile = {
        "claim": True,
        "assets_by_year": {"2025": "1000000000", "2026": "1000000000"},
        "prior_law_required_escrow": False,
        "prior_consistent_escrow_policy": False,
    }
    result = escrow_result(
        escrow_context(request={"flood_escrow_transaction_date": date(2027, 6, 30)}, profile=profile)
    )
    assert result["escrow_required"] == "Unknown"


def test_escrow_cured_nonperforming_credit_is_not_exempt():
    status = {"days_past_due": 0, "prior_nonperforming": True, "permanently_modified": False, "fully_cured": True}
    assert escrow_result(escrow_context(request={"flood_escrow_payment_status": status}))["escrow_required"] is True


def test_escrow_schedule_can_cover_a_building_on_another_link():
    ctx = loan_context()
    ctx._source._params["flood_escrow_lender_profile"] = '{"claim":false}'
    for collateral in ("C1", "C2", "C3"):
        ctx._source._outcomes[("AR-02", collateral)] = Result(
            "flags_set", details={"residential_improved_real_estate_flood": True}
        )
    ctx._source._children[("collateral", "C1", "insurance_policy")] = ["GROUP"]
    ctx._source._facts[("insurance_policy", "GROUP")] = {
        "policy_kind": "nfip",
        "building_coverage": Decimal("150000"),
        "building_allocations": {"S1": "50000", "S2": "50000", "S3": "50000"},
        "effective_date": date(2027, 1, 1),
        "expiry_date": date(2028, 1, 1),
        "flood_escrow_association_provider": "Y",
        "flood_escrow_common_expense": "Y",
    }
    result = evaluate("AR-16", ctx, "L2")
    assert result.details["escrow_required"] is False
    assert result.details["escrow_policies"][0]["policy_id"] == "GROUP"


def test_escrow_incomplete_group_schedule_does_not_erase_needed_supplement():
    ctx = loan_context()
    ctx._source._params["flood_escrow_lender_profile"] = '{"claim":false}'
    for collateral in ("C1", "C2", "C3"):
        ctx._source._outcomes[("AR-02", collateral)] = Result(
            "flags_set", details={"residential_improved_real_estate_flood": True}
        )
    ctx._source._children[("collateral", "C1", "insurance_policy")] = ["GROUP"]
    ctx._source._facts[("insurance_policy", "GROUP")] = {
        "policy_kind": "nfip",
        "building_coverage": Decimal("100000"),
        "building_allocations": {"S1": "40000", "S2": "30000", "S3": "30000"},
        "effective_date": date(2027, 1, 1),
        "expiry_date": date(2028, 1, 1),
        "flood_escrow_association_provider": "Y",
        "flood_escrow_common_expense": "Y",
    }
    result = evaluate("AR-16", ctx, "L1")
    assert result.details["escrow_required"] == "Unknown"
    assert any(item["policy_id"] is None for item in result.details["escrow_policies"])


def test_escrow_mixed_residential_and_commercial_collateral_needs_review():
    ctx = loan_context()
    ctx._source._params["flood_escrow_lender_profile"] = '{"claim":false}'
    ctx._source._outcomes[("AR-02", "C1")] = Result(
        "flags_set", details={"residential_improved_real_estate_flood": True}
    )
    result = evaluate("AR-16", ctx, "L2")
    assert result.details["escrow_required"] == "Unknown"
    residential = evaluate("AR-16", ctx, "L1")
    assert residential.outcome == "indeterminate"
    assert residential.details["escrow_required"] is True


def test_escrow_non_sfha_dwelling_still_makes_mixed_security_need_review():
    ctx = loan_context()
    ctx._source._params["flood_escrow_lender_profile"] = '{"claim":false}'
    ctx._source._outcomes[("AR-02", "C1")] = Result(
        "flags_set", details={"residential_improved_real_estate_flood": True}
    )
    ctx._source._facts[("flood_determination", "F1")]["in_sfha"] = "N"
    result = evaluate("AR-16", ctx, "L2")
    assert result.outcome == "indeterminate"
    assert result.details["escrow_required"] == "Unknown"


def test_escrow_historical_transaction_and_zero_balance_need_review():
    historical = escrow_result(escrow_context(request={"flood_escrow_transaction_date": date(2015, 12, 31)}))
    assert historical["escrow_required"] == "Unknown"
    zero = escrow_result(escrow_context(request={"outstanding_principal_balance": Decimal(0)}))
    assert zero["escrow_required"] == "Unknown"


def test_escrow_senior_coverage_notice_is_not_suppressed_when_exception_may_end():
    result = escrow_result(escrow_context(link={"lien_position": 2, "senior_lien_flood_coverage_adequate": "Y"}))
    assert result["escrow_required"] is False
    assert result["escrow_notice_required"] is True
    assert result["escrow_notice_conditional"] is True


@pytest.mark.parametrize(("facts", "purpose"), [({}, "agricultural"), ({"term_months": 12}, "consumer")])
def test_escrow_current_loan_exception_gets_conditional_notice(facts, purpose):
    result = escrow_result(escrow_context(request=facts, purpose=purpose))
    assert result["escrow_required"] is False
    assert result["escrow_notice_required"] is True
    assert result["escrow_notice_conditional"] is True


def test_pledged_contents_cannot_create_an_unproved_borrower_escrow_layer():
    record = {
        "pledged": True,
        "building_id": "S1",
        "nfip_limit": "100000",
        "insurable_value": "100000",
        "reference": "evidence",
    }
    ctx = escrow_context(request={"note_amount": Decimal("200000"), "flood_contents_collateral": record})
    ctx._source._facts[("structure", "S1")]["insurable_value"] = Decimal("150000")
    ctx._source._children[("collateral", "C1", "insurance_policy")] = ["GROUP"]
    ctx._source._facts[("insurance_policy", "GROUP")] = {
        "policy_kind": "nfip",
        "building_coverage": Decimal("150000"),
        "building_allocations": {"S1": "150000"},
        "contents_coverage": Decimal("50000"),
        "flood_contents_building_id": "S1",
        "effective_date": date(2027, 1, 1),
        "expiry_date": date(2028, 1, 1),
        "flood_escrow_association_provider": "Y",
        "flood_escrow_common_expense": "Y",
    }
    result = run(ctx)
    assert result.outcome == "indeterminate"
    assert result.details["escrow_required"] == "Unknown"
