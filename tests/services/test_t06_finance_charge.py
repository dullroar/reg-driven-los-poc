"""Pricing applies the evidence-based fee decision without changing EIR flags."""

from decimal import Decimal

import pytest

from los.services import pricing
from tests.services.test_pricing import USER, loan


@pytest.mark.spec("050")
def test_finance_charge_evidence_changes_actual_fee_inventory(rt):
    _, request = loan(rt, "personal_family_household")
    fee = pricing.add_fee(
        rt,
        request,
        {
            "fee_type": "other",
            "amount": "200",
            "paid_to_category": "third_party",
            "paid_by": "applicant",
            "finance_charge_evidence": {
                "cash_comparable_amount": "80",
                "required_for_credit": True,
                "real_estate_service": False,
            },
        },
        by=USER,
    )
    facts = rt.store.current("fee", fee)
    assert facts["finance_charge"].value is True
    assert Decimal(facts["finance_charge_result"].value["included_amount"]) == Decimal("120")
    assert facts["finance_charge_result"].value["reason"]
    assert pricing._fee_total(rt, request, "finance_charge") == Decimal("120")
    assert facts["origination_charge_for_eir"].value is False


@pytest.mark.spec("050")
def test_finance_charge_legacy_and_missing_evidence_are_explicit(rt):
    from los.errors import FactError

    _, request = loan(rt, "personal_family_household")
    fee = pricing.add_fee(
        rt,
        request,
        {"fee_type": "other", "amount": "100", "paid_to_category": "creditor", "paid_by": "applicant"},
        by=USER,
    )
    legacy = rt.store.get("fee", fee, "finance_charge_result").value
    assert legacy["status"] == "legacy_unverified"
    pending = pricing.add_fee(
        rt,
        request,
        {
            "fee_type": "other",
            "amount": "100",
            "paid_to_category": "creditor",
            "paid_by": "applicant",
            "finance_charge_evidence": {},
        },
        by=USER,
    )
    assert rt.store.get("fee", pending, "finance_charge_result").value["included_amount"] is None
    with pytest.raises(FactError, match="incomplete"):
        pricing._fee_total(rt, request, "finance_charge")


@pytest.mark.spec("050")
def test_finance_charge_without_payee_category_and_timing(rt):
    _, request = loan(rt, "personal_family_household")
    fee = pricing.add_fee(
        rt,
        request,
        {
            "fee_type": "origination",
            "amount": "200",
            "paid_by": "applicant",
            "finance_charge_evidence": {
                "cash_comparable_amount": "0",
                "required_for_credit": True,
                "real_estate_service": False,
                "prepaid": False,
            },
        },
        by=USER,
    )
    facts = rt.store.current("fee", fee)
    assert facts["finance_charge"].value is True
    assert "origination_charge_for_eir" not in facts
    assert pricing._fee_total(rt, request, "finance_charge") == Decimal("200")
    assert pricing._fee_total(rt, request, "finance_charge", prepaid_only=True) == Decimal("0")


@pytest.mark.spec("050")
def test_total_of_payments_product_fixed_schedule_provenance(rt):
    from los.services import intake

    app = intake.create_application(rt, by=USER, channel="in_person")
    intake.add_party(rt, app, {"party_kind": "individual"}, "borrower", "primary", True, by=USER)
    request = intake.add_credit_request(
        rt,
        app,
        {"requested_amount": "1200", "term_months": 24, "payment_frequency": "monthly"},
        [{"use_of_proceeds": "operating_inputs", "purpose_class": "personal_family_household", "amount": "1200"}],
        by=USER,
    )
    evidence = {
        "source": "signed fixed loan schedule",
        "regular_monthly_timing": True,
        "prepaid_interest": "0",
        "fee_allocations": [],
        "specific_credits": [],
        "schedule": [{"principal": "50", "interest": "0", "mortgage_insurance": "0"} for _ in range(24)],
    }
    terms = pricing.price(
        rt, request, {"note_rate": "0", "rate_type": "fixed", "calculation_evidence": evidence}, by=USER
    )
    result = rt.store.get("pricing_terms", terms, "loan_calculation_result").value
    assert Decimal(result["amount_financed"]) == Decimal("1200")
    assert Decimal(result["finance_charge"]) == Decimal("0")
    assert Decimal(result["total_of_payments"]) == Decimal("1200")
    assert Decimal(result["total_interest_percentage"]) == Decimal("0")
    assert result["input_fact_ids"]
    from los.errors import FactError

    with pytest.raises(FactError, match="atomic loan calculation"):
        pricing.add_fee(
            rt,
            request,
            {"fee_type": "origination", "amount": "10", "paid_to_category": "creditor", "paid_by": "applicant"},
            by=USER,
        )
    assert pricing._rows(rt, "fee", request) == []


