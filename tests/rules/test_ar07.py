"""AR-07 Regulation B appraisal copies and monitoring information.

Appraisal copies (12 CFR 1002.14(a)(1)): a first lien on a Regulation B dwelling. The purpose does not matter.
Monitoring information (12 CFR 1002.13(a)(1)): more than half of the proceeds buy or refinance a Regulation B
dwelling that secures the credit and that is the principal residence of the applicant.
"""

from decimal import Decimal

import pytest

import los.rules  # noqa: F401
from los.rules.base import Result, RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-07")

DETAIL_KEYS = {"appraisal_copies_required", "monitoring_information_required", "first_lien_dwelling_collateral_ids"}

# AR-07 reads only the flags of AR-02, so the summary outcome of AR-02 is a neutral text here.
AR02_EVALUATED = "evaluated"


def collateral(collateral_id="C1", *, lien_position=1, dwelling=True, occupancy="principal_residence"):
    """One collateral. `None` leaves a fact out. `dwelling` is the AR-02 flag, or the text "indeterminate"."""
    return {
        "collateral_id": collateral_id,
        "lien_position": lien_position,
        "dwelling": dwelling,
        "occupancy": occupancy,
    }


def allocation(use_of_proceeds, amount, property_id="C1"):
    return (use_of_proceeds, Decimal(amount), property_id)


def ar02_result(flag):
    if flag == "indeterminate":
        return Result("indeterminate")
    return Result(
        AR02_EVALUATED,
        details={
            "dwelling_reg_b": flag,
            "dwelling_reg_c": flag,
            "principal_dwelling_reg_z": False,
            "residential_improved_real_estate_flood": flag,
        },
    )


def context(collaterals=None, allocations=None, *, unlinked=()):
    """Credit request CR1 of application APP1.

    Each item of `collaterals` is linked to CR1 by a collateral link (CL1, CL2, ...). Each item of `unlinked`
    exists but does not secure CR1. The default is a first lien on a principal residence that the loan buys.
    """
    if collaterals is None:
        collaterals = [collateral()]
    if allocations is None:
        allocations = [allocation("purchase_dwelling", "250000.00")]

    facts = {}
    children = {}
    parents = {("credit_request", "CR1", "application"): "APP1"}
    outcomes = {}

    link_ids = []
    for number, item in enumerate(collaterals, start=1):
        link_id = f"CL{number}"
        link_ids.append(link_id)
        parents[("collateral_link", link_id, "collateral")] = item["collateral_id"]
        parents[("collateral_link", link_id, "credit_request")] = "CR1"
        facts[("collateral_link", link_id)] = (
            {"lien_position": item["lien_position"]} if item["lien_position"] is not None else {}
        )
    children[("credit_request", "CR1", "collateral_link")] = link_ids

    for item in [*collaterals, *unlinked]:
        collateral_facts = {}
        if item["occupancy"] is not None:
            collateral_facts["occupancy"] = item["occupancy"]
        facts[("collateral", item["collateral_id"])] = collateral_facts
        if item["dwelling"] is not None:
            outcomes[("AR-02", item["collateral_id"])] = ar02_result(item["dwelling"])

    allocation_ids = []
    for number, (use_of_proceeds, amount, property_id) in enumerate(allocations, start=1):
        allocation_id = f"PA{number}"
        allocation_ids.append(allocation_id)
        facts[("purpose_allocation", allocation_id)] = {
            "use_of_proceeds": use_of_proceeds,
            "amount": amount,
            "property_improved_or_acquired": property_id,
        }
    children[("credit_request", "CR1", "purpose_allocation")] = allocation_ids

    return RuleContext.for_test(facts=facts, children=children, parents=parents, outcomes=outcomes)


def run(ctx):
    return evaluate("AR-07", ctx, "CR1")


def test_agricultural_real_estate_loan_with_a_first_lien_on_the_farmhouse_needs_copies_only():
    # The farm includes the farmhouse, so AR-02 finds a Regulation B dwelling. The loan buys farm real estate,
    # not the dwelling as such, so monitoring information is not requested.
    ctx = context([collateral()], [allocation("purchase_real_estate", "800000.00")])
    result = run(ctx)
    assert result.outcome == "applies"
    assert result.details["appraisal_copies_required"] is True
    assert result.details["monitoring_information_required"] is False
    assert result.details["first_lien_dwelling_collateral_ids"] == ["C1"]


def test_a_purchase_of_a_principal_residence_needs_both():
    result = run(context())
    assert result.outcome == "applies"
    assert set(result.details) == DETAIL_KEYS
    assert result.details["appraisal_copies_required"] is True
    assert result.details["monitoring_information_required"] is True
    assert result.details["first_lien_dwelling_collateral_ids"] == ["C1"]


def test_a_second_lien_on_a_dwelling_does_not_need_copies():
    ctx = context([collateral(lien_position=2)], [allocation("improve_dwelling", "40000.00")])
    result = run(ctx)
    assert result.outcome == "does_not_apply"
    assert result.details["appraisal_copies_required"] is False
    assert result.details["monitoring_information_required"] is False
    assert result.details["first_lien_dwelling_collateral_ids"] == []


