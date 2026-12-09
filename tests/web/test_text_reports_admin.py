"""The report, administration, fact and specification screens follow the screen standard.

Clear text, only allowed acts, and no link to Error 403. The pages are opened on the seeded applications, on a
booked loan and on a denied application.
"""

import csv
import html as html_text
import re

import pytest
from fastapi.testclient import TestClient

import los.deadlines.notice_clocks  # noqa: F401
import los.services.valuation  # noqa: F401 - registers the loaders before the fixture loads the data
from los.db.connection import connect
from los.web.app import create_app
from tests.reports.test_compliance_file import REFERENCE_DIR, book_a_home_loan, deny_a_loan, user_of
from tests.web.conftest import sign_in
from tests.web.screen_text import ROOT, screen_problems, visible_text

OFFICER, COMPLIANCE, EXAMINER, ADMIN = "u-officer", "u-comp", "u-exam", "u-admin"
REPORT_PAGES = (
    "/reports",
    "/reports/hmda",
    "/reports/ybs",
    "/reports/overrides",
    "/reports/board",
    "/reports/retention",
    "/reports/ybs?period_start=2020-01-01&period_end=2040-12-31",
    "/reports/overrides?period_start=2020-01-01&period_end=2040-12-31",
    "/reports/board?period_start=2020-01-01&period_end=2040-12-31",
)
SPEC_PAGES = ("/spec", "/trace", "/trace/AR-03", "/trace/171", "/decisions", "/operations")
ADMIN_PAGES = ("/admin", "/admin/parameters", "/admin/delegations", "/admin/users")
# The rows of these tables have a page of facts. The others are restricted or have their own operations.
ENTITIES = (
    "application",
    "application_party",
    "party",
    "credit_request",
    "purpose_allocation",
    "collateral",
    "collateral_link",
    "pricing_terms",
    "valuation",
    "document",
    "fee",
    "loan",
    "credit_decision",
    "financial_statement",
    "address",
)


def check(response) -> str:
    assert screen_problems(response.text) == [], (str(response.url), response.status_code)
    return response.text


def check_page(client: TestClient, url: str) -> str:
    page = client.get(url)
    assert page.status_code == 200, (url, page.text)
    return check(page)


def links_of(page: str) -> set[str]:
    return {html_text.unescape(url) for url in re.findall(r'<a [^>]*href="(/[^"#]*)', page)}


def check_links(client: TestClient, page: str, seen: set[str]) -> None:
    """No link leads to Error 403. One page of each family is enough: the role decides, not the record."""
    for link in sorted(links_of(page)):
        family = re.sub(r"/[^/?]*\d[^/?]*", "/*", re.sub(r"^(/why|/trace)/.*", r"\1", link))
        if family in seen:
            continue
        seen.add(family)
        assert client.get(link).status_code != 403, link


def form_actions(page: str) -> list[str]:
    main = page.split('<main id="content">', 1)[1]
    return re.findall(r'<form method="post" action="([^"]+)"', main)


def rows(db_path, sql: str) -> list:
    conn = connect(db_path)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


@pytest.fixture(scope="module")
def booked(tmp_path_factory):
    return book_a_home_loan(tmp_path_factory.mktemp("booked") / "los.sqlite3")


@pytest.fixture(scope="module")
def denied(tmp_path_factory):
    return deny_a_loan(tmp_path_factory.mktemp("denied") / "los.sqlite3")


@pytest.fixture(params=["booked", "denied"])
def final(request):
    db_path, application_id = request.getfixturevalue(request.param)
    return db_path, application_id, TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)


def quarters(db_path) -> list[str]:
    found = {"2027Q1"}
    for row in rows(db_path, "SELECT value FROM fact WHERE attribute = 'action_taken_date'"):
        day = row["value"].strip('"')
        found.add(f"{day[:4]}Q{(int(day[5:7]) - 1) // 3 + 1}")
    return sorted(found)


@pytest.mark.parametrize("role", ["compliance", "examiner", "loan_officer"])
def test_the_report_pages(final, role):
    db_path, application_id, client = final
    sign_in(client, user_of(db_path, role))
    seen: set[str] = set()
    for url in REPORT_PAGES:
        if url == "/reports/retention":
            # The operation can refuse a record with a class that the rules do not hold. The page says so.
            page = client.get(url)
            assert page.status_code in (200, 422)
            check_links(client, check(page), seen)
            continue
        check_links(client, check_page(client, url), seen)
    monitoring = f"/applications/{application_id}/monitoring"
    page = check_page(client, monitoring)
    check_links(client, page, seen)
    check_links(client, check_page(client, f"{monitoring}/record"), seen)
    log = client.get(f"{monitoring}/access-log")
    assert log.status_code == (200 if role != "loan_officer" else 403)
    check(log)
    for party in rows(db_path, f"SELECT party_id FROM application_party WHERE application_id = '{application_id}'"):
        values = client.get(f"{monitoring}?party_id={party['party_id']}")
        assert values.status_code == (200 if role == "compliance" else 403)
        check(values)
    if role == "loan_officer":
        assert "party_id=" not in page
    else:
        check_page(client, f"{monitoring}/access-log")


def test_the_hmda_register(final):
    db_path, _application_id, client = final
    sign_in(client, user_of(db_path, "compliance"))
    for quarter in quarters(db_path):
        url = f"/reports/hmda/{quarter}"
        check_links(client, check_page(client, url), set())
        check(client.post(f"{url}/exclusions", data={"credit_request_id": "x", "reason": "r"}))
        check(client.post(f"{url}/exclusions", data={"credit_request_id": "", "reason": ""}))
    check(client.get("/reports/hmda/nonsense"))
    check(client.get("/reports/board?period_start=2027-02-01&period_end=2027-01-01"))


