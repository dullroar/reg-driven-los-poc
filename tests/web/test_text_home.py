"""The text test of the home page (screen standard)."""

import pytest

from los.deadlines.engine import load_rules
from los.web.routes.home import _title
from tests.web.conftest import REFERENCE_DIR, sign_in
from tests.web.screen_text import screen_problems
from tests.web.test_home import work  # noqa: F401 - `work` is a fixture

ROLES = [
    "loan_officer",
    "customer_service_rep",
    "underwriter",
    "approver",
    "appraiser",
    "closer",
    "funding_authorizer",
    "funding_releaser",
    "compliance",
    "examiner",
    "administrator",
]


def test_each_deadline_title_passes_the_text_test_on_the_home_page():
    """A row can show each deadline rule. The data of the other tests does not hold all of them."""
    titles = [_title({"title": rule.title})["title"] for rule in load_rules(REFERENCE_DIR)]
    assert screen_problems("".join(f"<p>{title}</p>" for title in titles)) == []


@pytest.mark.parametrize("role", ROLES)
def test_the_home_page_passes_the_text_test(work, user_with, role):  # noqa: F811
    client = work["client"]
    sign_in(client, user_with(role))
    page = client.get("/")
    assert page.status_code == 200, page.text
    assert screen_problems(page.text) == []
