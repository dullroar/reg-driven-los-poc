"""AR-12 Territory. Each test names the row of the specification table that it proves.

The context is one application APP1. Its principal applicant is party P1: the party of
`notice_recipient_party_id`, and also the first `application_party` row with the role `applicant`.
The rule reads the `address` children of that party.
"""

from datetime import date

import pytest

import los.rules  # noqa: F401
from los.rules.base import RuleContext, evaluate

pytestmark = pytest.mark.spec("AR-12")

INSIDE = "19153"
INSIDE_2 = "19169"
OUTSIDE = "17031"
OUTSIDE_2 = "17019"
TERRITORY = frozenset({"19015", "19153", "19169"})

HEADQUARTERS_AND_OPERATIONS_INSIDE = (("headquarters", INSIDE), ("operations", INSIDE_2))


def _add_addresses(party_id, prefix, rows, facts, children, parents):
    """Add one address row for each (address type, county code). A county of None is not collected."""
    ids = []
    for number, (address_type, county) in enumerate(rows, start=1):
        address_id = f"{prefix}{number}"
        ids.append(address_id)
        row = {"address_type": address_type}
        if county is not None:
            row["county_fips"] = county
        facts[("address", address_id)] = row
        parents[("address", address_id, "party")] = party_id
    children[("party", party_id, "address")] = ids


def context(
    addresses=HEADQUARTERS_AND_OPERATIONS_INSIDE,
    *,
    party_kind="legal_entity",
    application=None,
    territory=TERRITORY,
    guarantor_addresses=None,
    financed_county=None,
):
    """The usable context. Each keyword changes one thing."""
    facts = {
        ("application", "APP1"): {"notice_recipient_party_id": "P1", **(application or {})},
        ("application_party", "AP1"): {"role": "applicant"},
        ("party", "P1"): {"party_kind": party_kind},
    }
    children = {("application", "APP1", "application_party"): ["AP1"]}
    parents = {
        ("application_party", "AP1", "application"): "APP1",
        ("application_party", "AP1", "party"): "P1",
    }
    _add_addresses("P1", "A", addresses, facts, children, parents)
    if financed_county is not None:
        children[("application", "APP1", "credit_request")] = ["CR1"]
        children[("credit_request", "CR1", "purpose_allocation")] = ["PA1"]
        facts[("purpose_allocation", "PA1")] = {"property_improved_or_acquired": "C1"}
        facts[("collateral", "C1")] = {"county_fips": financed_county}
    if guarantor_addresses is not None:
        facts[("application_party", "AP2")] = {"role": "guarantor"}
        facts[("party", "P2")] = {"party_kind": "individual"}
        children[("application", "APP1", "application_party")] = ["AP1", "AP2"]
        parents[("application_party", "AP2", "application")] = "APP1"
        parents[("application_party", "AP2", "party")] = "P2"
        _add_addresses("P2", "B", guarantor_addresses, facts, children, parents)
    params = {"chartered_territory": territory} if territory is not None else {}
    return RuleContext.for_test(facts=facts, children=children, parents=parents, params=params)


def run(ctx):
    return evaluate("AR-12", ctx, "APP1")


def test_a_financed_property_outside_the_territory_cannot_clear_the_rule():
    result = run(context(financed_county=OUTSIDE))
    assert result.outcome == "notice_required"
    assert result.details["record_on_file"] is False


# Row 1: operations wholly within the chartered territory.


def test_all_operations_inside_with_a_residence_outside_is_in_territory():
    ctx = context((("residence", OUTSIDE), ("operations", INSIDE)), party_kind="individual")
    result = run(ctx)
    assert result.outcome == "in_territory"
    assert result.details["headquarters_county"] == OUTSIDE
    assert result.details["operations_counties"] == [INSIDE]
    assert result.details["record_on_file"] is True


def test_an_entity_with_all_operations_inside_is_in_territory():
    result = run(context())
    assert result.outcome == "in_territory"
    assert result.details["headquarters_county"] == INSIDE
    assert result.details["operations_counties"] == [INSIDE_2]
    assert result.details["outside_counties"] == []
    assert result.details["record_on_file"] is True


def test_an_individual_with_only_a_residence_inside_is_in_territory():
    result = run(context((("residence", INSIDE),), party_kind="individual"))
    assert result.outcome == "in_territory"
    assert result.details["headquarters_county"] == INSIDE
    assert result.details["operations_counties"] == [INSIDE]
    assert result.details["outside_counties"] == []
    assert result.details["record_on_file"] is True


def test_headquarters_with_no_operations_address_is_the_one_operation():
    result = run(context((("headquarters", INSIDE),)))
    assert result.outcome == "in_territory"
    assert result.details["operations_counties"] == [INSIDE]


# Row 2: headquartered in the territory, operations partly outside.

HEADQUARTERS_INSIDE_PARTLY_OUTSIDE = (("headquarters", INSIDE), ("operations", INSIDE_2), ("operations", OUTSIDE))


