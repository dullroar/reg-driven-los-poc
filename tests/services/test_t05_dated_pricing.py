"""Dated APR evidence and its pricing lifecycle."""

from datetime import date
from decimal import Decimal

import pytest

from los.errors import FactError
from los.services import pricing
from tests.services.test_pricing import TERMS, USER, loan


def schedule():
    return {
        "finance_start": "1979-04-10",
        "source": "contract schedule",
        "note_rate": "6.500",
        "prepaid_finance_charges": "0",
        "all_finance_charges_prepaid": True,
        "term_months": 360,
        "payment_frequency": "monthly",
        "advances": [{"date": "1979-04-10", "gross": "100000", "net": "100000"}],
        "payments": [
            {"date": date(1979 + (11 + n) // 12, (11 + n) % 12 + 1, 10).isoformat(), "amount": "700"}
            for n in range(360)
        ],
    }


@pytest.mark.spec("050")
def test_pricing_uses_dated_evidence_and_rejects_stale_rate(rt):
    _, request = loan(rt, "personal_family_household")
    terms_id = pricing.price(rt, request, {**TERMS, "apr_schedule": schedule()}, by=USER)
    assert rt.store.get("pricing_terms", terms_id, "apr").value == Decimal("7.095")
    with pytest.raises(FactError):
        pricing.price(rt, request, {"note_rate": "7.000"}, by=USER)
    assert rt.store.get("pricing_terms", terms_id, "note_rate").value == Decimal("6.500")


@pytest.mark.spec("050")
def test_bad_evidence_rolls_back_and_cannot_fall_back(rt):
    _, request = loan(rt, "personal_family_household")
    evidence = schedule()
    evidence["advances"][0]["gross"] = "90000"
    with pytest.raises(FactError):
        pricing.price(rt, request, {**TERMS, "apr_schedule": evidence}, by=USER)
    assert not pricing._rows(rt, "pricing_terms", request)


@pytest.mark.spec("050")
def test_multiple_advances_and_prepaid_charge_convention(rt):
    _, request = loan(rt, "personal_family_household")
    pricing.add_fee(
        rt,
        request,
        {"fee_type": "origination", "amount": "1000.00", "paid_to_category": "creditor", "paid_by": "applicant"},
        by=USER,
    )
    evidence = schedule()
    evidence["prepaid_finance_charges"] = "1000"
    evidence["advances"] = [
        {"date": "1979-04-10", "gross": "50000", "net": "49000"},
        {"date": "1979-06-12", "gross": "50000", "net": "50000"},
    ]
    terms_id = pricing.price(rt, request, {**TERMS, "apr_schedule": evidence}, by=USER)
    assert rt.store.get("pricing_terms", terms_id, "apr").value == Decimal("7.249")
    evidence["advances"][0]["net"] = "50000"
    with pytest.raises(FactError):
        pricing.price(rt, request, {"apr_schedule": evidence}, by=USER)


@pytest.mark.spec("050")
def test_rate_set_date_change_does_not_change_finance_start(rt):
    _, request = loan(rt, "personal_family_household")
    terms_id = pricing.price(rt, request, {**TERMS, "apr_schedule": schedule()}, by=USER)
    pricing.price(rt, request, {"rate_set_date": date(2027, 3, 2)}, by=USER)
    assert rt.store.get("pricing_terms", terms_id, "apr").value == Decimal("7.095")


@pytest.mark.spec("050")
def test_evidence_rejects_float_and_unsupported_chronology_before_writes(rt):
    _, request = loan(rt, "personal_family_household")
    evidence = schedule()
    evidence["payments"][0]["amount"] = 700.0
    with pytest.raises(FactError):
        pricing.price(rt, request, {**TERMS, "apr_schedule": evidence}, by=USER)
    assert not pricing._rows(rt, "pricing_terms", request)
    evidence = schedule()
    evidence["advances"][0]["date"] = "1980-01-10"
    with pytest.raises(FactError):
        pricing.price(rt, request, {**TERMS, "apr_schedule": evidence}, by=USER)
    assert not pricing._rows(rt, "pricing_terms", request)


@pytest.mark.spec("050")
def test_fee_change_cannot_leave_dated_apr_stale(rt):
    _, request = loan(rt, "personal_family_household")
    terms_id = pricing.price(rt, request, {**TERMS, "apr_schedule": schedule()}, by=USER)
    with pytest.raises(FactError):
        pricing.add_fee(
            rt, request, {"fee_type": "origination", "amount": "1000", "paid_to_category": "creditor"}, by=USER
        )
    assert rt.store.get("pricing_terms", terms_id, "apr").value == Decimal("7.095")
    assert not pricing._rows(rt, "fee", request)


@pytest.mark.spec("050")
def test_dated_schedule_allows_classified_nonfinance_fee(rt):
    _, request = loan(rt, "personal_family_household")
    terms_id = pricing.price(rt, request, {**TERMS, "apr_schedule": schedule()}, by=USER)
    fee = pricing.add_fee(
        rt, request, {"fee_type": "appraisal", "amount": "100", "paid_to_category": "third_party"}, by=USER
    )
    assert rt.store.get("fee", fee, "finance_charge").value is False
    assert rt.store.get("pricing_terms", terms_id, "apr").value == Decimal("7.095")
    with pytest.raises(FactError):
        pricing.add_fee(rt, request, {"fee_type": "other", "amount": "100"}, by=USER)


@pytest.mark.spec("050", "058")
def test_impose_fee_rejects_unclassified_fee_for_dated_schedule(rt):
    from los.workflow.fees import impose_fee
    from tests.workflow.test_fees import APP, REQUEST, _covered, _row

    _row(rt, "application", APP)
    _row(rt, "credit_request", REQUEST, application_id=APP)
    _row(rt, "pricing_terms", "terms", credit_request_id=REQUEST)
    rt.store.set("pricing_terms", "terms", "apr_schedule", schedule(), source="staff_observed", collected_by=USER)
    _covered(rt, "not_covered")
    with pytest.raises(FactError, match="classified fee inventory"):
        impose_fee(rt, REQUEST, "credit_report", "100", by=USER)
    assert not pricing._rows(rt, "fee", REQUEST)
