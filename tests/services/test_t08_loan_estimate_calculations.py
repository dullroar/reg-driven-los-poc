"""Loan Estimate display calculations retain the exact underlying amounts."""

from decimal import Decimal as D

import pytest

from los.calc.loan_estimate import cost_subtotal, percent, projected_total


@pytest.mark.spec("N-08")
def test_loan_estimate_cost_subtotal_adds_displayed_lines():
    assert cost_subtotal([D("100.49"), D("100.49")]) == D("200")
    assert cost_subtotal([D("100.50"), D("100.50")]) == D("202")


@pytest.mark.spec("N-08")
def test_loan_estimate_projected_total_uses_rounded_insurance_and_escrow():
    assert projected_total(D("2000.49"), D("164.49"), D("0")) == D("2164")


@pytest.mark.spec("N-08")
def test_loan_estimate_percentage_drops_trailing_zeros():
    assert percent(D("2.4999")) == "2.5"
    assert percent(D("7.005")) == "7.005"
    assert percent(D("7.000")) == "7"


@pytest.mark.spec("N-08")
def test_loan_estimate_standard_purchase_cash_to_close():
    from los.calc.loan_estimate import purchase_cash_to_close

    result = purchase_cash_to_close(
        closing_costs=D("10000"),
        loan_amount=D("200000"),
        sale_price=D("250000"),
        assumed_loans=D("0"),
        third_party_payments=D("250000"),
        deposit=D("5000"),
        seller_credits=D("1000"),
        other_adjustments=D("200"),
    )
    assert result["down_payment"] == D("50000")
    assert result["cash_to_close"] == D("54200")


@pytest.mark.spec("N-08")
def test_loan_estimate_alternative_refinance_cash_to_close():
    from los.calc.loan_estimate import alternative_cash_to_close

    result = alternative_cash_to_close(D("200000"), D("10000"), D("195000"))
    assert result["cash_to_close"] == D("-5000")
    assert result["closing_costs_financed"] == D("5000")


@pytest.mark.spec("N-08")
def test_loan_estimate_alternative_refinance_paid_to_borrower():
    from los.calc.loan_estimate import alternative_cash_to_close

    result = alternative_cash_to_close(D("150000"), D("5099"), D("120000"))
    assert result["cash_to_close"] == D("24901")
    assert result["closing_costs_financed"] == D("5099")


@pytest.mark.spec("N-08")
def test_loan_estimate_purchase_rejects_unsupported_cash_out():
    from los.calc.loan_estimate import purchase_cash_to_close

    kwargs = dict(
        closing_costs=D("10000"),
        loan_amount=D("300000"),
        sale_price=D("250000"),
        assumed_loans=D("0"),
        third_party_payments=D("250000"),
        deposit=D("0"),
        seller_credits=D("0"),
        other_adjustments=D("0"),
    )
    with pytest.raises(ValueError, match="funds for the borrower"):
        purchase_cash_to_close(**kwargs)


@pytest.mark.spec("N-08")
def test_loan_estimate_five_year_comparison_rounds_after_adding_exact_amounts():
    from los.calc.loan_estimate import five_year_comparison

    result = five_year_comparison(
        payments=[(D("1000.004"), D("500.004"), D("100.004"))] * 60,
        loan_costs=D("500.004"),
    )
    assert result["total_exact"] == D("66500.484")
    assert result["total_disclosed"] == D("66500")
    assert result["principal_exact"] == D("30000.240")
    assert result["principal_disclosed"] == D("30000")


@pytest.mark.spec("N-08")
def test_loan_estimate_ap_and_air_have_distinct_conditions():
    from los.calc.loan_estimate import adjustable_tables

    assert adjustable_tables(payment_changes_other_than_rate=False, seasonal=False, rate_may_increase=True) == (
        False,
        True,
    )
    assert adjustable_tables(payment_changes_other_than_rate=True, seasonal=False, rate_may_increase=False) == (
        True,
        False,
    )
    with pytest.raises(ValueError, match="rate"):
        adjustable_tables(payment_changes_other_than_rate=False, seasonal=False, rate_may_increase=None)


