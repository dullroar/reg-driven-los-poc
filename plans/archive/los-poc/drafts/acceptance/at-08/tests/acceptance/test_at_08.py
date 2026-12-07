"""Acceptance test AT-08: the HPML rate spread at the threshold (specification Part II section 11).

Given: "First-lien, conforming, principal-dwelling consumer loan; APOR 6.550 on the rate-set date"
When: "APR is 8.050"
Then: "`rate_spread` 1.500: HPML. At APR 8.049: not HPML"

The scenario is `data/seed/s10-hpml-purchase`. Its pricing terms hold the derived APR 8.050, the APOR 6.550 and
the spread 1.500. The second case changes the derived APR to 8.049 through the fact service, with the source
`system_derived`, and derives the spread again with the calculation of `los.calc.apor`.
"""

from datetime import date
from decimal import Decimal

import pytest

from los.calc.apor import rate_spread
from los.rules import determinations
from los.rules.engine import run_rules
from los.services.facts import record_facts

pytestmark = pytest.mark.spec("AT-08")

APPLICATION = "s10-app-1"
CREDIT_REQUEST = "s10-cr-1"
PRICING_TERMS = "s10-pt-1"
LINK = "s10-cl-1"
COLLATERAL = "s10-col-1"
USER = "u-uw1"
DERIVED = "system_derived"
APOR = Decimal("6.550")


def _value(rt, entity: str, entity_id: str, attribute: str):
    fact = rt.store.get(entity, entity_id, attribute)
    assert fact is not None, f"{entity}.{attribute} of {entity_id} is not on file"
    return fact.value


def _check_given(rt) -> None:
    """The Given of the specification is in the scenario data."""
    assert _value(rt, "collateral_link", LINK, "lien_position") == 1
    assert _value(rt, "collateral", COLLATERAL, "occupancy") == "principal_residence"
    assert _value(rt, "credit_request", CREDIT_REQUEST, "credit_form") == "closed_end"
    assert _value(rt, "pricing_terms", PRICING_TERMS, "rate_set_date") == date(2027, 3, 1)
    assert _value(rt, "pricing_terms", PRICING_TERMS, "apor") == APOR


def _set_apr(rt, apr: Decimal) -> None:
    """Store a new derived APR and the spread that follows from it. The rules then run again."""
    spread = rate_spread(apr, APOR)
    record_facts(
        rt,
        "pricing_terms",
        PRICING_TERMS,
        {"apr": apr, "rate_spread": spread},
        by=USER,
        source=DERIVED,
        verification_status="derived",
        change_reason="APR derived again for the AT-08 boundary case.",
    )
    run_rules(rt, APPLICATION, by=USER)


def test_apr_8_050_gives_spread_1_500_and_hpml(seeded_rt) -> None:
    rt = seeded_rt
    _check_given(rt)
    run_rules(rt, APPLICATION, by=USER)

    assert _value(rt, "pricing_terms", PRICING_TERMS, "apr") == Decimal("8.050")
    assert rate_spread(Decimal("8.050"), APOR) == Decimal("1.500")
    assert _value(rt, "pricing_terms", PRICING_TERMS, "rate_spread") == Decimal("1.500")
    assert determinations.effective_outcome(rt.conn, "AR-03", CREDIT_REQUEST) == "covered"
    assert determinations.effective_outcome(rt.conn, "AR-05", CREDIT_REQUEST) == "hpml"


def test_apr_8_049_gives_not_hpml(seeded_rt) -> None:
    rt = seeded_rt
    _check_given(rt)
    run_rules(rt, APPLICATION, by=USER)
    assert determinations.effective_outcome(rt.conn, "AR-05", CREDIT_REQUEST) == "hpml"

    _set_apr(rt, Decimal("8.049"))

    assert _value(rt, "pricing_terms", PRICING_TERMS, "apr") == Decimal("8.049")
    assert _value(rt, "pricing_terms", PRICING_TERMS, "rate_spread") == Decimal("1.499")
    assert determinations.effective_outcome(rt.conn, "AR-05", CREDIT_REQUEST) == "not_hpml"
