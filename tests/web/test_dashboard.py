"""The compliance dashboard: one row for each application and one mark for each regime (decision D-5)."""

import json
import re
import sqlite3
from contextlib import closing

import pytest

import los.workflow.events  # noqa: F401 - registers the event type loader before the fixture loads the data
from los.operations import open_session
from los.web.reason_context import _missing_label
from los.workflow.tasks import open_task
from tests.web.conftest import sign_in

PAGE = "/compliance/dashboard"
COMPLIANCE = "u-comp"
EXAMINER = "u-exam"
APPLICATION = "s01-app-1"
MARKS = ("out_of_compliance", "attention", "in_compliance", "not_applicable")
PROBLEMS = {"out_of_compliance", "attention"}


def api(client, user: str, path: str, **query) -> dict:
    response = client.get(f"/api/v1{path}", params=query, headers={"X-LOS-User": user})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def marked(client, db_path):
    """Run the rules of one application and give it one missed legal deadline."""
    run = client.post(
        f"/api/v1/applications/{APPLICATION}/determinations/run",
        content="{}",
        headers={"X-LOS-User": "u-officer"},
    )
    assert run.status_code == 200, run.text
    with closing(sqlite3.connect(db_path)) as conn, conn:
        event_id = conn.execute("SELECT event_id FROM event WHERE application_id = ?", (APPLICATION,)).fetchone()[0]
        conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status,"
            " class, note, created_at) VALUES (?, 'DL-09', ?, ?, '2027-02-01', 'missed', 'M', '', '2027-02-02')",
            (APPLICATION, event_id, APPLICATION),
        )
    return client


def table(page: str) -> str:
    return re.search(r'<table class="dashboard">.*?</table>', page, re.S).group(0)


def rows(page: str) -> dict[str, list[str]]:
    """The marks of each row of the table, by application ID."""
    found = {}
    for application_id, body in re.findall(r'<tr data-application="([^"]+)">(.*?)</tr>', table(page), re.S):
        assert application_id not in found
        found[application_id] = [m.replace("-", "_") for m in re.findall(r'class="mark mark-([a-z-]+)"', body)]
    return found


def expected(client, user: str, **query) -> dict[str, list[str]]:
    data = api(client, user, "/regimes/dashboard", **query)
    order = [item["regime_id"] for item in data["regimes"]]
    return {item["application_id"]: [item["marks"][key] for key in order] for item in data["items"]}


@pytest.mark.parametrize("user", [COMPLIANCE, EXAMINER])
def test_one_row_for_each_application_and_the_four_marks(marked, user):
    sign_in(marked, user)
    page = marked.get(PAGE, params={"show": "all"})
    assert page.status_code == 200, page.text
    found = rows(page.text)
    applications = api(marked, user, "/applications")["items"]
    assert sorted(found) == sorted(item["application_id"] for item in applications)
    assert found == expected(marked, user)
    assert {mark for marks in found.values() for mark in marks} == set(MARKS)


def test_the_column_heads_are_the_short_labels_in_the_order_of_the_regimes(marked):
    sign_in(marked, EXAMINER)
    page = marked.get(PAGE).text
    regimes = api(marked, EXAMINER, "/regimes/dashboard")["regimes"]
    heads = re.findall(r'<th scope="col" class="regime" title="([^"]+)">([^<]+)</th>', table(page))
    assert heads == [(item["label"], item["short_label"]) for item in regimes]


def test_the_first_visit_shows_only_the_applications_with_a_problem(marked):
    sign_in(marked, COMPLIANCE)
    page = marked.get(PAGE).text
    assert rows(page) == expected(marked, COMPLIANCE, only="problems")
    assert all(PROBLEMS & set(marks) for marks in rows(page).values())
    assert re.search(r'aria-current="page">Applications with a problem</a>', page)
    assert f'href="{PAGE}?show=all">All applications</a>' in page
    every = marked.get(PAGE, params={"show": "all"}).text
    assert re.search(r'aria-current="page">All applications</a>', every)
    assert set(rows(page)) <= set(rows(every))


@pytest.mark.parametrize("regime", ["respa", "mla"])
def test_report_directory_regime_query_selects_one_dashboard_column_and_reasons(marked, regime):
    created = marked.post(
        f"/api/v1/applications/{APPLICATION}/credit-requests",
        json={
            "facts": {"requested_amount": "5000.00", "credit_form": "closed_end", "product_id": "other"},
            "purposes": [
                {"use_of_proceeds": "other", "amount": "5000.00", "purpose_class": "personal_family_household"}
            ],
        },
        headers={"X-LOS-User": "u-officer"},
    )
    assert created.status_code == 200, created.text
    sign_in(marked, EXAMINER)
    page = marked.get(PAGE, params={"show": "all", "regime": regime})
    assert page.status_code == 200, page.text
    assert rows(page.text) == expected(marked, EXAMINER, regime=regime)
    reason_regimes = set(re.findall(r'id="reasons-[^"]+-(\w+)"', page.text))
    assert reason_regimes and reason_regimes == {regime}
    assert f"?show=problems&amp;regime={regime}" in page.text


def test_the_legend_shows_the_four_marks_with_their_text(marked):
    sign_in(marked, COMPLIANCE)
    page = marked.get(PAGE).text
    legend = re.search(r'<ul class="legend".*?</ul>', page, re.S).group(0)
    for text in ("Out of compliance", "Attention", "In compliance", "Does not apply"):
        assert text in legend