@pytest.mark.parametrize(
    ("application", "on_file"),
    [({}, False), ({"territory_notice_sent_on": date(2027, 3, 1)}, True)],
)
def test_headquarters_inside_and_one_operation_outside_needs_notice(application, on_file):
    result = run(context(HEADQUARTERS_INSIDE_PARTLY_OUTSIDE, application=application))
    assert result.outcome == "notice_required"
    assert result.details["headquarters_county"] == INSIDE
    assert result.details["operations_counties"] == sorted([INSIDE_2, OUTSIDE])
    assert result.details["outside_counties"] == [OUTSIDE]
    assert result.details["record_on_file"] is on_file


def test_a_concurrence_date_is_not_the_record_for_a_notice():
    application = {"territory_concurrence_received_on": date(2027, 3, 1)}
    result = run(context(HEADQUARTERS_INSIDE_PARTLY_OUTSIDE, application=application))
    assert result.outcome == "notice_required"
    assert result.details["record_on_file"] is False


@pytest.mark.parametrize(
    "field,addresses",
    [
        ("territory_notice_sent_on", HEADQUARTERS_INSIDE_PARTLY_OUTSIDE),
        (
            "territory_concurrence_received_on",
            (("headquarters", OUTSIDE), ("operations", INSIDE), ("operations", OUTSIDE)),
        ),
    ],
)
def test_future_territory_date_is_not_a_completed_file_record(field, addresses):
    result = run(context(addresses, application={field: date(2027, 3, 2)}))
    assert result.details["record_on_file"] is False


# Row 3: headquartered outside, operations partly inside.

HEADQUARTERS_OUTSIDE_PARTLY_INSIDE = (("headquarters", OUTSIDE), ("operations", INSIDE), ("operations", OUTSIDE_2))


@pytest.mark.parametrize(
    ("application", "on_file"),
    [({}, False), ({"territory_concurrence_received_on": date(2027, 3, 1)}, True)],
)
def test_headquarters_outside_and_one_operation_inside_needs_concurrence(application, on_file):
    result = run(context(HEADQUARTERS_OUTSIDE_PARTLY_INSIDE, application=application))
    assert result.outcome == "concurrence_required"
    assert result.details["headquarters_county"] == OUTSIDE
    assert result.details["operations_counties"] == sorted([INSIDE, OUTSIDE_2])
    assert OUTSIDE_2 in result.details["outside_counties"]
    assert INSIDE not in result.details["outside_counties"]
    assert result.details["record_on_file"] is on_file


def test_a_notice_date_is_not_the_record_for_a_concurrence():
    application = {"territory_notice_sent_on": date(2027, 3, 1)}
    result = run(context(HEADQUARTERS_OUTSIDE_PARTLY_INSIDE, application=application))
    assert result.outcome == "concurrence_required"
    assert result.details["record_on_file"] is False


# Row 4: operations wholly outside the territory.


@pytest.mark.parametrize(
    ("application", "on_file"),
    [({}, False), ({"territory_board_policy_basis": "Board policy 4.2 and 12 CFR 614.4070(c)"}, True)],
)
def test_all_operations_outside_needs_board_policy(application, on_file):
    addresses = (("headquarters", OUTSIDE), ("operations", OUTSIDE_2))
    result = run(context(addresses, application=application))
    assert result.outcome == "board_policy_required"
    assert result.details["operations_counties"] == [OUTSIDE_2]
    assert OUTSIDE_2 in result.details["outside_counties"]
    assert result.details["record_on_file"] is on_file


def test_headquarters_inside_with_all_operations_outside_needs_board_policy():
    result = run(context((("headquarters", INSIDE), ("operations", OUTSIDE))))
    assert result.outcome == "board_policy_required"
    assert result.details["headquarters_county"] == INSIDE
    assert result.details["outside_counties"] == [OUTSIDE]


def test_an_individual_with_only_a_residence_outside_needs_board_policy():
    result = run(context((("residence", OUTSIDE),), party_kind="individual"))
    assert result.outcome == "board_policy_required"
    assert result.details["outside_counties"] == [OUTSIDE]


# The principal applicant decides, not a guarantor.


def test_the_addresses_of_a_guarantor_do_not_count():
    result = run(context(guarantor_addresses=(("residence", OUTSIDE), ("operations", OUTSIDE_2))))
    assert result.outcome == "in_territory"
    assert result.details["operations_counties"] == [INSIDE_2]


# Missing facts give indeterminate (DT-1).


def test_no_address_is_indeterminate():
    assert run(context(())).outcome == "indeterminate"


def test_a_missing_county_of_an_operation_is_indeterminate_and_names_the_fact():
    result = run(context((("headquarters", INSIDE), ("operations", None))))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("address:A2:county_fips",)


def test_a_missing_territory_parameter_is_indeterminate():
    result = run(context(territory=None))
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("parameter:chartered_territory:value",)


def test_the_result_cites_the_territory_rule():
    result = run(context())
    assert any("614.4070" in cite for cite in result.cites)
