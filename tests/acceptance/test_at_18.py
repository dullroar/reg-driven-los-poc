"""Acceptance test AT-18: HVCRE classification of a construction loan (specification Part II section 11).

Given: Construction loan of $450,000 for a commercial facility, made 2026
When: AR-19 runs
Then: Not HVCRE (under $500,000). At $2,000,000 with "as completed" value $4,000,000 and $500,000 contributed:
HVCRE, 150%. With $600,000 contributed before first advance, LTV within limit and retention clause: excluded

The scenario is `data/seed/s08-hvcre-facility`. Its credit request asks for 2000000.00, with an "as completed"
value of 4000000.00 and 500000.00 of contributed capital. The expected closing date is 2026-12-15, so the loan is
made in 2026. Each test changes the facts that its case needs, then runs the rules for the application.
"""

from datetime import date
from decimal import Decimal

import pytest

import los.deadlines.conditions  # noqa: F401 - the imports register the deadline functions that the events use
import los.deadlines.notice_clocks  # noqa: F401
import los.deadlines.trid  # noqa: F401
import los.operations.documents  # noqa: F401 - registers the document event
from los.rules import determinations
from los.rules.engine import run_rules
from los.services.facts import create_row, record_facts
from los.workflow.events import record_event

pytestmark = pytest.mark.spec("AT-18")

APPLICATION = "s08-app"
CREDIT_REQUEST = "s08-cr-build"
PURPOSE = "s08-pa-1"
UNDERWRITER = "u-uw1"
LOAN_DATE = date(2026, 12, 15)
RULE = "AR-19"


def _set(rt, entity: str, entity_id: str, values: dict) -> None:
    """Record facts as the underwriter. A value that is equal to the current value writes nothing."""
    record_facts(
        rt,
        entity,
        entity_id,
        values,
        by=UNDERWRITER,
        source="document",
        change_reason="AT-18: the case of the acceptance test",
    )


def _run_ar19(rt) -> tuple[str | None, determinations.Determination | None]:
    """Run the rules of the application. Return the effective outcome of AR-19 and its current determination."""
    run_rules(rt, APPLICATION, by=UNDERWRITER)
    outcome = determinations.effective_outcome(rt.conn, RULE, CREDIT_REQUEST)
    current = determinations.current(rt.conn, RULE, CREDIT_REQUEST)
    return outcome, current


def _value(rt, entity: str, entity_id: str, attribute: str):
    fact = rt.store.get(entity, entity_id, attribute)
    return None if fact is None else fact.value


def test_loan_of_450000_is_not_hvcre(seeded_rt):
    """A loan under 500000.00 is not HVCRE: the small-loan exclusion applies."""
    _set(seeded_rt, "credit_request", CREDIT_REQUEST, {"requested_amount": Decimal("450000.00")})
    _set(seeded_rt, "purpose_allocation", PURPOSE, {"amount": Decimal("450000.00")})
    assert _value(seeded_rt, "credit_request", CREDIT_REQUEST, "expected_closing_date") == LOAN_DATE

    outcome, current = _run_ar19(seeded_rt)

    assert current is not None
    assert outcome == "not_hvcre"
    assert current.details.get("exclusion") == "small_loan"


def test_loan_of_2000000_with_500000_contributed_is_hvcre(seeded_rt):
    """2000000.00 with an "as completed" value of 4000000.00 and 500000.00 contributed is HVCRE at 150%."""
    assert _value(seeded_rt, "credit_request", CREDIT_REQUEST, "requested_amount") == Decimal("2000000.00")
    assert _value(seeded_rt, "credit_request", CREDIT_REQUEST, "as_completed_value") == Decimal("4000000.00")
    assert _value(seeded_rt, "credit_request", CREDIT_REQUEST, "borrower_contributed_capital") == Decimal("500000.00")

    outcome, current = _run_ar19(seeded_rt)

    assert current is not None
    assert outcome == "hvcre"
    # Booking reads this parameter for an HVCRE loan (los.workflow.closing): the risk weight is 150 percent.
    found = seeded_rt.params.get("hvcre_risk_weight_pct", LOAN_DATE)
    assert found is not None
    assert Decimal(str(found[0])) == Decimal("150")


def test_600000_contributed_before_first_advance_is_excluded(seeded_rt):
    """600000.00 contributed before the first advance, LTV in the limit and a retention clause: excluded."""
    _set(
        seeded_rt,
        "credit_request",
        CREDIT_REQUEST,
        {
            "borrower_contributed_capital": Decimal("600000.00"),
            "contribution_before_first_advance": "Y",
            "ltv_within_supervisory_limit": "Y",
            "capital_retention_required_by_contract": "Y",
        },
    )

    valuation = create_row(seeded_rt, "valuation", parents={"collateral_id": "s08-col-site"}, by=UNDERWRITER)
    _set(
        seeded_rt,
        "valuation",
        valuation,
        {
            "valuation_kind": "appraisal",
            "value_basis": "as_completed",
            "relied_on_for_decision": True,
            "credential": "state_certified",
            "completed_at": seeded_rt.clock.now(),
            "value": Decimal("4000000.00"),
        },
    )
    document = create_row(seeded_rt, "document", by=UNDERWRITER)
    record_event(
        seeded_rt, APPLICATION, "application_document_recorded", by=UNDERWRITER, payload={"document_id": document}
    )
    day = seeded_rt.clock.today().isoformat()
    evidence = {
        "application_id": APPLICATION,
        "credit_request_id": CREDIT_REQUEST,
        "collateral_id": "s08-col-site",
        "valuation_id": valuation,
        "appraisal_for_extension": True,
        "project_category": "commercial_construction",
        "lien_basis": "all_senior_and_subject_liens",
        "loan_amount": "2000000",
        "total_liens": "2000000",
        "appraised_value": "4000000",
        "as_of_date": day,
        "attested_by": UNDERWRITER,
        "document_id": document,
    }
    record_facts(
        seeded_rt,
        "credit_request",
        CREDIT_REQUEST,
        {"hvcre_capital_evidence": evidence},
        by=UNDERWRITER,
        source="document",
        as_of_date=day,
        supporting_document_id=document,
        change_reason="AT-18: documented project review",
    )

    outcome, current = _run_ar19(seeded_rt)

    assert current is not None
    assert outcome == "not_hvcre"
    assert current.details.get("exclusion") == "contributed_capital"