def test_a_second_lien_purchase_of_a_principal_residence_still_needs_monitoring():
    ctx = context([collateral(lien_position=2)], [allocation("purchase_dwelling", "50000.00")])
    result = run(ctx)
    assert result.outcome == "applies"
    assert result.details["appraisal_copies_required"] is False
    assert result.details["monitoring_information_required"] is True


def test_a_refinance_of_the_principal_dwelling_needs_monitoring():
    ctx = context([collateral()], [allocation("refinance_debt", "150000.00")])
    result = run(ctx)
    assert result.outcome == "applies"
    assert result.details["monitoring_information_required"] is True


def test_a_purchase_of_an_investment_home_does_not_need_monitoring():
    ctx = context([collateral(occupancy="investment")], [allocation("purchase_dwelling", "250000.00")])
    result = run(ctx)
    assert result.outcome == "applies"
    assert result.details["appraisal_copies_required"] is True
    assert result.details["monitoring_information_required"] is False


@pytest.mark.parametrize("occupancy", ["second_residence", "investment", "not_a_dwelling"])
def test_monitoring_needs_a_principal_residence(occupancy):
    ctx = context([collateral(occupancy=occupancy)], [allocation("purchase_dwelling", "250000.00")])
    assert run(ctx).details["monitoring_information_required"] is False


def test_only_equipment_does_not_apply():
    ctx = context(
        [collateral("C2", dwelling=False, occupancy="not_a_dwelling")],
        [allocation("machinery_equipment", "120000.00", "C2")],
    )
    result = run(ctx)
    assert result.outcome == "does_not_apply"
    assert result.details["appraisal_copies_required"] is False
    assert result.details["monitoring_information_required"] is False
    assert result.details["first_lien_dwelling_collateral_ids"] == []


def test_unsecured_credit_does_not_apply():
    ctx = context([], [allocation("operating_inputs", "60000.00")])
    result = run(ctx)
    assert result.outcome == "does_not_apply"
    assert result.details["appraisal_copies_required"] is False
    assert result.details["monitoring_information_required"] is False


@pytest.mark.parametrize(
    ("lien_position", "dwelling", "copies"),
    [(1, True, True), (2, True, False), (1, False, False), (2, False, False)],
)
def test_copies_need_a_first_lien_on_a_dwelling(lien_position, dwelling, copies):
    ctx = context(
        [collateral(lien_position=lien_position, dwelling=dwelling)],
        [allocation("purchase_real_estate", "500000.00")],
    )
    result = run(ctx)
    assert result.details["appraisal_copies_required"] is copies
    assert result.outcome == ("applies" if copies else "does_not_apply")


@pytest.mark.parametrize(
    ("dwelling_amount", "other_amount", "required"),
    [
        ("125000.00", "125000.00", False),
        ("125000.01", "124999.99", True),
        ("124999.99", "125000.01", False),
    ],
)
def test_monitoring_needs_more_than_half_of_the_proceeds(dwelling_amount, other_amount, required):
    ctx = context(
        [collateral()],
        [allocation("purchase_dwelling", dwelling_amount), allocation("family_living", other_amount)],
    )
    assert run(ctx).details["monitoring_information_required"] is required


def test_purchase_and_refinance_rows_add_up_to_a_majority():
    ctx = context(
        [collateral()],
        [
            allocation("purchase_dwelling", "30000.00"),
            allocation("refinance_debt", "30000.00"),
            allocation("family_living", "40000.00"),
        ],
    )
    assert run(ctx).details["monitoring_information_required"] is True


def test_a_dwelling_that_does_not_secure_the_credit_does_not_need_monitoring():
    ctx = context(
        [collateral("C2", dwelling=False, occupancy="not_a_dwelling")],
        [allocation("purchase_dwelling", "250000.00", "C9")],
        unlinked=[collateral("C9")],
    )
    result = run(ctx)
    assert result.outcome == "does_not_apply"
    assert result.details["monitoring_information_required"] is False


def test_the_list_of_first_lien_dwellings_is_sorted():
    ctx = context(
        [collateral("C2"), collateral("C1")],
        [allocation("purchase_real_estate", "900000.00", "C2")],
    )
    result = run(ctx)
    assert result.details["first_lien_dwelling_collateral_ids"] == ["C1", "C2"]


def test_an_indeterminate_dwelling_flag_on_a_first_lien_is_indeterminate():
    ctx = context([collateral(dwelling="indeterminate")], [allocation("purchase_real_estate", "800000.00")])
    assert run(ctx).outcome == "indeterminate"


def test_a_missing_lien_position_is_indeterminate_and_names_the_fact():
    ctx = context([collateral(lien_position=None)], [allocation("purchase_real_estate", "800000.00")])
    result = run(ctx)
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("collateral_link:CL1:lien_position",)


def test_a_missing_occupancy_is_indeterminate_when_monitoring_depends_on_it():
    ctx = context([collateral(lien_position=2, occupancy=None)], [allocation("purchase_dwelling", "250000.00")])
    result = run(ctx)
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("collateral:C1:occupancy",)


def test_the_rule_does_not_read_the_primary_purpose():
    ctx = context()
    run(ctx)
    assert not any(key.startswith("AR-01:") for key in ctx.outcomes_read)
