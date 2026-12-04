"""Acceptance test AT-10: the young flag of AR-14 at the loan transaction date.

Specification Part II section 11, AT-10:

- Given: Individual signer born 1991-06-15
- When: Loan transaction date 2027-06-14
- Then: Young = true (age 35). On 2027-06-15: false (age 36)

Scenario `s04-ybs-family`: the signer `s04-p-young` is born on 1991-06-15. The credit request `s04-cr-equipment`
has the expected closing date 2027-06-14. AR-14 uses that date as the loan transaction date. The second case
changes the expected closing date to 2027-06-15 and runs the rules again.
"""

from datetime import date

import pytest

from los.rules import determinations
from los.rules.engine import run_rules
from los.services.facts import record_facts

pytestmark = pytest.mark.spec("AT-10")

APPLICATION = "s04-app"
CREDIT_REQUEST = "s04-cr-equipment"
YOUNG_SIGNER = "s04-p-young"
BORN = date(1991, 6, 15)
UNDERWRITER = "u-uw1"


def _age(born: date, on: date) -> int:
    """The age in whole years on a day. The test uses it to show the age that the specification gives."""
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def _check_given(rt) -> None:
    """The scenario holds the signer and the date of birth of the Given."""
    born = rt.store.get("party", YOUNG_SIGNER, "date_of_birth")
    assert born is not None
    assert born.value == BORN


def test_young_on_2027_06_14(seeded_rt):
    """On 2027-06-14 the signer is 35. Young is true."""
    _check_given(seeded_rt)
    closing = seeded_rt.store.get("credit_request", CREDIT_REQUEST, "expected_closing_date")
    assert closing is not None
    assert closing.value == date(2027, 6, 14)
    assert _age(BORN, closing.value) == 35

    run_rules(seeded_rt, APPLICATION, by=UNDERWRITER)

    current = determinations.current(seeded_rt.conn, "AR-14", CREDIT_REQUEST)
    assert current is not None
    assert current.details["young"] is True
    assert determinations.effective_outcome(seeded_rt.conn, "AR-14", CREDIT_REQUEST) == "ybs"


def test_not_young_on_2027_06_15(seeded_rt):
    """On 2027-06-15 the signer is 36. Young is false."""
    _check_given(seeded_rt)
    transaction_date = date(2027, 6, 15)
    assert _age(BORN, transaction_date) == 36

    record_facts(
        seeded_rt,
        "credit_request",
        CREDIT_REQUEST,
        {"expected_closing_date": transaction_date},
        by=UNDERWRITER,
        source="staff_observed",
        change_reason="Closing moved by one day.",
    )
    # The fixture runtime has no fact listener, so the test runs the rules again after the change.
    run_rules(seeded_rt, APPLICATION, by=UNDERWRITER)

    closing = seeded_rt.store.get("credit_request", CREDIT_REQUEST, "expected_closing_date")
    assert closing is not None
    assert closing.value == transaction_date
    current = determinations.current(seeded_rt.conn, "AR-14", CREDIT_REQUEST)
    assert current is not None
    assert current.details["young"] is False
    assert determinations.effective_outcome(seeded_rt.conn, "AR-14", CREDIT_REQUEST) == "not_ybs"