def test_the_hmda_columns_are_in_words(denied):
    db_path, application_id = denied
    client = TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)
    sign_in(client, user_of(db_path, "compliance"))
    pages = [check_page(client, f"/reports/hmda/{quarter}") for quarter in quarters(db_path)]
    with_rows = [page for page in pages if "<details" in page]
    for page in with_rows:
        text = visible_text(page)
        assert "Action taken" in text and "Loan amount" in text


def test_the_lineage_pages(final):
    db_path, _application_id, client = final
    sign_in(client, user_of(db_path, "compliance"))
    for row in rows(db_path, "SELECT determination_id FROM determination"):
        check_page(client, f"/lineage/{row['determination_id']}")


@pytest.mark.parametrize("role", ["compliance", "loan_officer", "examiner"])
def test_the_fact_pages(final, role):
    db_path, _application_id, client = final
    sign_in(client, user_of(db_path, role))
    seen: set[str] = set()
    whys: set[str] = set()
    for entity in ENTITIES:
        for row in rows(db_path, f'SELECT id FROM "{entity}" ORDER BY id LIMIT 3'):
            page = check_page(client, f"/e/{entity}/{row['id']}")
            if role == "examiner":
                assert "/edit" not in page
            history = sorted(link for link in links_of(page) if link.endswith("/history"))
            for link in history:
                attribute = link.split("/")[-2]
                if f"{entity}.{attribute}" not in whys:
                    whys.add(f"{entity}.{attribute}")
                    check_page(client, link)
                    check_page(client, f"/why/{entity}/{attribute}")
            check_links(client, page, seen)


def test_no_act_to_edit_a_final_application(final):
    db_path, application_id, client = final
    sign_in(client, user_of(db_path, "loan_officer"))
    assert f"/e/application/{application_id}/edit" not in check_page(client, f"/e/application/{application_id}")


def test_the_requirement_numbers_have_words(client):
    sign_in(client, OFFICER)
    page = check_page(client, "/e/collateral_link/" + rows_of_client(client, "collateral_link"))
    assert re.search(r'<a href="/trace/\d{3}">Requirement \d{3}</a>', page)
    assert "/edit" in page


def rows_of_client(client: TestClient, entity: str) -> str:
    return rows(client.app.state.db_path, f'SELECT id FROM "{entity}" ORDER BY id LIMIT 1')[0]["id"]


@pytest.mark.parametrize("user", [ADMIN, OFFICER, EXAMINER])
def test_the_administration_pages(client, user):
    sign_in(client, user)
    seen: set[str] = set()
    links: set[str] = set()
    for url in ADMIN_PAGES:
        page = check_page(client, url)
        links |= links_of(page)
        check_links(client, page, seen)
        if user != ADMIN:
            assert form_actions(page) == [], url
    parameters = sorted(link for link in links if link.startswith("/admin/parameters/"))
    assert parameters
    for url in parameters:
        page = check_page(client, url)
        if user != ADMIN:
            assert form_actions(page) == [], url


def test_the_acts_of_the_administrator(client):
    sign_in(client, ADMIN)
    base = "/admin/parameters/prompt_decision_notice_days"
    body = {"new_value": "45", "effective_from": "2027-04-01", "source": "Board decision 7"}
    assert client.post(f"{base}/propose", data=body).status_code == 303
    page = check_page(client, base)
    change = re.search(r"/changes/([^/]+)/approve", page)
    check(client.post(f"{base}/propose", data={**body, "new_value": "x"}))
    if change:
        check(client.post(f"{base}/changes/{change.group(1)}/approve"))
    check(client.post("/admin/clock", data={"action": "advance", "days": "x"}))
    check(client.post("/admin/jobs/daily"))
    assert client.post("/admin/clock", data={"action": "advance", "days": "400"}).status_code == 303
    check(client.post("/admin/jobs/daily"))
    check_page(client, "/admin")


def test_the_clock_form_says_the_date_of_the_demonstration_data(client):
    with (ROOT / "data" / "seed" / "00-institution" / "settings.csv").open(encoding="utf-8") as handle:
        settings = dict(csv.reader(handle))
    sign_in(client, ADMIN)
    text = visible_text(check_page(client, "/admin"))
    assert f"The demonstration data expects the date {settings['demo_now'][:10]}." in text


def test_the_retention_report_with_records(denied, tmp_path):
    db_path = tmp_path / "los.sqlite3"
    source = connect(denied[0])
    copy = connect(db_path)
    try:
        source.backup(copy)
        copy.execute("UPDATE app_setting SET value = '2045-01-01T09:00:00-06:00' WHERE key = 'demo_now'")
        # A sent notice of the demonstration can have a class that the retention rules do not hold. Only this copy
        # of the database loses the triggers and the sent notices.
        for row in copy.execute(
            "SELECT name FROM sqlite_master WHERE type = 'trigger' AND tbl_name = 'communication'"
        ).fetchall():
            copy.execute(f'DROP TRIGGER "{row[0]}"')
        copy.execute("PRAGMA foreign_keys = OFF")
        copy.execute("DELETE FROM communication")
        copy.commit()
    finally:
        source.close()
        copy.close()
    client = TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)
    sign_in(client, user_of(db_path, "compliance"))
    page = check_page(client, "/reports/retention")
    check_links(client, page, set())


@pytest.mark.parametrize("user", [OFFICER, EXAMINER])
def test_the_specification_pages(client, user):
    sign_in(client, user)
    for url in SPEC_PAGES:
        check_page(client, url)


def test_the_appraiser_has_no_link_to_the_specification(client):
    sign_in(client, "u-appraiser")
    assert 'href="/spec"' not in client.get("/").text
