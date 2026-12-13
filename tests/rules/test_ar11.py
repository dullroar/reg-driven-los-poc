"""AR-11 scope of financing and credit posture. Each test changes one thing in the usual context."""

from datetime import date
from decimal import Decimal

import pytest

import los.rules  # noqa: F401
from los.rules.base import Result, RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-11")

APP = "APP1"

USUAL_ALLOCATIONS = (
    ("agricultural", "operating_inputs", "80000.00"),
    ("personal_family_household", "family_living", "20000.00"),
)
USUAL_STATEMENTS = ((date(2026, 12, 31), (("60000.00", True), ("40000.00", False))),)


def context(
    *,
    eligibility="farmer_rancher_aquatic",
    attestation="Y",
    posture="full_time",
    allocations=USUAL_ALLOCATIONS,
    statements=USUAL_STATEMENTS,
    requested_amount="100000.00",
    rural_home_loans_outstanding="149000000.00",
    processing_throughput=None,
):
    """One application APP1 with one credit request CR1 and one principal applicant P1.

    allocations: (purpose class, use of proceeds, amount) for PA1, PA2, ...
    statements:  (period end, ((amount, agricultural), ...)) for FS1, FS2, ...
    """
    application = {"notice_recipient_party_id": "P1"}
    if attestation is not None:
        application["speculation_attestation"] = attestation
    party = {} if posture is None else {"farming_posture": posture}
    facts = {
        ("application", APP): application,
        ("application_party", "AP1"): {"role": "applicant"},
        ("party", "P1"): party,
        ("credit_request", "CR1"): {"requested_amount": Decimal(requested_amount)},
    }
    children = {
        ("application", APP, "application_party"): ["AP1"],
        ("application", APP, "credit_request"): ["CR1"],
    }
    parents = {
        ("credit_request", "CR1", "application"): APP,
        ("application_party", "AP1", "application"): APP,
        ("application_party", "AP1", "party"): "P1",
    }

    allocation_ids = []
    for number, (purpose_class, use, amount) in enumerate(allocations, start=1):
        allocation_id = f"PA{number}"
        allocation_ids.append(allocation_id)
        facts[("purpose_allocation", allocation_id)] = {
            "purpose_class": purpose_class,
            "use_of_proceeds": use,
            "amount": Decimal(amount),
        }
        if use == "processing_marketing" and processing_throughput is not None:
            facts[("purpose_allocation", allocation_id)]["borrower_regularly_produces_throughput"] = (
                processing_throughput
            )
        parents[("purpose_allocation", allocation_id, "credit_request")] = "CR1"
    children[("credit_request", "CR1", "purpose_allocation")] = allocation_ids

    statement_ids = []
    for number, (period_end, lines) in enumerate(statements, start=1):
        statement_id = f"FS{number}"
        statement_ids.append(statement_id)
        facts[("financial_statement", statement_id)] = {"period_end": period_end}
        parents[("financial_statement", statement_id, "party")] = "P1"
        line_ids = []
        for line_number, (amount, agricultural) in enumerate(lines, start=1):
            line_id = f"IL{number}{line_number}"
            line_ids.append(line_id)
            facts[("income_line", line_id)] = {"amount": Decimal(amount), "agricultural": agricultural}
            parents[("income_line", line_id, "financial_statement")] = statement_id
        children[("financial_statement", statement_id, "income_line")] = line_ids
    children[("party", "P1", "financial_statement")] = statement_ids

    outcomes = {}
    if eligibility is not None:
        outcomes[("AR-10", APP)] = Result(eligibility, details={"party_id": "P1"})

    return RuleContext.for_test(
        facts=facts,
        children=children,
        parents=parents,
        params={
            "rural_home_portfolio_cap_pct": Decimal("15"),
            "outstanding_loans_prior_fye": Decimal("1000000000.00"),
            "rural_home_loans_outstanding": Decimal(rural_home_loans_outstanding),
        },
        outcomes=outcomes,
    )


def run(ctx):
    return evaluate("AR-11", ctx, APP)


# (1) Each posture and its permitted purposes.


@pytest.mark.parametrize(
    ("posture", "permitted", "outside"),
    [
        ("full_time", ["all_creditworthy_needs"], []),
        ("part_time", ["agricultural", "family", "mortgage"], []),
        ("essentially_other_than_farming", ["agricultural"], ["PA2"]),
    ],
)
def test_each_posture_gives_its_permitted_purposes(posture, permitted, outside):
    result = run(context(posture=posture))
    assert result.outcome == posture
    assert sorted(result.details["permitted_purposes"]) == permitted
    assert sorted(result.details["purpose_allocation_ids_outside_scope"]) == outside


def test_the_details_have_exactly_the_fixed_keys():
    result = run(context())
    assert set(result.details) == {
        "permitted_purposes",
        "purpose_allocation_ids_outside_scope",
        "agricultural_income_share",
        "rural_home_cap_used_pct",
    }


# (2) The speculation attestation.


def test_attestation_n_is_prohibited_speculation():
    assert run(context(attestation="N")).outcome == "prohibited_speculation"


