"""The decision screen follows the screen standard: clear text, only allowed acts, no link to Error 403."""

import html as html_text
import re

import pytest

from tests.api.conftest import Api
from tests.api.test_decisions import APP, PARTY, REQUEST, TERMS, prepare, runtime, set_fact, set_status
from tests.api.test_t12_atr import record_atr_for_offer
from tests.organization_support import INSTITUTION, OFFICE, assign_office_api
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems, visible_text

PAGE = f"/applications/{APP}/decision"
PAGE_ROLES = ("underwriter", "approver", "loan_officer", "customer_service_rep", "compliance", "examiner")
STATUSES = (
    "inquiry",
    "received",
    "incomplete",
    "closed_incomplete",
    "complete",
    "underwriting",
    "approved",
    "counter_offered",
    "denied",
    "under_review",
    "approved_not_accepted",
    "withdrawn",
    "closing_prep",
)
DENY = {"decision": "deny", "risk_rating": "5", "reason_1": "repayment_capacity"}


def check_page(client, url: str = PAGE) -> str:
    page = client.get(url)
    assert page.status_code == 200, (url, page.text)
    assert screen_problems(page.text) == [], url
    return page.text


def main_of(page: str) -> str:
    return page.split('<main id="content">', 1)[1]


def acts_of(page: str) -> set[str]:
    """The last parts of the address of each form of the page."""
    found = re.findall(r'<form method="post" action="/applications/[^/"]+/([^"]+)"', main_of(page))
    return set(found)


def links_of(page: str) -> set[str]:
    return {html_text.unescape(url) for url in re.findall(r'<a [^>]*href="(/[^"#]*)', page)}


def standards(db_path, client) -> None:
    body = {
        "standards": [
            {"standard": "debt_coverage", "measured": "1.05", "threshold": "1.25", "met": False},
            {"standard": "loan_to_value", "measured": "70", "threshold": "80", "met": True},
        ]
    }
    headers = {"X-LOS-User": "u-uw1"}
    path = f"/api/v1/applications/{APP}/underwriting/standards"
    assert client.post(path, json=body, headers=headers).status_code == 200


def deny(db_path, client) -> None:
    set_status(db_path, "underwriting")
    prepare(db_path)
    sign_in(client, "u-uw1")
    assert client.post(PAGE, data=DENY).status_code == 303


def counteroffer(db_path, client) -> None:
    set_status(db_path, "underwriting")
    office = client.post(
        f"/api/v1/applications/{APP}/organization",
        json={"originating_institution_id": INSTITUTION, "originating_office_id": OFFICE},
        headers={"X-LOS-User": "u-officer"},
    )
    assert office.status_code == 200, office.text
    record_atr_for_offer(Api(client, db_path), TERMS)
    prepare(db_path, g03=True)
    body = {
        "decision": "counteroffer",
        "risk_rating": 5,
        "reasons": ["repayment_capacity"],
        "counteroffer_terms": {REQUEST: TERMS},
        "counteroffer_expires_at": "2027-03-31",
    }
    answer = client.post(f"/api/v1/applications/{APP}/decision", json=body, headers={"X-LOS-User": "u-appr1"})
    assert answer.status_code == 200, answer.text


def notify(db_path, client) -> None:
    """Confirm the reasons as a second user and send the notice of action."""
    sign_in(client, "u-uw2")
    page = client.get(PAGE).text
    decision_id = page.split('name="decision_id" value="')[1].split('"')[0]
    assert client.post(f"{PAGE}/confirm-reasons", data={"decision_id": decision_id}).status_code == 303
    sign_in(client, "u-comp")
    sent = client.post(f"{PAGE}/send-notice", data={"decision_id": decision_id, "method": "us_mail"})
    assert sent.status_code == 303, sent.text


