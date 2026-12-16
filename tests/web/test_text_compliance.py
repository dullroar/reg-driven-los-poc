"""The determination, event, task, fee and notice screens follow the screen standard.

Clear text, only allowed acts, and no link to Error 403. The pages are opened on a new application, on an
application after an event and a sent notice, and on a booked and a denied application.
"""

import html as html_text
import re

import pytest
from fastapi.testclient import TestClient

import los.deadlines.notice_clocks  # noqa: F401
import los.workflow.events  # noqa: F401 - registers the loader of the event types before the fixture loads the data
from los.operations import open_session
from los.web.app import create_app
from los.workflow.events import record_event
from tests.reports.test_compliance_file import REFERENCE_DIR, book_a_home_loan, deny_a_loan, user_of
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems, visible_text

SEEDED = "s01-app-1"
APP = f"/applications/{SEEDED}"
OFFICER = "u-officer"
PAGES = ("determinations", "events", "tasks", "tasks?status=all", "fees", "notices")


def check(response) -> str:
    assert screen_problems(response.text) == [], (str(response.url), response.status_code)
    return response.text


def check_page(client: TestClient, url: str) -> str:
    page = client.get(url)
    assert page.status_code == 200, (url, page.text)
    return check(page)


def links_of(page: str) -> set[str]:
    return {html_text.unescape(url) for url in re.findall(r'<a [^>]*href="(/[^"#]*)', page)}


def check_links(client: TestClient, page: str, *, seen: set[str] | None = None) -> None:
    for link in links_of(page):
        if seen is not None and link in seen:
            continue
        assert client.get(link).status_code != 403, link
        if seen is not None:
            seen.add(link)


def form_actions(page: str) -> list[str]:
    main = page.split('<main id="content">', 1)[1]
    return re.findall(r'<form method="post" action="([^"]+)"', main)


def read_all(client: TestClient, base: str) -> dict[str, str]:
    """Open each page of the area, each determination and the preview of each notice."""
    seen: set[str] = set()
    pages = {name: check_page(client, f"{base}/{name}") for name in PAGES}
    for page in pages.values():
        check_links(client, page, seen=seen)
    for link in sorted(links_of(pages["determinations"])):
        if re.fullmatch(rf"{base}/determinations/\d+", link):
            pages[link] = check_page(client, link)
            check_links(client, pages[link], seen=seen)
    for link in links_of(pages["notices"]):
        if link.endswith("/preview"):
            preview = client.get(link)
            assert preview.status_code != 500, link
            check(preview)
    return pages


def test_link_checks_are_deduplicated_per_read_without_hiding_denials():
    class Client:
        def __init__(self):
            self.calls = []

        def get(self, url):
            self.calls.append(url)
            return type("Response", (), {"status_code": 403 if url == "/denied" else 200})()

    client = Client()
    seen = set()
    check_links(client, '<a href="/same">one</a>', seen=seen)
    check_links(client, '<a href="/same">two</a><a href="/other">three</a>', seen=seen)
    assert sorted(client.calls) == ["/other", "/same"]
    check_links(client, '<a href="/same">another role</a>', seen=set())
    assert client.calls.count("/same") == 2
    with pytest.raises(AssertionError, match="/denied"):
        check_links(client, '<a href="/denied">denied</a>', seen=seen)


@pytest.fixture
def started(client, db_path):
    sign_in(client, OFFICER)
    assert client.post(f"{APP}/determinations/run").status_code == 303
    with open_session(db_path) as rt:
        record_event(rt, SEEDED, "EV-03", by=OFFICER)
    return client


def test_a_new_application(client):
    sign_in(client, OFFICER)
    read_all(client, APP)


@pytest.mark.parametrize("user", [OFFICER, "u-appr1", "u-exam", "u-comp"])
def test_the_pages_of_an_open_application_for_each_role(started, user):
    sign_in(started, user)
    pages = read_all(started, APP)
    if user == "u-exam":
        for name, page in pages.items():
            assert form_actions(page) == [], name


def test_the_acts_and_their_errors(started):
    pages = read_all(started, APP)
    assert "Rowan" in visible_text(pages["determinations"]) or "Example" in visible_text(pages["determinations"])
    detail = next(page for name, page in pages.items() if name.startswith(APP) and "AR-01" in page)
    assert '<select id="outcome" name="outcome"' in detail
    assert "Survey fee" in pages["fees"]

    base = next(name for name in pages if name.startswith(APP))
    check(started.post(f"{base}/override", data={"outcome": "", "reason": ""}))
    form = {"credit_request_id": "s01-cr-1", "fee_type": "appraisal", "amount": "450.00"}
    check(started.post(f"{APP}/fees", data=form))
    check(started.post(f"{APP}/fees", data={**form, "amount": "x"}))

    code = re.search(r'<option value="([a-z_]+)">', detail.split('id="outcome"', 1)[1]).group(1)
    assert started.post(f"{base}/override", data={"outcome": code, "reason": "The papers show it."}).status_code == 303
    check_page(started, base)
    sign_in(started, "u-appr1")
    page = check_page(started, base)
    override_id = re.search(r"/overrides/(\d+)/approve", page).group(1)
    assert started.post(f"{base}/overrides/{override_id}/approve", data={}).status_code == 303
    check_page(started, base)
    check_page(started, f"{APP}/determinations")


def test_a_sent_notice(started):
    check(started.post(f"{APP}/notices/N-03/send", data={"recipient_party_id": "x", "method": "us_mail"}))
    check(started.post(f"{APP}/notices/N-03/send", data={"recipient_party_id": "s01-party-1", "method": "electronic"}))
    sent = started.post(f"{APP}/notices/N-03/send", data={"recipient_party_id": "s01-party-1", "method": "us_mail"})
    assert sent.status_code == 303
    location = sent.headers["location"]
    page = check_page(started, location)
    assert "Sent notice: Right to receive appraisal copies" in visible_text(page)
    check_links(started, page)
    check(started.post(f"{location}/receipt", data={"received_on": "", "evidence": "actual"}))
    sign_in(started, "u-exam")
    assert form_actions(check_page(started, location)) == []
    sign_in(started, OFFICER)
    assert started.post(f"{location}/receipt", data={"received_on": "2027-03-02", "evidence": "presumed"}).status_code
    check_page(started, location)
    check_page(started, f"{APP}/events")


@pytest.mark.parametrize("make", [book_a_home_loan, deny_a_loan])
def test_a_final_application(tmp_path, make):
    db_path, application_id = make(tmp_path / "los.sqlite3")
    client = TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False)
    base = f"/applications/{application_id}"
    for role in ("loan_officer", "examiner", "approver"):
        sign_in(client, user_of(db_path, role))
        pages = read_all(client, base)
        for name, page in pages.items():
            if name.startswith("determinations") or name.startswith(base) or name == "fees":
                assert form_actions(page) == [], (role, name)
    events = check_page(client, f"{base}/events")
    assert "Status changed" in visible_text(events)
    assert "Not found" not in visible_text(events)
    for link in links_of(events):
        if link.startswith("/trace/"):
            assert client.get(link).status_code == 200, link
