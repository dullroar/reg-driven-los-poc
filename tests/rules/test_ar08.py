"""AR-08 HMDA reportability. Each test names the case of the specification or of the step file that it proves."""

from decimal import Decimal

import pytest

import los.rules  # noqa: F401
from los.rules.base import Result, RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-08")


def dwelling_flags(reg_c: bool) -> Result:
    """A finished AR-02 result for one collateral. Only `dwelling_reg_c` matters to AR-08."""
    return Result(
        "flags_set",
        details={
            "dwelling_reg_b": reg_c,
            "dwelling_reg_c": reg_c,
            "principal_dwelling_reg_z": reg_c,
            "residential_improved_real_estate_flood": reg_c,
        },
    )


def context(
    *,
    purpose="consumer",
    credit_form="closed_end",
    amount="250000.00",
    uses=(("purchase_dwelling", "250000.00"),),
    dwellings=(True,),
    property_uses=None,
    reporter_closed_end="Y",
    reporter_open_end="N",
    **flags,
):
    """One credit request CR1 in application APP1.

    `uses` holds (use of proceeds, amount) for each purpose allocation. `dwellings` holds the
    `dwelling_reg_c` flag of each linked collateral; None means that AR-02 has no result for it.
    Other keyword arguments are more facts of the credit request (for example `temporary_financing=True`).
    """
    request = {} if amount is None else {"requested_amount": Decimal(amount)}
    if credit_form is not None:
        request["credit_form"] = credit_form
    request.update(flags)
    facts = {("credit_request", "CR1"): request}

    allocation_ids = []
    for number, (use, use_amount) in enumerate(uses, start=1):
        allocation_id = f"PA{number}"
        allocation_ids.append(allocation_id)
        facts[("purpose_allocation", allocation_id)] = {
            "use_of_proceeds": use,
            "amount": Decimal(use_amount),
            "property_improved_or_acquired": "C1",
        }

    parents = {("credit_request", "CR1", "application"): "APP1"}
    outcomes = {}
    if purpose is not None:
        outcomes[("AR-01", "CR1")] = purpose
    link_ids = []
    for number, reg_c in enumerate(dwellings, start=1):
        link_id, collateral_id = f"CL{number}", f"C{number}"
        link_ids.append(link_id)
        facts[("collateral_link", link_id)] = {"lien_position": 1}
        parents[("collateral_link", link_id, "collateral")] = collateral_id
        parents[("collateral_link", link_id, "credit_request")] = "CR1"
        use = "N" if property_uses is None else property_uses[number - 1]
        if use is not None:
            facts[("collateral", collateral_id)] = {
                "hmda_primary_agricultural_use": use,
                "occupancy": "principal_residence",
            }
        if reg_c is not None:
            outcomes[("AR-02", collateral_id)] = dwelling_flags(reg_c)

    return RuleContext.for_test(
        facts=facts,
        children={
            ("credit_request", "CR1", "purpose_allocation"): allocation_ids,
            ("credit_request", "CR1", "collateral_link"): link_ids,
        },
        parents=parents,
        params={
            "hmda_reporter_closed_end": reporter_closed_end,
            "hmda_reporter_open_end": reporter_open_end,
            "hmda_minimum_amount": Decimal("500.00"),
        },
        outcomes=outcomes,
    )


def run(**overrides):
    return evaluate("AR-08", context(**overrides), "CR1")


# (1) The plain case.


def test_a_consumer_home_purchase_by_a_reporter_is_reportable():
    result = run()
    assert result.outcome == "reportable"
    assert result.details["collect_demographics"] is True
    assert result.details["hmda_business_purpose_flag"] is False
    assert result.details["hmda_purpose"] == "home_purchase"
    assert not result.details["exclusion_reason"]


# (2) The institution test (OI-01).


def test_the_same_loan_is_not_reportable_when_the_institution_is_not_a_reporter():
    result = run(reporter_closed_end="N")
    assert result.outcome == "institution_not_a_reporter"
    assert result.details.get("collect_demographics", False) is False


def test_an_unknown_reporter_status_is_indeterminate():
    assert run(reporter_closed_end="Unknown").outcome == "indeterminate"


# (3) Agricultural purpose, 12 CFR 1003.3(c)(9).


def test_an_agricultural_loan_on_a_farm_with_a_farmhouse_is_excluded():
    result = run(purpose="agricultural", uses=(("purchase_real_estate", "250000.00"),))
    assert result.outcome == "excluded"
    assert result.details["exclusion_reason"] == "agricultural_purpose"
    assert result.details["collect_demographics"] is False


# (4) Business purpose, 12 CFR 1003.3(c)(10).