@pytest.mark.parametrize("status", STATUSES)
def test_each_status_has_clear_text_and_no_link_gives_403(client, db_path, user_with, status):
    standards(db_path, client)
    set_status(db_path, status)
    for role in PAGE_ROLES:
        sign_in(client, user_with(role))
        for link in links_of(check_page(client)):
            assert client.get(link).status_code != 403, (status, role, link)


@pytest.mark.parametrize("make", [deny, counteroffer])
def test_a_decision_on_file_has_clear_text(client, db_path, user_with, make):
    if make is deny:
        standards(db_path, client)
    make(db_path, client)
    for role in PAGE_ROLES:
        sign_in(client, user_with(role))
        page = check_page(client)
        assert "Delegated authority of the role" in visible_text(page), role
        assert "Check before the notice of action" in visible_text(page), role
        for link in links_of(page):
            assert client.get(link).status_code != 403, (role, link)


@pytest.mark.parametrize(
    "tax_id,amount",
    [("000-00-0640", None), ("000-00-0750", None), ("000-00-0700", None), ("000-00-0750", "300000.00"), (None, None)],
)
def test_the_scorecard_and_the_narrative_have_clear_text(client, db_path, user_with, tax_id, amount):
    if tax_id:
        set_fact(db_path, "party", PARTY, "tax_id", tax_id, "applicant_stated")
        body = {"permissible_purpose": "credit_transaction", "application_id": APP}
        path = f"/api/v1/parties/{PARTY}/credit-reports/pull"
        pulled = client.post(path, json=body, headers={"X-LOS-User": "u-officer"})
        assert pulled.status_code == 200, pulled.text
    if amount:
        set_fact(db_path, "credit_request", REQUEST, "requested_amount", amount, "applicant_stated")
    set_status(db_path, "underwriting")
    for role in PAGE_ROLES:
        sign_in(client, user_with(role))
        page = check_page(client)
        text = visible_text(page)
        assert "Scorecard" in text and "Credit narrative" in text, role
        assert "The recommendation is not a decision." in text, role
        for link in links_of(page):
            assert client.get(link).status_code != 403, (role, link)
    sign_in(client, "u-uw1")
    refused = client.post(f"{PAGE}/scored", data={"decision": "counteroffer", "risk_rating": "5"})
    assert refused.status_code == 422, refused.text
    assert screen_problems(refused.text) == []


def test_the_decision_on_file_names_the_person_who_decided(client, db_path):
    deny(db_path, client)
    sign_in(client, "u-officer")
    text = visible_text(check_page(client))
    name = client.get("/api/v1/users/u-uw1").json()["display_name"]
    assert re.search(rf"Decided by\n{re.escape(name)}", text)
    assert "u-uw1" not in text


def test_a_sent_notice_and_a_credit_review_have_clear_text(client, db_path, user_with):
    deny(db_path, client)
    notify(db_path, client)
    check_page(client)
    sign_in(client, "u-officer")
    assert client.post(f"{PAGE}/notice-receipt", data={"received_on": "2027-03-02"}).status_code == 303
    check_page(client)
    asked = client.post(f"/applications/{APP}/review/request", data={"received_on": "2027-03-03"})
    assert asked.status_code == 303, asked.text
    for role in PAGE_ROLES:
        sign_in(client, user_with(role))
        check_page(client)


@pytest.mark.parametrize(
    "status,role,acts",
    [
        (
            "underwriting",
            "underwriter",
            {"underwriting/standards", "underwriting/exceptions", "underwriting/narrative", "decision"},
        ),
        ("underwriting", "loan_officer", set()),
        ("underwriting", "examiner", set()),
        ("approved", "underwriter", set()),
        ("denied", "underwriter", set()),
        ("denied", "loan_officer", {"review/request"}),
        (
            "under_review",
            "loan_officer",
            {"review/evaluation", "review/evaluation/list-sent", "review/evaluation/engaged"},
        ),
        ("under_review", "approver", {"review/committee", "review/decision"}),
        ("withdrawn", "approver", set()),
    ],
)
def test_an_act_shows_only_to_a_role_that_may_do_it(client, db_path, user_with, status, role, acts):
    standards(db_path, client)
    set_status(db_path, status)
    if status == "underwriting" and role in ("underwriter", "loan_officer"):
        assign_office_api(Api(client, db_path), APP)
    sign_in(client, user_with(role))
    page = check_page(client)
    assert acts_of(page) == acts
    if status == "denied" and role == "underwriter":
        assert "Only these roles can record the request for review" in visible_text(page)


