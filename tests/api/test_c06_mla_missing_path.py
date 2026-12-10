"""C06 scoped disclosure evidence is available without recording delivery."""

import pytest


@pytest.mark.operation("mla_disclosure_draft.evidence_status")
def test_mla_disclosure_evidence_status_is_review_before_provision(api):
    response = api.get(
        "/applications/s01-app-1/credit-requests/s01-cr-1/mla/disclosures/evidence-status",
        "u-officer",
    )
    assert response.status_code == 200, response.text
    assert response.json()["n20_evidence_status"] == "review"