@pytest.mark.parametrize(
    ("use", "hmda_purpose"),
    [
        ("purchase_dwelling", "home_purchase"),
        ("construct_dwelling", "home_purchase"),
        ("improve_dwelling", "home_improvement"),
        ("refinance_debt", "refinancing"),
    ],
)
def test_a_business_purpose_home_loan_is_reportable_with_the_business_flag(use, hmda_purpose):
    result = run(purpose="business_commercial", uses=((use, "250000.00"),))
    assert result.outcome == "reportable"
    assert result.details["hmda_business_purpose_flag"] is True
    assert result.details["hmda_purpose"] == hmda_purpose
    assert result.details["collect_demographics"] is True


def test_a_business_purpose_loan_for_working_capital_on_a_dwelling_is_excluded():
    result = run(purpose="business_commercial", uses=(("working_capital", "250000.00"),))
    assert result.outcome == "excluded"
    assert result.details["exclusion_reason"] == "business_purpose_not_home_related"
    assert result.details["hmda_business_purpose_flag"] is True
    assert result.details["collect_demographics"] is False


# (5) Minimum amount, 12 CFR 1003.3(c)(7).


@pytest.mark.parametrize(
    ("amount", "outcome"),
    [("499.99", "excluded"), ("500.00", "reportable"), ("500.01", "reportable")],
)
def test_the_minimum_amount_on_both_sides(amount, outcome):
    result = run(amount=amount, uses=(("purchase_dwelling", amount),))
    assert result.outcome == outcome
    if outcome == "excluded":
        assert result.details["exclusion_reason"] == "under_minimum_amount"


# (6) Temporary financing, 12 CFR 1003.3(c)(3).


def test_temporary_financing_is_excluded():
    result = run(temporary_financing=True)
    assert result.outcome == "excluded"
    assert result.details["exclusion_reason"] == "temporary_financing"


def test_temporary_financing_that_is_false_does_not_exclude():
    assert run(temporary_financing=False).outcome == "reportable"


# (7) Not secured by a dwelling (covers unimproved land).


def test_a_loan_with_no_dwelling_collateral_is_excluded():
    result = run(dwellings=(False,))
    assert result.outcome == "excluded"
    assert result.details["exclusion_reason"] == "not_dwelling_secured"


def test_a_loan_with_no_collateral_is_excluded():
    result = run(dwellings=())
    assert result.outcome == "excluded"
    assert result.details["exclusion_reason"] == "not_dwelling_secured"


def test_one_dwelling_among_several_collaterals_is_enough():
    assert run(dwellings=(False, True)).outcome == "reportable"


# (8) The reporter parameter follows the credit form.


def test_an_open_end_line_is_not_reportable_when_only_the_closed_end_parameter_is_y():
    result = run(credit_form="open_end", reporter_closed_end="Y", reporter_open_end="N")
    assert result.outcome == "institution_not_a_reporter"


def test_an_open_end_line_is_reportable_when_the_open_end_parameter_is_y():
    result = run(credit_form="open_end", reporter_closed_end="N", reporter_open_end="Y")
    assert result.outcome == "reportable"


# Fiduciary capacity, 12 CFR 1003.3(c)(2).


def test_a_loan_made_in_a_fiduciary_capacity_is_excluded():
    result = run(fiduciary_capacity=True)
    assert result.outcome == "excluded"
    assert result.details["exclusion_reason"] == "fiduciary_capacity"


# The order of the exclusions.


def test_no_dwelling_comes_before_temporary_financing():
    result = run(dwellings=(False,), temporary_financing=True)
    assert result.details["exclusion_reason"] == "not_dwelling_secured"


def test_temporary_financing_comes_before_the_minimum_amount():
    result = run(amount="100.00", uses=(("purchase_dwelling", "100.00"),), temporary_financing=True)
    assert result.details["exclusion_reason"] == "temporary_financing"


def test_the_minimum_amount_comes_before_the_agricultural_purpose():
    result = run(purpose="agricultural", amount="100.00", uses=(("purchase_real_estate", "100.00"),))
    assert result.details["exclusion_reason"] == "under_minimum_amount"


def test_the_agricultural_purpose_comes_before_the_fiduciary_capacity():
    result = run(purpose="agricultural", fiduciary_capacity=True)
    assert result.details["exclusion_reason"] == "agricultural_purpose"


def test_the_business_purpose_comes_before_the_fiduciary_capacity():
    result = run(purpose="business_commercial", uses=(("working_capital", "250000.00"),), fiduciary_capacity=True)
    assert result.details["exclusion_reason"] == "business_purpose_not_home_related"


# The HMDA purpose.


@pytest.mark.parametrize(
    ("use", "hmda_purpose"),
    [
        ("purchase_dwelling", "home_purchase"),
        ("construct_dwelling", "home_purchase"),
        ("improve_dwelling", "home_improvement"),
        ("refinance_debt", "refinancing"),
        ("family_living", "other"),
    ],
)
def test_the_hmda_purpose_of_a_consumer_loan(use, hmda_purpose):
    result = run(uses=((use, "250000.00"),))
    assert result.outcome == "reportable"
    assert result.details["hmda_purpose"] == hmda_purpose


