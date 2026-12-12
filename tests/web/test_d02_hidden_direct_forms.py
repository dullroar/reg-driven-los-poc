"""Read-only users cannot open write-only forms by their direct URLs."""

import pytest

from tests.web.conftest import sign_in


@pytest.mark.parametrize(
    "path",
    [
        "/e/party/s01-party-1/edit",
        "/applications/new",
        "/applications/s01-app-1/parties/new",
        "/applications/s01-app-1/credit-requests/new",
        "/applications/s01-app-1/credit-requests/s01-cr-1/collateral/new",
        "/applications/s01-app-1/add/party/s01-party-1/address",
        "/applications/s01-app-1/credit-requests/s01-cr-1/pricing",
        "/applications/s01-app-1/credit-requests/s01-cr-1/purpose-analysis",
    ],
)
def test_hidden_examiner_cannot_open_or_post_direct_write_forms(client, user_with, path):
    sign_in(client, user_with("examiner"))
    assert client.get(path).status_code == 403
    assert client.post(path, data={}).status_code == 403


@pytest.mark.parametrize(
    ("role", "path"),
    [
        ("loan_officer", "/e/party/s01-party-1/edit"),
        ("customer_service_rep", "/e/party/s01-party-1/edit"),
        ("underwriter", "/e/party/s01-party-1/edit"),
        ("compliance", "/e/party/s01-party-1/edit"),
        ("loan_officer", "/applications/new"),
        ("customer_service_rep", "/applications/new"),
        ("loan_officer", "/applications/s01-app-1/parties/new"),
        ("customer_service_rep", "/applications/s01-app-1/parties/new"),
        ("loan_officer", "/applications/s01-app-1/credit-requests/new"),
        ("customer_service_rep", "/applications/s01-app-1/credit-requests/new"),
        ("loan_officer", "/applications/s01-app-1/credit-requests/s01-cr-1/collateral/new"),
        ("customer_service_rep", "/applications/s01-app-1/credit-requests/s01-cr-1/collateral/new"),
        ("loan_officer", "/applications/s01-app-1/add/party/s01-party-1/address"),
        ("customer_service_rep", "/applications/s01-app-1/add/party/s01-party-1/address"),
        ("underwriter", "/applications/s01-app-1/add/party/s01-party-1/address"),
        ("loan_officer", "/applications/s01-app-1/credit-requests/s01-cr-1/pricing"),
        ("loan_officer", "/applications/s01-app-1/credit-requests/s01-cr-1/purpose-analysis"),
        ("underwriter", "/applications/s01-app-1/credit-requests/s01-cr-1/purpose-analysis"),
    ],
)
def test_hidden_direct_write_forms_remain_available_to_operation_roles(client, user_with, role, path):
    sign_in(client, user_with(role))
    assert client.get(path).status_code == 200
