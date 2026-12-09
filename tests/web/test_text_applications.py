"""The application screens follow the screen standard: clear text, only allowed acts, no link to Error 403.

The pages are opened on an application in each of these states: new, in work, withdrawn, denied and booked.
"""

import html as html_text
import re

import pytest
from fastapi.testclient import TestClient

from los.web.app import create_app
from tests.reports.test_compliance_file import REFERENCE_DIR, book_a_home_loan, deny_a_loan, user_of
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems, visible_text

SEEDED = "s01-app-1"
CHILDREN = (
    ("party", "s01-party-1", "address"),
    ("party", "s01-party-1", "financial_statement"),
    ("party", "s01-party-1", "credit_report"),
    ("collateral", "s01-col-1", "structure"),
    ("collateral", "s01-col-1", "prior_lien"),
)
ROLES = (
    "loan_officer",
    "customer_service_rep",
    "underwriter",
    "approver",
    "compliance",
    "examiner",
    "closer",
    "funding_authorizer",
    "funding_releaser",
    "administrator",
)


def check_page(client: TestClient, url: str) -> str:
    page = client.get(url)
    assert page.status_code == 200, (url, page.text)
    assert screen_problems(page.text) == [], url
    return page.text


def links_of(page: str) -> set[str]:
    main = page.split("<main", 1)[1]
    header = page.split("<main", 1)[0]
    found = re.findall(r'<a [^>]*href="(/[^"#]*)', header + main)
    return {html_text.unescape(url) for url in found}


def form_actions(page: str) -> list[str]:
    main = page.split('<main id="content">', 1)[1]
    return re.findall(r'<form method="post" action="([^"]+)"', main)


def act_on_everything(client: TestClient, base: str) -> None:
    """Give the seeded application a determination, a valuation, a pricing, tasks and deadlines."""
    sign_in(client, "u-officer")
    assert client.post(f"{base}/determinations/run").status_code == 303
    order = {"evaluator_party_id": "inst-party-appraiser"}
    assert client.post(f"{base}/collateral/s01-col-1/valuations/order", data=order).status_code == 303
    pricing = {"v_note_rate": "6.500", "v_rate_type": "fixed", "v_rate_set_date": "2027-03-01"}
    assert client.post(f"{base}/credit-requests/s01-cr-1/pricing", data=pricing).status_code == 303


def pages_of(base: str) -> list[str]:
    return [
        "/applications",
        "/applications/new",
        base,
        f"{base}/parties/new",
        f"{base}/parties/new?q=meadow",
        f"{base}/credit-requests/new",
        f"{base}/credit-requests/s01-cr-1/collateral/new",
        f"{base}/credit-requests/s01-cr-1/pricing",
        f"{base}/collateral/s01-col-1/valuations",
        f"{base}/parties/s01-party-1/credit-reports",
        *(f"{base}/add/{parent}/{parent_id}/{child}" for parent, parent_id, child in CHILDREN),
        f"{base}/add/financial_statement/none/income_line",
    ]


@pytest.mark.parametrize("url", pages_of(f"/applications/{SEEDED}"))
def test_each_page_of_the_area_has_clear_text(client, user_with, url):
    act_on_everything(client, f"/applications/{SEEDED}")
    sign_in(client, user_with("loan_officer"))
    check_page(client, url)


@pytest.mark.parametrize("role", ROLES)
def test_each_role_reads_clear_text_and_no_link_gives_403(client, user_with, role):
    base = f"/applications/{SEEDED}"
    act_on_everything(client, base)
    sign_in(client, user_with(role))
    reports = f"{base}/parties/s01-party-1/credit-reports"
    for url in ("/applications", base, f"{base}/collateral/s01-col-1/valuations", reports):
        for link in links_of(check_page(client, url)):
            assert client.get(link).status_code != 403, (role, url, link)


@pytest.mark.parametrize("make", [book_a_home_loan, deny_a_loan])
def test_a_final_application_has_clear_text_and_no_act(tmp_path, make):
    db_path, application_id = make(tmp_path / "los.sqlite3")
    client = TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)
    base = f"/applications/{application_id}"
    for role in ("loan_officer", "underwriter", "closer", "funding_releaser", "examiner"):
        sign_in(client, user_of(db_path, role))
        check_page(client, "/applications")
        page = check_page(client, base)
        assert form_actions(page) == [], role
        assert "/parties/new" not in page and "/pricing" not in page, role
        for link in links_of(page):
            assert client.get(link).status_code != 403, (role, link)
        for link in links_of(page):
            if link.endswith("/valuations"):
                assert form_actions(check_page(client, link)) == [], role


def test_an_application_that_a_user_makes_shows_its_number(client, user_with):
    sign_in(client, user_with("loan_officer"))
    made = client.post("/applications/new", data={"v_channel": "in_person"})
    page = check_page(client, made.headers["location"])
    number = re.search(r"A-\d{4}-\d{4}", visible_text(page)).group(0)
    listed = check_page(client, f"/applications?q={number}")
    assert number in visible_text(listed) and "Rowan" not in visible_text(listed)
    check_page(client, "/applications?status=withdrawn")
    check_page(client, "/applications?mine=true")


def test_the_list_filters_by_status_name_and_my_applications(client, user_with):
    sign_in(client, user_with("loan_officer"))
    assert "Rowan Meadowbrook" in visible_text(check_page(client, "/applications?q=meadow&status=inquiry"))
    assert "Rowan Meadowbrook" not in visible_text(check_page(client, "/applications?q=nobody"))
    mine = check_page(client, "/applications?mine=true")
    assert 'name="mine"' in mine and "checked" in mine


@pytest.mark.parametrize(
    "role,acts", [("loan_officer", True), ("customer_service_rep", True), ("examiner", False), ("closer", False)]
)
def test_an_act_shows_only_to_a_role_that_may_do_it(client, user_with, role, acts):
    sign_in(client, user_with(role))
    page = client.get(f"/applications/{SEEDED}").text
    assert ("/parties/new" in page) is acts
    assert ("/credit-requests/new" in page) is acts
    assert ("act-withdraw" in page) is acts
    assert ("/applications/new" in client.get("/applications").text) is acts
    assert ("/credit-requests/s01-cr-1/pricing" in page) is (role == "loan_officer")
    if not acts:
        assert "Only a" in visible_text(page)


def test_an_act_gives_a_message_with_the_status_label(client, user_with):
    sign_in(client, user_with("loan_officer"))
    base = f"/applications/{SEEDED}"
    assert client.post(f"{base}/act/withdraw").status_code == 303
    page = check_page(client, base)
    assert "The application is now Withdrawn." in visible_text(page)
    assert "final status" in visible_text(page)
    refused = client.post(f"{base}/act/withdraw")
    assert refused.status_code == 409
    assert screen_problems(refused.text) == []