def test_the_hmda_purpose_follows_the_largest_use_of_proceeds():
    result = run(uses=(("improve_dwelling", "75000.00"), ("refinance_debt", "175000.00")))
    assert result.details["hmda_purpose"] == "refinancing"


# Missing facts and undecided earlier rules (DT-1).


def test_a_missing_credit_form_is_indeterminate_and_names_the_fact():
    result = run(credit_form=None)
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("credit_request:CR1:credit_form",)


def test_an_undecided_primary_purpose_on_a_dwelling_loan_is_indeterminate():
    assert run(purpose=None).outcome == "indeterminate"


def test_an_undecided_primary_purpose_does_not_matter_when_no_dwelling_secures_the_loan():
    result = run(purpose=None, dwellings=(False,))
    assert result.outcome == "excluded"
    assert result.details["exclusion_reason"] == "not_dwelling_secured"


def test_an_undecided_dwelling_flag_is_indeterminate():
    assert run(dwellings=(None,)).outcome == "indeterminate"


@pytest.mark.parametrize(
    ("dwellings", "uses", "expected"),
    [
        ((True,), ("Y",), "excluded"),
        ((True,), ("N",), "reportable"),
        ((True,), ("Unknown",), "indeterminate"),
        ((True, True), ("N", "Y"), "excluded"),
        ((True, True), ("Y", "N"), "excluded"),
        ((True, True), ("N", "Unknown"), "indeterminate"),
        ((True, True), ("Unknown", "N"), "indeterminate"),
        ((True, None), ("Y", "Unknown"), "excluded"),
        ((None, True), ("Unknown", "Y"), "excluded"),
        ((False, True), ("Y", "N"), "reportable"),
        ((True, False), ("N", "Y"), "reportable"),
        ((None,), ("Y",), "indeterminate"),
    ],
)
def test_agricultural_property_uses_each_securing_dwelling(dwellings, uses, expected):
    assert run(dwellings=dwellings, property_uses=uses).outcome == expected


def test_agricultural_property_excludes_even_with_unknown_purpose():
    assert run(purpose=None, property_uses=("Y",)).details["exclusion_reason"] == "agricultural_property"


def test_independent_exclusion_does_not_wait_for_property_use():
    assert run(property_uses=("Unknown",), fiduciary_capacity=True).details["exclusion_reason"] == "fiduciary_capacity"


@pytest.mark.parametrize(
    "dwellings,uses,expected",
    [
        ((True, None), ("N", "N"), "reportable"),
        ((None, True), ("N", "N"), "reportable"),
        ((True, None), ("N", "Y"), "indeterminate"),
        ((None, True), ("Y", "N"), "indeterminate"),
        ((None,), ("N",), "indeterminate"),
    ],
)
def test_unknown_dwelling_only_blocks_if_decisive(dwellings, uses, expected):
    assert run(dwellings=dwellings, property_uses=uses).outcome == expected


@pytest.mark.spec("AR-07")
def test_hmda_exclusion_does_not_remove_reg_b_obligations():
    ctx = context(property_uses=("Y",))
    assert evaluate("AR-08", ctx, "CR1").outcome == "excluded"
    result = evaluate("AR-07", ctx, "CR1")
    assert result.outcome == "applies"
    assert result.details["appraisal_copies_required"] is True
    assert result.details["monitoring_information_required"] is True


def test_missing_amount_does_not_block_fiduciary_exclusion():
    ctx = context(fiduciary_capacity=True, amount=None)
    assert evaluate("AR-08", ctx, "CR1").details["exclusion_reason"] == "fiduciary_capacity"


def test_separate_requests_use_only_their_linked_collateral():
    ctx = context(property_uses=("Y",))
    source = ctx._source
    source._facts[("credit_request", "CR2")] = {"credit_form": "closed_end", "requested_amount": Decimal("250000")}
    source._facts[("collateral", "C2")] = {"hmda_primary_agricultural_use": "N"}
    source._facts[("purpose_allocation", "PA2")] = {"use_of_proceeds": "purchase_dwelling", "amount": Decimal("250000")}
    source._children[("credit_request", "CR2", "collateral_link")] = ["CL2"]
    source._children[("credit_request", "CR2", "purpose_allocation")] = ["PA2"]
    source._parents[("collateral_link", "CL2", "collateral")] = "C2"
    source._outcomes[("AR-01", "CR2")] = "consumer"
    source._outcomes[("AR-02", "C2")] = dwelling_flags(True)
    assert evaluate("AR-08", ctx, "CR1").outcome == "excluded"
    assert evaluate("AR-08", ctx, "CR2").outcome == "reportable"
