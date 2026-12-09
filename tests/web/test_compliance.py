"""The compliance screens: determinations, overrides, deadlines, events, tasks and fees."""

import re

import pytest

import los.deadlines.notice_clocks  # noqa: F401
import los.workflow.events  # noqa: F401 - registers the loader of the event types before the fixture loads the data
from los.operations import call_operation, open_session
from los.workflow.events import record_event
from tests.web.conftest import sign_in

OFFICER = "u-officer"
APPROVER = "u-appr1"
APP = "/applications/s01-app-1"


@pytest.fixture
def officer(client):
    sign_in(client, OFFICER)
    return client


def run_rules(client):
    response = client.post(f"{APP}/determinations/run")
    assert response.status_code == 303
    return response


def first_determination(client, rule_id="AR-01") -> str:
    page = client.get(APP).text
    match = re.search(rf'href="{APP}/determinations/(\d+)">{rule_id}<', page)
    assert match, page
    return match.group(1)


def test_panels_show_the_rules_with_outcomes(officer):
    run_rules(officer)
    page = officer.get(APP).text
    assert "Run the rules again" in page
    assert "AR-01" in page and "AR-03" in page
    assert 'class="badge badge-ok"' in page or "badge-block" in page
    assert "Internal warnings (not legal deadlines)" in page


def test_detail_lists_a_fact_that_links_to_its_history(officer):
    run_rules(officer)
    determination_id = first_determination(officer)
    page = officer.get(f"{APP}/determinations/{determination_id}")
    assert page.status_code == 200
    link = re.search(r'href="(/e/[^"]+/history)"', page.text)
    assert link, page.text
    assert officer.get(link.group(1)).status_code == 200
    assert "Facts that the rule read" in page.text


def test_override_by_the_same_user_is_refused_and_by_a_second_user_works(client):
    sign_in(client, OFFICER)
    run_rules(client)
    determination_id = first_determination(client)
    base = f"{APP}/determinations/{determination_id}"
    asked = client.post(f"{base}/override", data={"outcome": "consumer", "reason": "The file shows it."})
    assert asked.status_code == 303
    assert "Only an Approver or a Compliance Specialist can approve." in client.get(base).text
    sign_in(client, APPROVER)
    override_id = re.search(r"/overrides/(\d+)/approve", client.get(base).text).group(1)
    sign_in(client, OFFICER)

    same = client.post(f"{base}/overrides/{override_id}/approve", data={})
    assert same.status_code == 403
    assert 'role="alert"' in same.text
    assert "Traceback" not in same.text

    sign_in(client, APPROVER)
    approved = client.post(f"{base}/overrides/{override_id}/approve", data={"authority": "credit policy"})
    assert approved.status_code == 303
    shown = client.get(base).text
    assert "approved by" in shown and "Rule outcome" in shown
    assert "Override" in client.get(APP).text


def test_override_with_an_empty_reason_shows_the_message(officer):
    run_rules(officer)
    determination_id = first_determination(officer)
    response = officer.post(
        f"{APP}/determinations/{determination_id}/override", data={"outcome": "other", "reason": ""}
    )
    assert response.status_code == 403
    assert 'class="error"' in response.text


def test_class_o_rows_are_only_in_the_second_table(officer, db_path):
    run_rules(officer)
    with open_session(db_path) as rt:
        record_event(rt, "s01-app-1", "EV-03", by=OFFICER)
        data = call_operation(rt, OFFICER, "deadlines.list", path={"application_id": "s01-app-1"}).data
    page = officer.get(APP).text
    _head, rest = page.split("Legal deadlines", 1)
    legal, rest = rest.split("Internal warnings (not legal deadlines)", 1)
    internal = rest.split("Earliest consummation date", 1)[0]
    assert data["legal"]
    for row in data["legal"]:
        assert f'<span class="badge">{row["deadline_rule_id"]}</span>' in legal
        assert row["deadline_rule_id"] not in internal or row in data["internal_warnings"]
    for row in data["internal_warnings"]:
        assert row["deadline_rule_id"] in internal
    legal_ids = {row["deadline_rule_id"] for row in data["legal"]}
    for row in data["internal_warnings"]:
        assert row["deadline_rule_id"] not in legal_ids


def test_events_and_tasks_pages(officer, db_path):
    run_rules(officer)
    with open_session(db_path) as rt:
        record_event(rt, "s01-app-1", "EV-03", by=OFFICER)
    events = officer.get(f"{APP}/events")
    assert events.status_code == 200
    assert "Happened at" in events.text and "Recorded at" in events.text
    tasks = officer.get(f"{APP}/tasks")
    assert tasks.status_code == 200
    close = re.search(r'action="([^"]+/close)"', tasks.text)
    if close:
        assert officer.post(close.group(1)).status_code == 303
    assert officer.get("/applications/none/events").status_code == 404


def test_an_appraisal_fee_that_gate_g01_blocks_shows_the_blocker(officer, db_path):
    run_rules(officer)
    with open_session(db_path) as rt:
        record_event(rt, "s01-app-1", "EV-03", by=OFFICER)
    form = {"credit_request_id": "s01-cr-1", "fee_type": "appraisal", "amount": "450.00"}
    blocked = officer.post(f"{APP}/fees", data=form)
    assert blocked.status_code == 409
    assert "G-01" in blocked.text
    assert "badge-block" in blocked.text
    allowed = officer.post(f"{APP}/fees", data={**form, "fee_type": "credit_report", "amount": "45.00"})
    assert allowed.status_code == 303
    assert officer.get(f"{APP}/fees").status_code == 200
