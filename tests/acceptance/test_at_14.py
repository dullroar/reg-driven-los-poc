"""Acceptance test AT-14: the collateral evaluation type follows the real estate transaction value.

Specification Part II section 11, AT-14 (rule AR-13, scenario `data/seed/s03-farm-real-estate/`):

- Given: Real estate transaction value $250,000
- When: AR-13 runs
- Then: Valuation suffices. At $250,000.01: licensed or certified appraiser. At $1,000,000.01: certified

The scenario holds the credit request `s03-cr-farm` with `transaction_value` 250000.00 and the collateral link
`s03-cl-1`, which is the subject of AR-13. The second and third cases change `transaction_value` through the
fact service and run the rules again, as the scenario README says.

The fixture `seeded_rt` does not run the start-up hooks. The amount tests run the rules explicitly.
The first-claim test installs the listener and checks that recording the claim runs the rules again.
"""

from decimal import Decimal

import pytest

from los.rules import determinations
from los.rules.engine import install_listener, run_rules
from los.services.facts import create_row, record_facts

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
    # The seed records a qualifying borrower category and claims the exemption. Here the primary repayment
    # source depends on cash rental of real estate, so the claim does not remove the appraisal requirement.
    record_facts(
        seeded_rt,
        "repayment_source",
        "s03-rs-1",
        {"depends_on_real_estate_rental": "Y", "depends_on_cash_rental_of_real_estate": "Y"},
        by=UNDERWRITER,
        source="document",
        change_reason="AT-14: the exemption of 614.4260(c)(2) must not apply",
    )
    _set_transaction_value(seeded_rt, value)
    fact = seeded_rt.store.get("credit_request", CREDIT_REQUEST, "transaction_value")
    assert fact is not None
    assert fact.value == value

    assert _run_ar13(seeded_rt) == expected


def test_first_appraisal_exemption_claim_reevaluates_an_unclaimed_link(seeded_rt) -> None:
    rt = seeded_rt
    _set_transaction_value(rt, Decimal("600000.00"))
    record_facts(
        rt,
        "credit_request",
        CREDIT_REQUEST,
        {"fca_business_loan_evidence": {"category": "farming_individual", "reference": "Farm loan record"}},
        by=UNDERWRITER,
        source="document",
        change_reason="Record business loan evidence for AT-14.",
    )
    record_facts(
        rt,
        "repayment_source",
        "s03-rs-1",
        {"depends_on_real_estate_sale": "N", "depends_on_cash_rental_of_real_estate": "N"},
        by=UNDERWRITER,
        source="document",
        change_reason="Record the primary operating income for AT-14.",
    )
    link = create_row(
        rt,
        "collateral_link",
        by=UNDERWRITER,
        parents={"credit_request_id": CREDIT_REQUEST, "collateral_id": "s03-col-farm"},
    )
    run_rules(rt, APPLICATION, by=UNDERWRITER)
    before = determinations.current(rt.conn, RULE, link)
    assert before is not None and before.outcome == "appraisal_licensed_or_certified"

    install_listener(rt)
    record_facts(
        rt,
        "collateral_link",
        link,
        {"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent"},
        by=UNDERWRITER,
        source="document",
    )
    after = determinations.current(rt.conn, RULE, link)
    assert after is not None and after.outcome == "valuation"
    assert after.determination_id != before.determination_id


def test_first_cash_rental_evidence_can_decide_before_sale_evidence_arrives(seeded_rt) -> None:
    rt = seeded_rt
    _set_transaction_value(rt, Decimal("600000.00"))
    record_facts(
        rt,
        "repayment_source",
        "s03-rs-1",
        {"rank": 2},
        by=UNDERWRITER,
        source="document",
        change_reason="A different source is primary.",
    )
    source = create_row(rt, "repayment_source", by=UNDERWRITER, parents={"credit_request_id": CREDIT_REQUEST})
    record_facts(
        rt,
        "repayment_source",
        source,
        {"rank": 1, "description": "Farm property rental", "depends_on_real_estate_rental": "Y"},
        by=UNDERWRITER,
        source="document",
    )
    assert _run_ar13(rt) == "indeterminate"

    install_listener(rt)
    record_facts(
        rt,
        "repayment_source",
        source,
        {"depends_on_cash_rental_of_real_estate": "Y"},
        by=UNDERWRITER,
        source="document",
    )
    assert rt.store.get("repayment_source", source, "depends_on_real_estate_sale") is None
    assert determinations.effective_outcome(rt.conn, RULE, LINK) == "appraisal_licensed_or_certified"
