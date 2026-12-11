"""Expose calculation evidence through the existing pricing operation."""

import json
from decimal import Decimal

import pytest


@pytest.mark.operation("applications.price", "facts.record")
@pytest.mark.spec("050")
def test_projected_pricing_result_and_rate_change_route(api):
    path = "/credit-requests/s01-cr-1/pricing"
    schedule = [{"principal": "694.44", "interest": "0", "mortgage_insurance": "0"} for _ in range(359)]
    schedule.append(
        {"principal": str(Decimal("250000") - Decimal("694.44") * 359), "interest": "0", "mortgage_insurance": "0"}
    )
    evidence = {
        "source": "signed fixed schedule",
        "regular_monthly_timing": True,
        "prepaid_interest": "0",
        "fee_allocations": [],
        "specific_credits": [],
        "schedule": schedule,
    }
    result = api.post(
        path,
        {"terms": {"note_rate": "0", "rate_type": "fixed", "calculation_evidence": json.dumps(evidence)}},
        "u-officer",
    )
    assert result.status_code == 200, result.text
    body = result.json()
    assert Decimal(body["loan_calculation_result"]["total_of_payments"]) == Decimal("250000")
    changed = api.post(
        f"/entities/pricing_terms/{body['pricing_terms_id']}/facts",
        {"values": {"note_rate": "1"}, "source": "staff_observed", "change_reason": "test"},
        "u-comp",
    )
    assert changed.status_code == 422
