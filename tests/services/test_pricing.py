"""Pricing service: APR, APOR, spread, EIR, fee flags and EV-09 (requirements 049 to 052 and 093)."""

from datetime import date
from decimal import Decimal

import pytest

from los.errors import FactError
from los.rules import determinations
from los.services import credit_bureau, intake, pricing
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


def bureau_report(rt, app, tax_id="000-00-0712"):
    """Add a borrower with a tax ID and get a report of the fictional bureau for that person."""
    facts = {"party_kind": "individual", "legal_name": "Pat Example", "tax_id": tax_id}
    party = intake.add_party(rt, app, facts, "co_borrower", "primary", True, by=USER).party_id
    return credit_bureau.pull_report(rt, party, application_id=app, permissible_purpose="credit_transaction", by=USER)


@pytest.mark.spec("174")
def test_pricing_stores_the_report_and_the_score_that_it_used(rt):
    app, request = loan(rt, "personal_family_household")
    pulled = bureau_report(rt, app)
    terms = {**TERMS, "used_credit_report_id": pulled.credit_report_id, "materially_less_favorable_terms": "Y"}
    terms_id = pricing.price(rt, request, terms, by=USER)
    facts = rt.store.current("pricing_terms", terms_id)
    assert facts["used_credit_report_id"].value == pulled.credit_report_id
    assert facts["used_credit_score_id"].value == pulled.credit_score_id
    assert rt.store.get("credit_report", pulled.credit_report_id, "used_in_pricing").value is True
    found = determinations.current(rt.conn, "AR-18", request)
    assert found.details["credit_report_ids"] == [pulled.credit_report_id]


@pytest.mark.spec("174")
def test_pricing_refuses_a_report_or_a_score_that_does_not_fit(rt):
    app, request = loan(rt, "personal_family_household")
    first = bureau_report(rt, app)
    second = bureau_report(rt, app, "000-00-0655")
    other_app, _ = loan(rt, "personal_family_household")
    foreign = bureau_report(rt, other_app, "000-00-0601")
    refused = (
        {"used_credit_report_id": "nothing"},
        {"used_credit_report_id": foreign.credit_report_id},
        {"used_credit_score_id": first.credit_score_id},
        {"used_credit_report_id": first.credit_report_id, "used_credit_score_id": second.credit_score_id},
    )
    for extra in refused:
        with pytest.raises(FactError):
            pricing.price(rt, request, {**TERMS, **extra}, by=USER)
    assert rt.conn.execute("SELECT 1 FROM pricing_terms WHERE credit_request_id = ?", (request,)).fetchone() is None


@pytest.mark.spec("174")
def test_a_new_report_replaces_the_report_and_the_score(rt):
    app, request = loan(rt, "personal_family_household")
    first = bureau_report(rt, app)
    second = bureau_report(rt, app, "000-00-0655")
    pricing.price(rt, request, {**TERMS, "used_credit_report_id": first.credit_report_id}, by=USER)
    terms_id = pricing.price(rt, request, {"used_credit_report_id": second.credit_report_id}, by=USER)
    assert rt.store.get("pricing_terms", terms_id, "used_credit_score_id").value == second.credit_score_id
