"""Purpose analysis must be recorded by the authenticated analyst."""

import json

import pytest


@pytest.mark.operation("facts.record")
@pytest.mark.spec("AR-01", "F-1")
def test_purpose_generic_fact_writer_cannot_spoof_an_analyst(api):
    body = {
        "values": {
            "primary_purpose_analysis": json.dumps(
                {"conclusion": "consumer", "reasons": "Reviewed the allocation", "analyst_user_id": "u-uw1"}
            )
        },
        "source": "staff_observed",
        "change_reason": "Review",
    }
    response = api.post("/entities/credit_request/s01-cr-1/facts", body, "u-officer")
    assert response.status_code == 422, response.text
    assert "purpose" in response.json()["error"]["message"].lower()
