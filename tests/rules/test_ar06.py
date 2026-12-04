"""AR-06 Regulation B notice regime. Each test names the row of the specification table that it proves.

The rows: a consumer purpose gives regime A. Business or agricultural credit with gross revenue of
$1,000,000 or less gives regime B. Business or agricultural credit with revenue over $1,000,000 gives
regime C. FCA 12 CFR 617.7300 adds a written notice with reasons as a floor in all three regimes.
"""

from decimal import Decimal

import pytest

import los.rules  # noqa: F401
from los.rules.base import Result, RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-06")

APP = "APP1"
BREAKPOINT = Decimal("1000000.00")
UNDER = Decimal("500000.00")
OVER = Decimal("2500000.00")


def context(purposes=("agricultural",), revenues=(UNDER,), roles=None, breakpoint=BREAKPOINT):
    """One application APP1.

    Each purpose is the AR-01 outcome of one credit request CR1, CR2, ... (None: no AR-01 result).
    Each revenue belongs to one application party AP1, AP2, ... and its party P1, P2, ... (None: absent).
    Each role is the role of that application party (None: absent). The default role is `applicant`.
    """
    facts = {}
    parents = {}
    outcomes = {}

    request_ids = []
    for number, purpose in enumerate(purposes, start=1):
        request_id = f"CR{number}"
        request_ids.append(request_id)
        parents[("credit_request", request_id, "application")] = APP
        if purpose is not None:
            outcomes[("AR-01", request_id)] = purpose

    if roles is None:
        roles = ["applicant"] * len(revenues)
    link_ids = []
    for number, (role, revenue) in enumerate(zip(roles, revenues, strict=True), start=1):
        link_id = f"AP{number}"
        party_id = f"P{number}"
        link_ids.append(link_id)
        facts[("application_party", link_id)] = {"role": role} if role is not None else {}
        facts[("party", party_id)] = {"gross_revenue_prior_fy": revenue} if revenue is not None else {}
        parents[("application_party", link_id, "party")] = party_id
        parents[("application_party", link_id, "application")] = APP

    params = {"reg_b_business_revenue_breakpoint": breakpoint} if breakpoint is not None else {}
    return RuleContext.for_test(
        facts=facts,
        children={
            ("application", APP, "credit_request"): request_ids,
            ("application", APP, "application_party"): link_ids,
        },
        parents=parents,
        params=params,
        outcomes=outcomes,
    )


def run(ctx):
    return evaluate("AR-06", ctx, APP)


# Row 1: a consumer purpose.


def test_consumer_purpose_is_regime_a():
    result = run(context(purposes=("consumer",)))
    assert result.outcome == "regime_a"
    assert result.details["notice_days"] == 30
    assert result.details["written_notice_with_reasons_floor"] is True
    assert result.details["revenue_tested_party_ids"] == []


def test_consumer_purpose_does_not_need_the_revenue():
    assert run(context(purposes=("consumer",), revenues=(None,))).outcome == "regime_a"


# Rows 2 and 3: business or agricultural credit, split at the revenue breakpoint.


@pytest.mark.parametrize(
    ("revenue", "expected"),
    [
        ("999999.99", "regime_b"),
        ("1000000.00", "regime_b"),
        ("1000000.01", "regime_c"),
    ],
)
def test_agricultural_credit_splits_at_the_revenue_breakpoint(revenue, expected):
    result = run(context(revenues=(Decimal(revenue),)))
    assert result.outcome == expected
    assert result.details["revenue_tested_party_ids"] == ["P1"]


@pytest.mark.parametrize(("revenue", "expected"), [(UNDER, "regime_b"), (OVER, "regime_c")])
def test_business_commercial_credit_uses_the_same_test(revenue, expected):
    assert run(context(purposes=("business_commercial",), revenues=(revenue,))).outcome == expected


def test_regime_b_has_the_30_day_clock():
    result = run(context(revenues=(BREAKPOINT,)))
    assert result.outcome == "regime_b"
    assert result.details["notice_days"] == 30


def test_regime_c_has_no_fixed_day_count():
    result = run(context(revenues=(Decimal("1000000.01"),)))
    assert result.outcome == "regime_c"
    assert result.details["notice_days"] is None


