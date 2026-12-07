"""Acceptance test AT-14: the collateral evaluation type follows the real estate transaction value.

Specification Part II section 11, AT-14 (rule AR-13, scenario `data/seed/s03-farm-real-estate/`):

- Given: Real estate transaction value $250,000
- When: AR-13 runs
- Then: Valuation suffices. At $250,000.01: licensed or certified appraiser. At $1,000,000.01: certified

The scenario holds the credit request `s03-cr-farm` with `transaction_value` 250000.00 and the collateral link
`s03-cl-1`, which is the subject of AR-13. The second and third cases change `transaction_value` through the
fact service and run the rules again, as the scenario README says.

The fixture `seeded_rt` does not run the start-up hooks, so the rule engine is not a listener of the fact store.
Each test therefore runs the rules for the application explicitly (`run_rules`), as each service does.
"""

from decimal import Decimal

import pytest

from los.rules import determinations
from los.rules.engine import run_rules
from los.services.facts import record_facts

pytestmark = pytest.mark.spec("AT-14")

APPLICATION = "s03-app"
CREDIT_REQUEST = "s03-cr-farm"
LINK = "s03-cl-1"
UNDERWRITER = "u-uw1"
RULE = "AR-13"


def _run_ar13(rt) -> str | None:
    """Run the rules of the application and return the effective AR-13 outcome of the collateral link."""
    run_rules(rt, APPLICATION, by=UNDERWRITER)
    found = determinations.current(rt.conn, RULE, LINK)
    assert found is not None, "AR-13 stored no determination for the collateral link"
    return determinations.effective_outcome(rt.conn, RULE, LINK)


def _set_transaction_value(rt, value: Decimal) -> None:
    """Record a new transaction value of the credit request, as an underwriter does from a document."""
    record_facts(
        rt,
        "credit_request",
        CREDIT_REQUEST,
        {"transaction_value": value},
        by=UNDERWRITER,
        source="document",
        change_reason="AT-14: transaction value changed",
    )


def test_valuation_suffices_at_250000(seeded_rt) -> None:
    """A transaction value of $250,000 needs only a valuation."""
    fact = seeded_rt.store.get("credit_request", CREDIT_REQUEST, "transaction_value")
    assert fact is not None
    assert fact.value == Decimal("250000.00")

    assert _run_ar13(seeded_rt) == "valuation"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        pytest.param(Decimal("250000.01"), "appraisal_licensed_or_certified", id="250000.01-licensed-or-certified"),
        pytest.param(Decimal("1000000.01"), "appraisal_certified", id="1000000.01-certified"),
    ],
)
def test_appraisal_above_the_thresholds(seeded_rt, value: Decimal, expected: str) -> None:
    """Above $250,000 a licensed or certified appraiser is needed; above $1,000,000 a certified one."""
    # Issue e05-acceptance-fca-at14-business-exemption: the farm loan is agricultural and not over $1,000,000, so the
    # business-loan exemption of 12 CFR 614.4260(c)(2) would give a valuation. AT-14 does not say so. We build the
    # more restrictive reading: the primary repayment source depends on a rental of real estate, so no exemption.
    record_facts(
        seeded_rt,
        "repayment_source",
        "s03-rs-1",
        {"depends_on_real_estate_rental": "Y"},
        by=UNDERWRITER,
        source="document",
        change_reason="AT-14: the exemption of 614.4260(c)(2) must not apply",
    )
    _set_transaction_value(seeded_rt, value)
    fact = seeded_rt.store.get("credit_request", CREDIT_REQUEST, "transaction_value")
    assert fact is not None
    assert fact.value == value

    assert _run_ar13(seeded_rt) == expected
