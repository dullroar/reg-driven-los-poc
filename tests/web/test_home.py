"""The home page: the work lists of the user, by the roles of the user (finding F-15)."""

import re
import sqlite3
from contextlib import closing
from decimal import Decimal
from html import unescape

import pytest

import los.workflow.events  # noqa: F401 - registers the event type loader before the fixture loads the data
from los.operations import open_session
from tests.web.conftest import sign_in
from tests.web.screen_text import visible_text

OFFICER = "u-officer"
CSR = "u-csr"
ANALYST = "u-uw1"
APPRAISER = "u-appraiser"
COMPLIANCE = "u-comp"
EXAMINER = "u-exam"
APPRAISER_PARTY = "inst-party-appraiser"
SEEDED = "s01-app-1"


def post(client, user: str, path: str, body: dict) -> dict:
    response = client.post(f"/api/v1{path}", json=body, headers={"X-LOS-User": user})
    assert response.status_code == 200, response.text
    return response.json()


def work_lists(client, user: str) -> dict:
    """The sections of the operation, by section ID."""
    response = client.get("/api/v1/worklists/mine", headers={"X-LOS-User": user})
    assert response.status_code == 200, response.text
    return {item["section_id"]: item for item in response.json()["sections"]}


@pytest.fixture
def work(client, db_path):
    """Give each of the six job roles one row or more."""
    mine = post(client, OFFICER, "/applications", {"channel": "in_person"})["application_id"]
    post(client, OFFICER, f"/applications/{mine}/assignment", {"assigned_csr_user_id": CSR})
    post(client, CSR, f"/applications/{mine}/incomplete", {"missing_items": ["tax return"]})
    complete = post(client, OFFICER, "/applications", {"channel": "in_person"})["application_id"]
    from tests.web.test_walk_repairs import add_minimum

    add_minimum(db_path, complete)
    post(client, OFFICER, f"/applications/{complete}/complete", {})
    post(client, OFFICER, "/collateral/s01-col-1/valuations", {"evaluator_party_id": APPRAISER_PARTY})
    post(client, OFFICER, f"/applications/{SEEDED}/determinations/run", {})
    with closing(sqlite3.connect(db_path)) as conn, conn:
        event_id = conn.execute("SELECT event_id FROM event WHERE application_id = ?", (SEEDED,)).fetchone()[0]
        conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status,"
            " class, note, created_at) VALUES (?, 'DL-09', ?, ?, '2027-02-01', 'missed', 'M', '', '2027-02-02')",
            (SEEDED, event_id, SEEDED),
        )
    return {"client": client, "incomplete": mine, "complete": complete}


def home(client, user: str) -> str:
    sign_in(client, user)
    page = client.get("/")
    assert page.status_code == 200, page.text
    return page.text


def main_part(page: str) -> str:
    return re.search(r"<main.*</main>", page, re.S).group(0)


def sections(page: str) -> dict[str, str]:
    """The HTML of each section of work, by section ID."""
    return dict(re.findall(r'<section class="work" data-section="([^"]+)">(.*?)</section>', page, re.S))


def rows(section: str) -> dict[str, str]:
    """The HTML of each row of one table, by application ID."""
    return dict(re.findall(r'<tr data-application="([^"]+)">(.*?)</tr>', section, re.S))


def heads(section: str) -> list[str]:
    return [unescape(text) for text in re.findall(r'<th scope="col">([^<]+)</th>', section)]


@pytest.mark.parametrize(
    ("user", "section_id"),
    [
        (OFFICER, "officer"),
        (CSR, "representative"),
        (ANALYST, "analyst"),
        (APPRAISER, "appraiser"),
        (COMPLIANCE, "compliance"),
        (EXAMINER, "compliance"),
    ],
)
def test_each_job_role_sees_the_tables_of_the_role(work, user, section_id):
    client = work["client"]
    expected = work_lists(client, user)
    found = sections(home(client, user))
    assert list(found) == list(expected) == [section_id]
    section, wanted = found[section_id], expected[section_id]
    assert f"<h2>{wanted['title']}</h2>" in unescape(section).replace("&#34;", '"')
    assert wanted["description"] in unescape(section)
    assert heads(section) == [column["label"] for column in wanted["columns"]]
    shown = re.findall(r'<tr data-application="([^"]+)">', section)
    assert shown == [row["application_id"] for row in wanted["rows"]]
    assert shown, "the test needs one row or more"


