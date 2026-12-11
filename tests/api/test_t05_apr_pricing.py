"""Headless dated APR pricing."""

import json
from datetime import date

import pytest


def evidence():
    return {
        "finance_start": "2027-01-10",
        "source": "executed schedule",
        "note_rate": "6.500",
        "prepaid_finance_charges": "0",
        "all_finance_charges_prepaid": True,
        "term_months": 360,
        "payment_frequency": "monthly",
        "advances": [{"date": "2027-01-10", "gross": "250000", "net": "250000"}],
        "payments": [
            {"date": date(2027 + (3 + n) // 12, (3 + n) % 12 + 1, 10).isoformat(), "amount": "1800"} for n in range(360)
        ],
    }


@pytest.mark.operation("applications.price")
@pytest.mark.spec("050")
def test_dated_pricing_and_rejected_stale_evidence(api):
    path = "/credit-requests/s01-cr-1/pricing"
    response = api.post(path, {"terms": {"note_rate": "6.500", "apr_schedule": json.dumps(evidence())}}, "u-officer")
    assert response.status_code == 200, response.text
    assert response.json()["apr"] == "7.670"
    stale = api.post(path, {"terms": {"note_rate": "7.000"}}, "u-officer")
    assert stale.status_code == 422, stale.text


@pytest.mark.operation("facts.record", "applications.price")
@pytest.mark.spec("050")
def test_generic_facts_cannot_replace_validated_schedule(api):
    path = "/credit-requests/s01-cr-1/pricing"
    priced = api.post(path, {"terms": {"note_rate": "6.500", "apr_schedule": json.dumps(evidence())}}, "u-officer")
    assert priced.status_code == 200, priced.text
    terms_id = priced.json()["pricing_terms_id"]
    result = api.post(
        f"/entities/pricing_terms/{terms_id}/facts",
        {"values": {"apr_schedule": json.dumps(evidence())}, "source": "staff_observed", "change_reason": "test"},
        "u-comp",
    )
    assert result.status_code == 422, result.text


@pytest.mark.operation("facts.record", "applications.price")
@pytest.mark.spec("050")
def test_generic_rate_change_cannot_stale_dated_apr(api):
    path = "/credit-requests/s01-cr-1/pricing"
    priced = api.post(path, {"terms": {"note_rate": "6.500", "apr_schedule": json.dumps(evidence())}}, "u-officer")
    assert priced.status_code == 200, priced.text
    result = api.post(
        f"/entities/pricing_terms/{priced.json()['pricing_terms_id']}/facts",
        {"values": {"note_rate": "7.000"}, "source": "staff_observed", "change_reason": "test"},
        "u-comp",
    )
    assert result.status_code == 422, result.text
