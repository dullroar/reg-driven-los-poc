"""AT-09: the HPML second appraisal (specification Part II section 11, rule AR-05, requirements 133 and 134).

Given: HPML purchase; seller acquired 85 days before the consumer's contract for $200,000
When: Contract price is $220,001
Then: Second appraisal required. At $220,000: not required

The scenario is `data/seed/s10-hpml-purchase/`. The seed holds the contract price 220001.00. The second case
changes the contract price to 220000.00 through the fact service and runs the rules again. A price that is
exactly 10 percent higher is not "more than 10%" higher, so the second case gives no second appraisal.
"""

from datetime import date
from decimal import Decimal

import pytest

from los.rules import determinations
from los.rules.engine import run_rules
from los.services.facts import record_facts

pytestmark = pytest.mark.spec("AT-09")

APPLICATION = "s10-app-1"
CREDIT_REQUEST = "s10-cr-1"
COLLATERAL = "s10-col-1"
OFFICER = "u-officer"
HPML = "hpml"
SECOND_APPRAISAL_KEY = "second_appraisal_required"
SECOND_APPRAISAL_MARK = "second_appraisal"
TRUE_VALUES = (True, "true", "True")


def _check_given(rt) -> None:
    """The seller acquired the dwelling 85 days before the contract, for 200000.00."""
    acquired = rt.store.get("collateral", COLLATERAL, "seller_acquisition_date").value
    contract = rt.store.get("collateral", COLLATERAL, "contract_date").value
    assert acquired == date(2026, 11, 22)
    assert contract == date(2027, 2, 15)
    assert (contract - acquired).days == 85
    assert rt.store.get("collateral", COLLATERAL, "seller_acquisition_price").value == Decimal("200000.00")


def _ar05(rt) -> determinations.Determination:
    found = determinations.current(rt.conn, "AR-05", CREDIT_REQUEST)
    assert found is not None, "AR-05 has no determination for the credit request"
    return found


def _second_appraisal_required(rt) -> bool:
    """Read the second appraisal flag from the details of AR-05."""
    details = _ar05(rt).details
    if SECOND_APPRAISAL_KEY in details:
        return details[SECOND_APPRAISAL_KEY] in TRUE_VALUES
    flags = {key: value for key, value in details.items() if SECOND_APPRAISAL_MARK in key}
    assert len(flags) == 1, f"AR-05 details have no single second appraisal flag: {details}"
    return next(iter(flags.values())) in TRUE_VALUES


def test_contract_price_220001_requires_second_appraisal(seeded_rt) -> None:
    _check_given(seeded_rt)
    assert seeded_rt.store.get("collateral", COLLATERAL, "contract_price").value == Decimal("220001.00")

    run_rules(seeded_rt, APPLICATION, by=OFFICER)

    assert determinations.effective_outcome(seeded_rt.conn, "AR-05", CREDIT_REQUEST) == HPML
    assert _second_appraisal_required(seeded_rt) is True


def test_contract_price_220000_does_not_require_second_appraisal(seeded_rt) -> None:
    _check_given(seeded_rt)
    run_rules(seeded_rt, APPLICATION, by=OFFICER)

    record_facts(
        seeded_rt,
        "collateral",
        COLLATERAL,
        {"contract_price": Decimal("220000.00")},
        by=OFFICER,
        source="document",
        change_reason="Contract price corrected from the signed purchase contract.",
    )
    run_rules(seeded_rt, APPLICATION, by=OFFICER)

    assert seeded_rt.store.get("collateral", COLLATERAL, "contract_price").value == Decimal("220000.00")
    assert determinations.effective_outcome(seeded_rt.conn, "AR-05", CREDIT_REQUEST) == HPML
    assert _second_appraisal_required(seeded_rt) is False