@pytest.mark.spec("050")
def test_projected_adjustable_product_schedule_and_contractual_bounds(rt):
    from los.services import intake

    app = intake.create_application(rt, by=USER, channel="in_person")
    intake.add_party(rt, app, {"party_kind": "individual"}, "borrower", "primary", True, by=USER)
    request = intake.add_credit_request(
        rt,
        app,
        {"requested_amount": "1200", "term_months": 24, "payment_frequency": "monthly"},
        [{"use_of_proceeds": "operating_inputs", "purpose_class": "personal_family_household", "amount": "1200"}],
        by=USER,
    )
    second_year = [
        ("47.31", "6.00"),
        ("47.78", "5.53"),
        ("48.26", "5.05"),
        ("48.74", "4.57"),
        ("49.23", "4.08"),
        ("49.72", "3.59"),
        ("50.22", "3.09"),
        ("50.72", "2.59"),
        ("51.23", "2.08"),
        ("51.74", "1.57"),
        ("52.26", "1.05"),
        ("52.79", "0.53"),
    ]
    schedule = [{"principal": p, "interest": i, "mortgage_insurance": "0"} for p, i in [("50", "0")] * 12 + second_year]
    evidence = {
        "source": "signed loan schedule",
        "regular_monthly_timing": True,
        "prepaid_interest": "0",
        "fee_allocations": [],
        "specific_credits": [],
        "schedule": schedule,
        "rate_periods": [
            {"start_month": 1, "annual_rate": "0"},
            {
                "start_month": 13,
                "annual_rate": "12",
                "index": "9",
                "margin": "3",
                "periodic_cap": "12",
                "index_source": "verified index",
                "index_verified": True,
            },
        ],
        "contract_bounds": {
            "source": "signed note",
            "floor": "0",
            "lifetime_cap": "12",
            "periodic_cap": "12",
            "low_rates": ["0", "0"],
            "high_rates": ["0", "12"],
        },
    }
    terms = pricing.price(
        rt, request, {"note_rate": "0", "rate_type": "adjustable", "calculation_evidence": evidence}, by=USER
    )
    result = rt.store.get("pricing_terms", terms, "loan_calculation_result").value
    assert Decimal(result["finance_charge"]) == Decimal("39.73")
    assert Decimal(result["total_of_payments"]) == Decimal("1239.73")
    assert Decimal(result["total_interest_percentage"]).quantize(Decimal("0.01")) == Decimal("3.31")
    assert result["projected_bounds"][1]["low"] == "50"
    assert result["projected_bounds"][1]["high"] == "53"