def test_attestation_n_is_prohibited_also_without_a_posture():
    assert run(context(attestation="N", posture=None)).outcome == "prohibited_speculation"


def test_attestation_absent_is_indeterminate():
    result = run(context(attestation=None))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("application:APP1:speculation_attestation",)


def test_attestation_unknown_is_indeterminate():
    assert run(context(attestation="Unknown")).outcome == "indeterminate"


# (3) Allocations outside the scope.

MIXED_ALLOCATIONS = (
    ("agricultural", "operating_inputs", "50000.00"),
    ("business_commercial", "working_capital", "30000.00"),
    ("personal_family_household", "purchase_dwelling", "20000.00"),
)


def test_a_part_time_farmer_with_a_business_allocation_has_it_outside_the_scope():
    result = run(context(posture="part_time", allocations=MIXED_ALLOCATIONS))
    assert result.outcome == "part_time"
    assert sorted(result.details["purpose_allocation_ids_outside_scope"]) == ["PA2"]


def test_essentially_other_than_farming_has_each_non_agricultural_allocation_outside():
    result = run(context(posture="essentially_other_than_farming", allocations=MIXED_ALLOCATIONS))
    assert result.outcome == "essentially_other_than_farming"
    assert sorted(result.details["purpose_allocation_ids_outside_scope"]) == ["PA2", "PA3"]


def test_a_full_time_farmer_has_no_allocation_outside_the_scope():
    result = run(context(posture="full_time", allocations=MIXED_ALLOCATIONS))
    assert result.outcome == "full_time"
    assert result.details["purpose_allocation_ids_outside_scope"] == []


# (4) Eligibility classes that this rule does not classify.


@pytest.mark.parametrize("eligibility", ["processing_marketing", "farm_related_service", "ineligible"])
def test_other_eligibility_classes_are_not_applicable(eligibility):
    assert run(context(eligibility=eligibility)).outcome == "not_applicable"


def test_an_undecided_eligibility_class_is_indeterminate():
    assert run(context(eligibility="indeterminate")).outcome == "indeterminate"


def test_an_absent_eligibility_result_is_indeterminate():
    assert run(context(eligibility=None)).outcome == "indeterminate"


# (5) The rural home portfolio cap: 149,000,000.00 outstanding; the cap is 15 percent of 1,000,000,000.00.


@pytest.mark.parametrize(
    ("loan_amount", "outcome"),
    [
        ("500000.00", "not_applicable"),
        ("1000000.00", "not_applicable"),
        ("1000000.01", "portfolio_cap_exceeded"),
    ],
)
def test_rural_home_against_the_portfolio_cap(loan_amount, outcome):
    result = run(context(eligibility="rural_home", requested_amount=loan_amount))
    assert result.outcome == outcome
    assert Decimal(result.details["rural_home_cap_used_pct"]) > 0


def test_rural_home_over_the_cap_from_the_outstanding_amount_alone():
    result = run(context(eligibility="rural_home", rural_home_loans_outstanding="150000000.01"))
    assert result.outcome == "portfolio_cap_exceeded"


# (6) The agricultural income share.


def test_income_share_from_two_lines():
    result = run(context())
    assert Decimal(result.details["agricultural_income_share"]) == Decimal("0.6")


def test_income_share_uses_the_newest_statement():
    statements = (
        (date(2025, 12, 31), (("60000.00", True), ("40000.00", False))),
        (date(2026, 12, 31), (("30000.00", True), ("70000.00", False))),
    )
    result = run(context(statements=statements))
    assert Decimal(result.details["agricultural_income_share"]) == Decimal("0.3")


def test_income_share_is_empty_without_a_statement():
    result = run(context(statements=()))
    assert result.outcome == "full_time"
    assert not result.details["agricultural_income_share"]


def test_income_share_does_not_change_the_recorded_posture():
    statements = ((date(2026, 12, 31), (("1000.00", True), ("99000.00", False))),)
    assert run(context(posture="full_time", statements=statements)).outcome == "full_time"


# A missing required fact.


def test_a_missing_posture_is_indeterminate_and_names_the_fact():
    result = run(context(posture=None))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("party:P1:farming_posture",)


@pytest.mark.parametrize("evidence", [None, "Unknown"])
def test_processing_financing_for_a_farmer_needs_borrower_throughput_evidence(evidence):
    ctx = context(allocations=(("agricultural", "processing_marketing", "100000.00"),), processing_throughput=evidence)
    result = run(ctx)
    assert result.outcome == "indeterminate"
    assert "purpose_allocation:PA1:borrower_regularly_produces_throughput" in result.missing_facts


def test_processing_financing_records_failed_and_supported_throughput():
    allocation = (("agricultural", "processing_marketing", "100000.00"),)
    failed = run(context(allocations=allocation, processing_throughput="N"))
    assert failed.outcome == "full_time"
    assert failed.details["purpose_allocation_ids_outside_scope"] == ["PA1"]
    supported = run(context(allocations=allocation, processing_throughput="Y"))
    assert supported.outcome == "full_time"
    assert supported.details["purpose_allocation_ids_outside_scope"] == []