@pytest.mark.parametrize("user", [OFFICER, CSR, ANALYST, COMPLIANCE, EXAMINER])
def test_each_row_links_to_the_application_and_shows_the_mark(work, user):
    client = work["client"]
    ((section_id, wanted),) = work_lists(client, user).items()
    found = rows(sections(home(client, user))[section_id])
    for row in wanted["rows"]:
        html = found[row["application_id"]]
        assert f'href="/applications/{row["application_id"]}"' in html
        assert f'class="mark mark-{row["worst_mark"].replace("_", "-")}"' in html
        assert "<svg" in html
        assert (row["principal_applicant"] or "Not recorded") in unescape(html)
    assert client.get(f"/applications/{wanted['rows'][0]['application_id']}").status_code == 200


def test_the_officer_sees_the_next_legal_deadline_and_the_open_tasks(work):
    client = work["client"]
    row = rows(sections(home(client, OFFICER))["officer"])[work["incomplete"]]
    wanted = work_lists(client, OFFICER)["officer"]["rows"]
    deadline = next(item for item in wanted if item["application_id"] == work["incomplete"])["next_deadline"]
    rule = deadline["deadline_rule_id"].split()[0]
    assert deadline["title"] in unescape(row)
    assert f'href="/trace/{rule}"' in row
    assert deadline["due_at"][:10] in row
    assert client.get(f"/trace/{rule}").status_code == 200


def test_the_representative_sees_the_missing_items_and_the_notices(work):
    row = rows(sections(home(work["client"], CSR))["representative"])[work["incomplete"]]
    assert "<td>Yes</td>" in row
    assert 'href="/trace/DL-' in row


def test_the_compliance_reader_sees_the_regimes_with_a_mark(work):
    client = work["client"]
    wanted = work_lists(client, EXAMINER)["compliance"]["rows"]
    found = rows(sections(home(client, EXAMINER))["compliance"])
    row = next(item for item in wanted if item["application_id"] == SEEDED)
    for regime in row["regimes"]:
        assert regime["label"] in unescape(found[SEEDED])


def test_the_appraiser_sees_no_link_that_the_role_cannot_open(work):
    client = work["client"]
    page = home(client, APPRAISER)
    section = sections(page)["appraiser"]
    assert "s01-app-1" in rows(section)
    assert "mark" not in section
    assert 'href="/applications' not in page


def test_the_page_names_the_user_the_role_and_the_job_aid(client):
    main = main_part(home(client, ANALYST))
    text = visible_text(main)
    assert "Ulysses Underhill" in text
    assert "Credit Analyst" in text
    assert "underwriter" not in text
    assert '<a href="/help">Read the job aid for your role</a>' in main


def test_an_empty_list_says_so_in_one_sentence(client):
    section = sections(home(client, "u-officer2"))["officer"]
    assert "You have no open application." in section
    assert "<table" not in section


@pytest.mark.parametrize(
    "role", ["approver", "closer", "funding_authorizer", "funding_releaser", "administrator", "appraiser"]
)
def test_each_other_role_gets_a_page_with_the_sections_of_the_role(client, user_with, role):
    user = user_with(role)
    found = sections(home(client, user))
    assert list(found) == list(work_lists(client, user))
    for section_id, wanted in work_lists(client, user).items():
        if not wanted["rows"]:
            assert '<p class="empty">' in found[section_id]


def test_a_disbursement_shows_the_amount_and_the_payee(client, db_path, user_with):
    with open_session(db_path) as rt:
        now = rt.clock.now().isoformat()
        rt.conn.execute(
            "INSERT INTO loan (id, credit_request_id, created_at, created_by)"
            " VALUES ('loan-1', 's01-cr-1', ?, 'setup')",
            (now,),
        )
        rt.conn.execute(
            "INSERT INTO disbursement (id, loan_id, created_at, created_by) VALUES ('dis-1', 'loan-1', ?, 'setup')",
            (now,),
        )
        values = {"amount": Decimal("1500.00"), "payee": "Seed Company", "authorized_by": "setup"}
        for attribute, value in values.items():
            rt.store.set("disbursement", "dis-1", attribute, value, source="system_derived", collected_by="setup")
    section = sections(home(client, user_with("funding_releaser")))["releaser"]
    text = visible_text(rows(section)[SEEDED])
    assert "1,500.00 USD" in text
    assert "Seed Company" in text


def test_the_list_of_pages_is_below_the_tables(work):
    page = main_part(home(work["client"], OFFICER))
    assert page.index('data-section="officer"') < page.index("<h2>Other pages</h2>")
    pages = re.search(r'<ul class="pages">.*?</ul>', page, re.S).group(0)
    assert 'href="/applications"' in pages
    assert 'href="/"' not in pages