def test_the_answer_of_the_applicant_is_for_the_loan_officer(client, db_path, user_with):
    deny(db_path, client)
    set_status(db_path, "approved")
    sign_in(client, user_with("loan_officer"))
    assert {"decision/commitment/accept", "decision/commitment/not-accepted"} <= acts_of(check_page(client))
    sign_in(client, user_with("approver"))
    page = check_page(client)
    assert not any("commitment" in act for act in acts_of(page))
    assert "Only these roles can record the answer of the applicant" in visible_text(page)


def test_the_decider_does_not_confirm_the_reasons(client, db_path):
    deny(db_path, client)
    page = check_page(client)
    assert "decision/confirm-reasons" not in acts_of(page)
    assert "A person who did not make the decision must confirm the reasons." in visible_text(page)
    sign_in(client, "u-uw2")
    assert "decision/confirm-reasons" in acts_of(check_page(client))


def test_a_refused_decision_has_clear_text(client, db_path):
    set_status(db_path, "underwriting")
    sign_in(client, "u-uw1")
    blocked = client.post(PAGE, data={"decision": "approve", "risk_rating": "5"})
    assert blocked.status_code == 409
    assert screen_problems(blocked.text) == []
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "2000000.00", "applicant_stated")
    refused = client.post(PAGE, data=DENY)
    assert refused.status_code == 403
    assert screen_problems(refused.text) == []


def test_the_compensating_control_takes_users_from_lists_and_needs_no_typed_id(client, db_path):
    set_status(db_path, "underwriting")
    set_fact(db_path, "credit_request", REQUEST, "requested_amount", "10000.00", "applicant_stated")
    prepare(db_path)
    rt = runtime(db_path)
    try:
        rt.conn.execute(
            "INSERT INTO financial_statement (id, party_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            ("d02-control-fs", PARTY, "2027-03-01T09:00:00-07:00", "u-uw1"),
        )
        rt.conn.execute(
            "INSERT INTO income_line (id, financial_statement_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            ("d02-control-income", "d02-control-fs", "2027-03-01T09:00:00-07:00", "u-uw1"),
        )
        rt.store.set(
            "income_line",
            "d02-control-income",
            "amount",
            "90000.00",
            source="applicant_stated",
            collected_by="u-uw1",
            change_reason="D02 fictional test",
        )
        rt.conn.commit()
    finally:
        rt.conn.close()
    sign_in(client, "u-uw1")
    refused = client.post(PAGE, data=DENY).text
    assert re.search(r'<select id="first_users" name="first_users" multiple', refused)
    assert '<select id="second_user" name="second_user"' in refused
    asked = client.post(
        f"{PAGE}/compensating-control",
        data={
            "pair": "enter_facts_vs_approve",
            "reason": "One person was on duty.",
            "first_users": ["u-officer", "u-uw2"],
            "second_user": "u-uw1",
        },
    )
    assert asked.status_code == 303, asked.text
    address = asked.headers["location"]
    assert "control_request=" in address
    assert "Send this link" in visible_text(check_page(client, address))
    sign_in(client, "u-comp")
    page = check_page(client, address)
    assert re.search(r'<input type="hidden" id="request_id" name="request_id" value="\w+"', page)
    request_id = address.split("control_request=")[1]
    approved = client.post(f"{PAGE}/compensating-control/approve", data={"request_id": request_id})
    assert approved.status_code == 303, approved.text
    check_page(client)