@pytest.mark.spec("N-08")
def test_loan_estimate_projected_payment_reads_exact_t06_schedule(rt):
    import los.services.disclosures  # noqa: F401
    from los.notices.loan_estimate import terms_and_projection
    from los.services import intake, pricing
    from los.workflow.events import register_event_type
    from tests.services.test_pricing import USER

    register_event_type("EV-01", "Application started")
    register_event_type("EV-02", "TRID element received")
    register_event_type("state_changed", "Application state changed")
    register_event_type("determinations_changed", "Determinations changed")
    app = intake.create_application(rt, by=USER, channel="in_person")
    intake.add_party(rt, app, {"party_kind": "individual"}, "borrower", "primary", True, by=USER)
    request = intake.add_credit_request(
        rt,
        app,
        {"requested_amount": "1300", "approved_amount": "1200", "term_months": 24, "payment_frequency": "monthly"},
        [{"use_of_proceeds": "operating_inputs", "purpose_class": "personal_family_household", "amount": "1300"}],
        by=USER,
    )
    evidence = {
        "source": "fictional schedule",
        "regular_monthly_timing": True,
        "prepaid_interest": "0",
        "fee_allocations": [],
        "specific_credits": [],
        "schedule": [{"principal": "50", "interest": "0", "mortgage_insurance": "0"} for _ in range(24)],
    }
    terms = pricing.price(
        rt, request, {"note_rate": "0", "rate_type": "fixed", "calculation_evidence": evidence}, by=USER
    )
    result = terms_and_projection(rt, request)
    assert result["loan_amount"] == D("1200")
    assert result["principal_and_interest"] == D("50")
    assert len(result["scheduled_payments"]) == 24
    from los.errors import FactError

    rt.store.set(
        "pricing_terms", terms, "apr", D("1"), source="system_derived", collected_by=USER, change_reason="reviewed"
    )
    pricing.price(rt, request, {}, by=USER)
    rt.store.set(
        "pricing_terms", terms, "apr", D("2"), source="system_derived", collected_by=USER, change_reason="recomputed"
    )
    assert terms_and_projection(rt, request)["loan_amount"] == D("1200")
    rt.store.set("pricing_terms", terms, "note_rate", D("1"), source="seed", collected_by=USER, change_reason="test")
    with pytest.raises(FactError, match="calculation evidence needs review"):
        terms_and_projection(rt, request)


@pytest.mark.spec("N-08")
def test_loan_estimate_escrow_uses_t07_sourced_analysis():
    from los.notices.loan_estimate import escrow_values

    evidence = {
        "first_payment_date": "2027-01-01",
        "charges": [
            {
                "kind": "tax",
                "amount": "2400",
                "disbursement_date": "2027-11-01",
                "source": "fictional tax statement",
                "deadlines_reviewed": True,
            },
            {
                "kind": "insurance",
                "amount": "1200",
                "disbursement_date": "2027-07-01",
                "source": "fictional insurance quote",
                "deadlines_reviewed": True,
            },
        ],
    }
    result = escrow_values(evidence)
    assert result["monthly"] == D("300")
    assert result["initial_deposit"] >= D("0")
    assert "aggregate_adjustment" not in result


@pytest.mark.spec("N-08")
def test_loan_estimate_offer_expiry_distinguishes_initial_and_timely_revision():
    from datetime import datetime

    from los.errors import FactError
    from los.notices.loan_estimate import rate_lock_information

    lock = {"rate_locked": False, "cost_offer_expires_at": "2027-03-15T17:00:00-05:00"}
    sent = datetime.fromisoformat("2027-03-01T10:00:00-06:00")
    intent = datetime.fromisoformat("2027-03-05T10:00:00-06:00")
    assert "cost_offer_expires_at" in rate_lock_information(lock)
    revised = datetime.fromisoformat("2027-03-06T10:00:00-06:00")
    assert "cost_offer_expires_at" not in rate_lock_information(
        lock, prior_sent_at=sent, intent_at=intent, issued_at=revised
    )
    with pytest.raises(FactError, match="closing cost offer expiry"):
        rate_lock_information({"rate_locked": False})
    with pytest.raises(FactError, match="rate lock expiry"):
        rate_lock_information({**lock, "rate_lock_expires_at": "2027-03-20T17:00:00-05:00"})
