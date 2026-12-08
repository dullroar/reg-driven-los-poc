"""The text test of the start page, the sign-in page and the help pages (screen standard)."""

import pytest

from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems
from tests.web.test_help import docs_dir, help_client  # noqa: F401 - fixtures

ROLES = [
    "loan-officer",
    "customer-service-rep",
    "underwriter",
    "appraiser",
    "compliance",
    "examiner",
    "approver",
    "closer",
    "funding-authorizer",
    "funding-releaser",
    "administrator",
]
PAGES = ["/start", "/sign-in", "/help", "/help/loan-officer", *(f"/start/{role}" for role in ROLES)]


@pytest.mark.parametrize("user", [None, "u-officer"])
@pytest.mark.parametrize("path", PAGES)
def test_the_page_passes_the_text_test(help_client, path, user):  # noqa: F811
    if user:
        sign_in(help_client, user)
    page = help_client.get(path)
    assert page.status_code == 200, page.text
    assert screen_problems(page.text) == []
