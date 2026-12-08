"""The closing, disbursement and booking screens follow the screen standard.

Clear text, only allowed acts, and no link to Error 403. The pages are opened on an application in each of these
statuses: new, closing preparation, consummated, funded, booked and denied.
"""

import html as html_text
import re

import pytest
from fastapi.testclient import TestClient

from los.web.app import create_app
from tests.api.test_closing import APP, CLOSER, REQUEST, TERMS
from tests.reports.test_compliance_file import REFERENCE_DIR, book_a_home_loan, deny_a_loan, user_of
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems, visible_text
from tests.web.test_closing import (
    AUTH,
    BOOKING,
    BOTH,
    CLASSIFICATION,
    CLOSING,
    DISBURSEMENTS,
    REL,
    approved,  # noqa: F401 - a fixture
    authorize,
    consummate,
    disbursement_id,
)

SEEDED = "s01-app-1"
READERS = ("u-officer", "u-exam", CLOSER)


def check(response) -> str:
    assert screen_problems(response.text) == [], (str(response.url), response.status_code)
    return response.text


def check_page(client: TestClient, url: str) -> str:
    page = client.get(url)
    assert page.status_code == 200, (url, page.text)
    return check(page)


def check_links(client: TestClient, page: str) -> None:
    links = {html_text.unescape(url) for url in re.findall(r'<a [^>]*href="(/[^"#]*)', page)}
    for link in links:
        assert client.get(link).status_code != 403, link


def form_actions(page: str) -> list[str]:
    main = page.split('<main id="content">', 1)[1]
    return re.findall(r'<form method="post" action="([^"]+)"', main)


def read_booking(client: TestClient, base: str, user: str) -> str:
    sign_in(client, user)
    page = check_page(client, f"{base}/booking")
    check_links(client, page)
    return page


def test_a_new_application_shows_each_open_point_in_words_and_offers_no_act(client):
    sign_in(client, CLOSER)
    page = check_page(client, f"/applications/{SEEDED}/closing")
    check_links(client, page)
    assert form_actions(page) == []
    assert "Closing preparation" in visible_text(page)
    check_links(client, check_page(client, f"/applications/{SEEDED}/booking"))
    sign_in(client, AUTH)
    disbursements = check_page(client, f"/applications/{SEEDED}/disbursements")
    assert form_actions(disbursements) == []
    check_links(client, disbursements)
    refused = client.post(f"/applications/{SEEDED}/disbursements", data={"loan_id": "x", "amount": "", "payee": ""})
    assert refused.status_code >= 400
    check(refused)


def test_the_closing_page_in_closing_preparation(client, approved):  # noqa: F811
    sign_in(client, CLOSER)
    page = check_page(client, CLOSING)
    check_links(client, page)
    assert len(form_actions(page)) == 2
    changed = dict(TERMS, rate="5.500", accrual_basis="actual_360")
    assert client.post(f"{CLOSING}/executed-terms/{REQUEST}", data=changed).status_code == 303
    page = check_page(client, CLOSING)
    assert "differ from the approved terms in: Rate, Accrual basis." in visible_text(page)
    refused = client.post(f"{CLOSING}/consummate", data={"consummation_date": "2027-03-01"})
    assert refused.status_code == 409
    assert "differ in: Rate, Accrual basis." in visible_text(check(refused))
    for data in ({"consummation_date": ""}, {"consummation_date": "2030-01-01"}):
        check(client.post(f"{CLOSING}/consummate", data=data))
    for data in (dict(TERMS, rate=""), dict(TERMS, amount="x"), dict(TERMS, maturity_date="soon")):
        bad = client.post(f"{CLOSING}/executed-terms/{REQUEST}", data=data)
        assert bad.status_code == 422
        check(bad)
    check_links(client, read_booking(client, f"/applications/{APP}", "u-officer"))


def test_disbursements_and_booking_from_consummation_to_booking(client, approved):  # noqa: F811
    loan_id = consummate(client)
    closing = check_page(client, CLOSING)
    assert form_actions(closing) == []
    check_links(client, closing)
    for user in READERS:
        assert form_actions(read_booking(client, f"/applications/{APP}", user)) == [], user

    authorize(client, loan_id, BOTH)
    page = check_page(client, DISBURSEMENTS)
    check_links(client, page)
    assert "One user cannot authorize and release the same disbursement." in visible_text(page)
    assert "u-both" in visible_text(page)  # the display name of this test user
    did = disbursement_id(client)
    refused = client.post(f"{DISBURSEMENTS}/{did}/release")
    assert refused.status_code == 403
    assert "You authorized this disbursement." in visible_text(check(refused))
    empty = client.post(f"{DISBURSEMENTS}/{did}/payee", data={"payee": "", "payee_verification": "", "reason": ""})
    assert empty.status_code == 422
    check(empty)

    sign_in(client, AUTH)
    page = check_page(client, DISBURSEMENTS)
    assert [url.rsplit("/", 1)[1] for url in form_actions(page)] == ["payee", "disbursements"]
    assert "Only a Funding Releaser can release a disbursement." in visible_text(page)
    sign_in(client, REL)
    page = check_page(client, DISBURSEMENTS)
    assert [url.rsplit("/", 1)[1] for url in form_actions(page)] == ["release"]
    assert client.post(f"{DISBURSEMENTS}/{did}/release").status_code == 303
    released = check_page(client, DISBURSEMENTS)
    assert "Released" in visible_text(released) and form_actions(released) == []

    other = read_booking(client, f"/applications/{APP}", "u-officer")
    assert form_actions(other) == [] and "Only a Closer can book a loan." in visible_text(other)
    assert len(form_actions(read_booking(client, f"/applications/{APP}", CLOSER))) == 1
    fields = {f"term_{name}": value for name, value in TERMS.items()} | CLASSIFICATION
    for data in (
        dict(fields, term_rate="5.500"),
        dict(fields, gl_loan="", cecl_segment=""),
        dict(fields, term_rate=""),
    ):
        wrong = client.post(f"{BOOKING}/{loan_id}", data=data)
        assert wrong.status_code in (409, 422)
        check(wrong)
    assert client.post(f"{BOOKING}/{loan_id}", data=fields).status_code == 303
    for user in READERS:
        booked = read_booking(client, f"/applications/{APP}", user)
        assert form_actions(booked) == [], user
        snapshot = check_page(client, f"/applications/{APP}/loans/{loan_id}/snapshot")
        check_links(client, snapshot)
    sign_in(client, AUTH)
    assert form_actions(check_page(client, DISBURSEMENTS)) == []


@pytest.mark.parametrize("make", [book_a_home_loan, deny_a_loan])
def test_a_final_application_has_clear_text_and_no_act(tmp_path, make):
    db_path, application_id = make(tmp_path / "los.sqlite3")
    client = TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)
    base = f"/applications/{application_id}"
    for role, path in (
        ("closer", "closing"),
        ("funding_authorizer", "disbursements"),
        ("funding_releaser", "disbursements"),
        ("loan_officer", "booking"),
        ("examiner", "booking"),
        ("closer", "booking"),
    ):
        sign_in(client, user_of(db_path, role))
        page = check_page(client, f"{base}/{path}")
        assert form_actions(page) == [], (role, path)
        check_links(client, page)
        for link in re.findall(r'href="(/applications/[^"]+/snapshot)"', page):
            check_links(client, check_page(client, link))
