"""A documented guarantee is distinct from the role of guarantor."""

import pytest

from los.operations.registry import Outcome
from tests.web.conftest import sign_in


@pytest.mark.parametrize("role", ["loan_officer", "examiner"])
def test_guarantee_details_are_readable_for_staff_and_examiner(client, user_with, monkeypatch, role):
    import los.web.routes.guarantees as screen

    calls = []

    def listed(request, operation, **kwargs):
        calls.append((operation, kwargs))
        return Outcome(
            200,
            {
                "items": [
                    {
                        "guarantee_id": "guarantee-private-id",
                        "credit_request_id": "s01-cr-1",
                        "provider_party_id": "s01-party-1",
                        "protected_party_id": "obligor-private-id",
                        "status": "active",
                        "covered_amount": "25000.00",
                        "covered_percent": None,
                        "effective_date": "2027-01-02",
                        "end_date": None,
                        "document_id": "agreement-42",
                        "conditions": "Limited to principal",
                        "signature_basis": "needed_additional_party",
                    }
                ]
            },
        )

    monkeypatch.setattr(screen, "operate", listed)
    sign_in(client, user_with(role))
    response = client.get("/applications/s01-app-1")
    assert response.status_code == 200
    assert calls == [("guarantees.list", {"path": {"application_id": "s01-app-1"}})]
    assert "Rowan Meadowbrook" in response.text
    assert "25,000.00" in response.text
    assert "2027-01-02" in response.text
    assert "Limited to principal" in response.text
    assert "agreement-42" in response.text
    assert "guarantee-private-id" not in response.text
    section = response.text[response.text.index('aria-label="Guarantees"') :].split("</section>", 1)[0]
    assert 'method="post"' not in section


def test_guarantee_list_access_denial_does_not_expose_data(client, user_with, monkeypatch):
    import los.web.routes.guarantees as screen

    monkeypatch.setattr(screen, "operate", lambda *args, **kwargs: Outcome(403, {"error": "forbidden"}))
    sign_in(client, user_with("loan_officer"))
    response = client.get("/applications/s01-app-1")
    assert response.status_code == 200
    assert 'aria-label="Guarantees"' not in response.text
