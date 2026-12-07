"""Pricing service: APR, APOR, spread, EIR, fee flags and EV-09 (requirements 049 to 052 and 093)."""

from datetime import date
from decimal import Decimal

import pytest

from los.services import intake, pricing
from los.workflow.events import events_of

USER = "u1"
TERMS = {"note_rate": "6.500", "rate_type": "fixed", "rate_set_date": date(2027, 3, 1)}


def loan(rt, purpose_class):
    """An application with one borrower and one 30-year credit request. Return `(application, credit_request)`."""
    app = intake.create_application(rt, by=USER, channel="in_person")
    intake.add_party(rt, app, {"party_kind": "individual"}, "borrower", "primary", True, by=USER)
    request = intake.add_credit_request(
        rt,
        app,
        {"requested_amount": "100000.00", "term_months": 360, "payment_frequency": "monthly"},
        [{"use_of_proceeds": "operating_inputs", "purpose_class": purpose_class, "amount": "100000.00"}],
        by=USER,
    )
    return app, request


@pytest.mark.spec("049", "050", "051", "052")
def test_covered_loan_stores_apr_apor_and_spread(rt):
    app, request = loan(rt, "personal_family_household")
    pricing.add_fee(
        rt,
        request,
        {"fee_type": "origination", "amount": "1000.00", "paid_to_category": "creditor", "paid_by": "applicant"},
        by=USER,
    )
    terms_id = pricing.price(rt, request, TERMS, by=USER)
    facts = rt.store.current("pricing_terms", terms_id)
    assert facts["apr"].value > Decimal("6.500")
    assert facts["apr"].source == "system_derived"
    assert facts["apor"].value == Decimal("6.550")
    assert facts["apor_term_used"].value == 30
    assert facts["apor_table_date"].value == date(2027, 3, 1)
    assert facts["rate_spread"].value == facts["apr"].value - Decimal("6.550")
    assert "eir" not in facts
    assert len(events_of(rt, app, "EV-09")) == 1


@pytest.mark.spec("093")
def test_exempt_loan_stores_eir_and_no_apr(rt):
    _, request = loan(rt, "agricultural")
    pricing.add_fee(
        rt,
        request,
        {"fee_type": "origination", "amount": "500.00", "paid_to_category": "creditor", "paid_by": "applicant"},
        by=USER,
    )
    stock_id = pricing.add_stock_purchase(rt, request, {"amount": "1000.00"}, by=USER)
    terms_id = pricing.price(rt, request, TERMS, by=USER)
    facts = rt.store.current("pricing_terms", terms_id)
    assert rt.store.current("stock_purchase", stock_id)["included_in_eir"].value is True
    assert facts["eir"].value > Decimal("6.500")
    assert facts["eir"].source == "system_derived"
    assert not {"apr", "apor", "rate_spread"} & set(facts)


@pytest.mark.spec("049")
def test_ev09_on_set_and_on_change_only(rt):
    app, request = loan(rt, "personal_family_household")
    pricing.price(rt, request, TERMS, by=USER)
    pricing.price(rt, request, {"note_rate": "6.500"}, by=USER)
    assert len(events_of(rt, app, "EV-09")) == 1
    pricing.price(rt, request, {"rate_set_date": date(2027, 3, 2)}, by=USER, change_reason="Rate set again.")
    assert len(events_of(rt, app, "EV-09")) == 2


@pytest.mark.spec("049")
def test_fee_flags(rt):
    _, request = loan(rt, "personal_family_household")
    origination = pricing.add_fee(
        rt,
        request,
        {"fee_type": "origination", "amount": "1000.00", "paid_to_category": "creditor", "paid_by": "applicant"},
        by=USER,
    )
    appraisal = pricing.add_fee(
        rt,
        request,
        {"fee_type": "appraisal", "amount": "500.00", "paid_to_category": "third_party", "paid_by": "applicant"},
        by=USER,
    )
    seller = pricing.add_fee(
        rt,
        request,
        {"fee_type": "other", "amount": "100.00", "paid_to_category": "creditor", "paid_by": "seller"},
        by=USER,
    )
    assert rt.store.get("fee", origination, "finance_charge").value is True
    assert rt.store.get("fee", origination, "origination_charge_for_eir").value is True
    assert rt.store.get("fee", appraisal, "finance_charge").value is False
    assert rt.store.get("fee", appraisal, "origination_charge_for_eir").value is False
    assert rt.store.get("fee", seller, "finance_charge").value is False


def test_no_derivation_without_inputs(rt):
    _, request = loan(rt, "personal_family_household")
    terms_id = pricing.price(rt, request, {"rate_type": "fixed"}, by=USER)
    assert "apr" not in rt.store.current("pricing_terms", terms_id)


@pytest.mark.spec("093")
@pytest.mark.parametrize("payer", ["seller", "lender"])
def test_non_borrower_creditor_fee_does_not_raise_eir(rt, payer):
    _, request = loan(rt, "agricultural")
    terms_id = pricing.price(rt, request, TERMS, by=USER)
    baseline = rt.store.get("pricing_terms", terms_id, "eir").value
    fee_id = pricing.add_fee(
        rt,
        request,
        {"fee_type": "origination", "amount": "500.00", "paid_to_category": "creditor", "paid_by": payer},
        by=USER,
    )
    pricing.derive_pricing(rt, request, by=USER)
    assert rt.store.get("fee", fee_id, "origination_charge_for_eir").value is False
    assert rt.store.get("pricing_terms", terms_id, "eir").value == baseline


@pytest.mark.spec("051")
def test_apor_compares_the_actual_term_before_breaking_ties(rt):
    _, request = loan(rt, "personal_family_household")
    rt.store.set(
        "credit_request",
        request,
        "term_months",
        294,
        source="staff_observed",
        collected_by=USER,
        change_reason="Correct the term.",
    )
    terms_id = pricing.price(rt, request, TERMS, by=USER)
    assert rt.store.get("pricing_terms", terms_id, "apor_term_used").value == 20