def test_a_red_or_yellow_mark_links_to_its_reasons_and_other_marks_do_not(marked):
    sign_in(marked, EXAMINER)
    page = marked.get(PAGE, params={"show": "all"}).text
    links = re.findall(r'<a href="#([^"]+)"[^>]*>\s*<span class="mark mark-([a-z-]+)"', table(page))
    problems = sum(m.replace("-", "_") in PROBLEMS for m in re.findall(r"mark mark-([a-z-]+)", table(page)))
    assert len(links) == problems > 0
    for target, mark in links:
        assert mark.replace("-", "_") in PROBLEMS
        assert f'id="{target}"' in page
    reasons = api(marked, EXAMINER, f"/applications/{APPLICATION}/regimes")["regimes"]
    ecoa = next(item for item in reasons if item["regime_id"] == "ecoa")
    part = re.search(rf'<div id="reasons-{APPLICATION}-ecoa".*?</div>', page, re.S).group(0)
    assert ecoa["label"] in part
    assert "/trace/DL-09" in part
    assert ecoa["reasons"][0]["citation"] in part


def test_the_application_cell_is_a_link_and_the_status_is_a_label(marked):
    sign_in(marked, COMPLIANCE)
    body = table(marked.get(PAGE, params={"show": "all"}).text)
    assert f'href="/applications/{APPLICATION}"' in body
    assert "Not recorded" in body or "A-20" in body
    status = api(marked, COMPLIANCE, f"/applications/{APPLICATION}/regimes")["status"]
    assert f">{status}<" not in body


def test_the_page_changes_nothing(marked):
    sign_in(marked, EXAMINER)
    page = marked.get(PAGE).text
    main = re.search(r"<main.*</main>", page, re.S).group(0)
    assert "<form" not in main and "<button" not in main


def test_the_navigation_holds_the_page_for_each_role_that_may_read_the_marks(client, user_with):
    for item in api(client, EXAMINER, "/roles")["items"]:
        role = item["role"]
        if role == "appraiser":
            continue
        sign_in(client, user_with(role))
        assert f'<a href="{PAGE}">Compliance dashboard</a>' in client.get("/spec").text, role


def test_the_appraiser_has_no_entry_and_no_page(client, user_with):
    sign_in(client, user_with("appraiser"))
    assert PAGE not in client.get("/").text
    assert client.get(PAGE).status_code == 403


@pytest.mark.parametrize("user", [COMPLIANCE, EXAMINER])
def test_missed_deadline_mark_shows_the_selected_file_and_evidence(marked, user):
    sign_in(marked, user)
    page = marked.get(PAGE).text
    target = re.search(rf'<div id="reasons-{APPLICATION}-ecoa".*?</div>', page, re.S).group(0)
    assert 'tabindex="-1"' in target
    assert "DL-09" in target and "1002.9(c)(1)" in target
    assert 'href="https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#c-1"' in target
    assert f'href="/applications/{APPLICATION}/compliance-file#deadlines-ecoa"' in target
    assert "Assigned loan officer:" in target
    assert "Missing:" not in next(part for part in re.findall(r"<li>.*?</li>", target, re.S) if "DL-09" in part)
    detail = marked.get(f"/applications/{APPLICATION}/compliance-file")
    assert detail.status_code == 200
    ecoa = re.search(r'<section class="regime" id="ecoa">.*?</section>', detail.text, re.S).group(0)
    assert "DL-09" in ecoa and 'href="#deadlines-ecoa"' in ecoa
    assert 'href="https://www.consumerfinance.gov/rules-policy/regulations/1002/9/#c-1"' in ecoa
    assert 'id="deadlines-ecoa"' in ecoa


@pytest.mark.parametrize("user", [COMPLIANCE, EXAMINER])
def test_indeterminate_mark_links_to_the_specific_missing_fact(marked, db_path, user):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        row = conn.execute(
            "SELECT determination_id, subject_id FROM determination WHERE rule_id = 'AR-05'"
            " AND superseded_at IS NULL ORDER BY determination_id LIMIT 1"
        ).fetchone()
        determination_id, subject_id = row
        conn.execute(
            "UPDATE determination SET outcome = 'indeterminate', missing_facts = ? WHERE determination_id = ?",
            (json.dumps([f"credit_request:{subject_id}:term_months"]), determination_id),
        )
    with open_session(db_path) as rt:
        open_task(
            rt, APPLICATION, "indeterminate", "Review the missing term", spec_id="DT-1", ref=f"AR-05:{subject_id}"
        )
    sign_in(marked, user)
    page = marked.get(PAGE).text
    assert f'href="/applications/{APPLICATION}/determinations/{determination_id}"' in page
    assert "Missing: Term" in page
    assert f'href="/applications/{APPLICATION}/tasks"' in page
    detail = marked.get(f"/applications/{APPLICATION}/compliance-file")
    assert detail.status_code == 200
    assert f'href="/applications/{APPLICATION}/determinations/{determination_id}"' in detail.text
    assert "Missing: Term" in detail.text


def test_malformed_missing_fact_does_not_show_an_internal_identifier():
    assert _missing_label(None, "collateral:deadbeef0123456789abcdef01234567", {}) == "A required fact"
