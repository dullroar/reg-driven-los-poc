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