@pytest.mark.spec("050")
def test_finance_charge_financed_cost_mortgage_insurance_and_specific_credit(rt):
    from los.services import intake

    app = intake.create_application(rt, by=USER, channel="in_person")
    intake.add_party(rt, app, {"party_kind": "individual"}, "borrower", "primary", True, by=USER)
    request = intake.add_credit_request(
        rt,
        app,
        {"requested_amount": "1200", "term_months": 24, "payment_frequency": "monthly"},
        [{"use_of_proceeds": "operating_inputs", "purpose_class": "personal_family_household", "amount": "1200"}],
        by=USER,
    )
    fee1 = pricing.add_fee(
        rt,
        request,
        {
            "fee_type": "origination",
            "amount": "100",
            "paid_to_category": "creditor",
            "paid_by": "applicant",
            "finance_charge_evidence": {
                "cash_comparable_amount": "0",
                "required_for_credit": True,
                "real_estate_service": False,
                "prepaid": True,
            },
        },
        by=USER,
    )
    fee2 = pricing.add_fee(
        rt,
        request,
        {
            "fee_type": "appraisal",
            "amount": "50",
            "paid_to_category": "third_party",
            "paid_by": "applicant",
            "finance_charge_evidence": {"cash_comparable_amount": "50", "prepaid": True},
        },
        by=USER,
    )
    evidence = {
        "source": "signed loan schedule",
        "regular_monthly_timing": True,
        "prepaid_interest": "0",
        "mortgage_insurance_finance_charge": True,
        "note_includes_financed_fees": True,
        "fee_allocations": [
            {"fee_id": fee1, "borrower_amount": "100", "financed": True, "prepaid": True},
            {"fee_id": fee2, "borrower_amount": "50", "financed": False, "prepaid": True},
        ],
        "specific_credits": [{"id": "seller-appraisal-credit", "target_fee_id": fee2, "amount": "10"}],
        "schedule": [{"principal": "50", "interest": "0", "mortgage_insurance": "10"} for _ in range(24)],
    }
    terms = pricing.price(
        rt, request, {"note_rate": "0", "rate_type": "fixed", "calculation_evidence": evidence}, by=USER
    )
    result = rt.store.get("pricing_terms", terms, "loan_calculation_result").value
    assert Decimal(result["amount_financed"]) == Decimal("1100")
    assert Decimal(result["finance_charge"]) == Decimal("340")
    assert Decimal(result["total_of_payments"]) == Decimal("1480")
    from los.calc.apr import apr

    assert rt.store.get("pricing_terms", terms, "apr").value == apr(Decimal("1100"), [Decimal("60")] * 24)


@pytest.mark.spec("050")
def test_total_interest_and_amount_financed_signed_prepaid_dated_schedule(rt):
    from los.services import intake

    app = intake.create_application(rt, by=USER, channel="in_person")
    intake.add_party(rt, app, {"party_kind": "individual"}, "borrower", "primary", True, by=USER)
    request = intake.add_credit_request(
        rt,
        app,
        {"requested_amount": "1000", "term_months": 2, "payment_frequency": "monthly"},
        [{"use_of_proceeds": "operating_inputs", "purpose_class": "personal_family_household", "amount": "1000"}],
        by=USER,
    )
    calc = {
        "source": "signed loan schedule",
        "prepaid_interest": "-5",
        "fee_allocations": [],
        "specific_credits": [],
        "schedule": [
            {"principal": "500", "interest": "10", "mortgage_insurance": "0"},
            {"principal": "500", "interest": "5", "mortgage_insurance": "0"},
        ],
    }
    dated = {
        "source": "dated contract",
        "finance_start": "2025-12-01",
        "note_rate": "12",
        "prepaid_finance_charges": "-5",
        "all_finance_charges_prepaid": True,
        "term_months": 2,
        "payment_frequency": "monthly",
        "advances": [{"date": "2025-12-01", "gross": "1000", "net": "1005"}],
        "payments": [{"date": "2026-01-01", "amount": "510"}, {"date": "2026-02-01", "amount": "505"}],
    }
    terms = pricing.price(
        rt,
        request,
        {"note_rate": "12", "rate_type": "fixed", "calculation_evidence": calc, "apr_schedule": dated},
        by=USER,
    )
    result = rt.store.get("pricing_terms", terms, "loan_calculation_result").value
    assert Decimal(result["amount_financed"]) == Decimal("1005")
    assert Decimal(result["finance_charge"]) == Decimal("10")
    assert Decimal(result["total_of_payments"]) == Decimal("1010")
    assert Decimal(result["total_interest_percentage"]) == Decimal("1")
    assert rt.store.get("pricing_terms", terms, "apr") is not None
    from los.errors import FactError

    dated["payments"][0]["amount"] = "509"
    with pytest.raises(FactError, match="payments do not match"):
        pricing.price(rt, request, {"apr_schedule": dated}, by=USER)