@pytest.mark.parametrize(
    ("purposes", "revenues"),
    [(("consumer",), (UNDER,)), (("agricultural",), (UNDER,)), (("agricultural",), (OVER,))],
)
def test_the_fca_written_notice_floor_holds_in_each_regime(purposes, revenues):
    result = run(context(purposes=purposes, revenues=revenues))
    assert result.details["written_notice_with_reasons_floor"] is True
    assert any("617.7300" in cite for cite in result.cites)


# Several borrowers.


def test_two_borrowers_one_over_and_one_under_is_regime_b():
    result = run(context(revenues=(OVER, UNDER), roles=["applicant", "co_applicant"]))
    assert result.outcome == "regime_b"
    assert result.details["revenue_tested_party_ids"] == ["P1", "P2"]


def test_two_borrowers_both_over_is_regime_c():
    result = run(context(revenues=(OVER, Decimal("1000000.01")), roles=["borrower", "co_borrower"]))
    assert result.outcome == "regime_c"
    assert result.details["revenue_tested_party_ids"] == ["P1", "P2"]


def test_a_guarantor_is_not_a_borrower_and_its_revenue_is_not_tested():
    result = run(context(revenues=(OVER, UNDER), roles=["applicant", "guarantor"]))
    assert result.outcome == "regime_c"
    assert result.details["revenue_tested_party_ids"] == ["P1"]


# Several credit requests.


@pytest.mark.parametrize("purposes", [("consumer", "agricultural"), ("agricultural", "consumer")])
def test_mixed_consumer_and_agricultural_requests_is_regime_a(purposes):
    assert run(context(purposes=purposes, revenues=(OVER,))).outcome == "regime_a"


@pytest.mark.parametrize("purposes", [("consumer", None), (None, "consumer")])
def test_consumer_request_governs_with_an_undecided_request(purposes):
    ctx = context(purposes=purposes, revenues=(None,))
    assert run(ctx).outcome == "regime_a"
    assert not ctx.params_read


@pytest.mark.parametrize("revenues", [(None, UNDER), (UNDER, None)])
def test_one_known_revenue_below_breakpoint_gives_regime_b(revenues):
    assert run(context(revenues=revenues)).outcome == "regime_b"


def test_two_agricultural_requests_use_the_revenue_test():
    assert run(context(purposes=("agricultural", "business_commercial"), revenues=(OVER,))).outcome == "regime_c"


# Missing facts give indeterminate.


def test_revenue_absent_is_indeterminate():
    assert run(context(revenues=(None,))).outcome == "indeterminate"


def test_a_missing_revenue_is_named_in_missing_facts():
    result = run(context(revenues=(None,)))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("party:P1:gross_revenue_prior_fy",)


def test_a_missing_role_is_named_in_missing_facts():
    result = run(context(roles=[None]))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("application_party:AP1:role",)


def test_a_missing_breakpoint_parameter_is_indeterminate():
    result = run(context(breakpoint=None))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("parameter:reg_b_business_revenue_breakpoint:value",)


def test_no_credit_request_is_indeterminate():
    assert run(context(purposes=())).outcome == "indeterminate"


@pytest.mark.parametrize("purpose", ["indeterminate", None])
def test_an_undecided_primary_purpose_is_indeterminate(purpose):
    assert run(context(purposes=(purpose,))).outcome == "indeterminate"


def test_an_undecided_primary_purpose_on_one_of_two_business_requests_is_indeterminate():
    ctx = context(purposes=("agricultural", "indeterminate"), revenues=(OVER,))
    assert run(ctx).outcome == "indeterminate"


def test_an_ar01_result_with_details_is_read_by_its_outcome():
    ctx = context(revenues=(OVER,))
    ctx = RuleContext.for_test(
        facts={("application_party", "AP1"): {"role": "applicant"}, ("party", "P1"): {"gross_revenue_prior_fy": OVER}},
        children={
            ("application", APP, "credit_request"): ["CR1"],
            ("application", APP, "application_party"): ["AP1"],
        },
        parents={("credit_request", "CR1", "application"): APP, ("application_party", "AP1", "party"): "P1"},
        params={"reg_b_business_revenue_breakpoint": BREAKPOINT},
        outcomes={("AR-01", "CR1"): Result("agricultural", details={"method": "majority"})},
    )
    assert run(ctx).outcome == "regime_c"
