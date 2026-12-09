"""The credit reports of a party on the screens: the list, the pull from the simulated bureau, and entry by hand."""

import re

import pytest

from tests.api.test_decisions import APP, PARTY, set_fact, set_status
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems, visible_text

OFFICER, CSR, UW1, EXAM = "u-officer", "u-csr", "u-uw1", "u-exam"
OVERVIEW = f"/applications/{APP}"
PAGE = f"{OVERVIEW}/parties/{PARTY}/credit-reports"
HAND = f"{OVERVIEW}/add/party/{PARTY}/credit_report"
BUREAU = "Dewey, Scorem & Howe Credit Bureau (fictional)"
PURPOSE = {"v_permissible_purpose": "credit_transaction"}


def give_tax_id(db_path, tax_id: str = "000-00-0720") -> None:
    set_fact(db_path, "party", PARTY, "tax_id", tax_id, "applicant_stated")


def read(client, url: str = PAGE) -> str:
    page = client.get(url)
    assert page.status_code == 200, page.text
    assert screen_problems(page.text) == [], url
    return page.text


def test_the_row_of_a_person_links_to_the_credit_reports(client):
    sign_in(client, OFFICER)
    page = read(client, OVERVIEW)
    assert f'href="{PAGE}"' in page and "Credit reports" in visible_text(page)
    assert HAND not in page


@pytest.mark.spec("020", "171", "172")
@pytest.mark.parametrize("user", [OFFICER, CSR])
def test_a_user_gets_a_report_on_the_screen_and_sees_the_score(client, db_path, user):
    give_tax_id(db_path)
    sign_in(client, user)
    before = visible_text(read(client))
    assert "No credit report is on record." in before and "The bureau is a simulator" in before
    assert "300 to 850" in before
    pulled = client.post(PAGE, data=PURPOSE)
    assert pulled.status_code == 303, pulled.text
    assert pulled.headers["location"] == PAGE
    text = visible_text(read(client))
    assert "The credit report was received. The score is 720." in text
    for words in (
        BUREAU,
        "2027-03-01",
        "Credit transaction",
        "720 (range 300 to 850)",
        "DSH Score",
        "Used in a decision",
        "Used in the pricing",
        "Not known",
    ):
        assert words in text, words
    assert len(re.findall(r'<li class="factor">', client.get(PAGE).text)) == 4


@pytest.mark.spec("173", "174")
def test_the_page_says_if_a_report_was_used(client, db_path):
    give_tax_id(db_path)
    sign_in(client, OFFICER)
    assert client.post(PAGE, data=PURPOSE).status_code == 303
    report = client.get(f"/api/v1/parties/{PARTY}/credit-reports", headers={"X-LOS-User": OFFICER}).json()
    report_id = report["items"][0]["credit_report_id"]
    set_fact(db_path, "credit_report", report_id, "used_in_decision", True, "system_derived")
    set_fact(db_path, "credit_report", report_id, "used_in_pricing", False, "system_derived")
    text = visible_text(read(client))
    assert "Used in a decision\nYes" in text and "Used in the pricing\nNo" in text


@pytest.mark.parametrize("user,by_hand", [(UW1, True), (EXAM, False)])
def test_a_role_that_cannot_get_a_report_reads_the_reports(client, db_path, user, by_hand):
    give_tax_id(db_path)
    sign_in(client, OFFICER)
    assert client.post(PAGE, data=PURPOSE).status_code == 303
    sign_in(client, user)
    assert f'href="{PAGE}"' in read(client, OVERVIEW)
    page = read(client)
    assert BUREAU in visible_text(page)
    assert 'name="v_permissible_purpose"' not in page
    assert "Only a Loan Officer or a Customer Service Representative can get a credit report." in visible_text(page)
    assert (HAND in page) is by_hand
    assert client.post(PAGE, data=PURPOSE).status_code == 403


def test_a_final_application_has_no_act_on_the_page(client, db_path):
    set_status(db_path, "withdrawn")
    sign_in(client, OFFICER)
    page = read(client)
    assert 'name="v_permissible_purpose"' not in page and HAND not in page
    assert "This application has a final status." in visible_text(page)


def test_a_refused_pull_says_what_to_do(client, db_path):
    give_tax_id(db_path)
    sign_in(client, OFFICER)
    refused = client.post(PAGE, data={"v_permissible_purpose": ""})
    assert refused.status_code in (400, 422), refused.text
    assert "Permissible purpose: select a value" in visible_text(refused.text)
    assert screen_problems(refused.text) == []
    assert "No credit report is on record." in visible_text(refused.text)


def test_a_party_that_is_not_on_the_application_has_no_page(client):
    sign_in(client, OFFICER)
    assert client.get(f"{OVERVIEW}/parties/inst-party-appraiser/credit-reports").status_code == 404


def test_a_report_from_another_source_is_recorded_by_hand(client):
    sign_in(client, OFFICER)
    assert f'href="{HAND}"' in read(client)
    form = read(client, HAND)
    assert "Record a report by hand" in visible_text(form)
    assert '<option value="third_party" selected>' in form
    assert '<option value="applicant_stated" selected>' not in form
    saved = client.post(HAND, data={"v_cra_name": "Example Report Company", "source": "third_party"})
    assert saved.status_code == 303, saved.text
    assert saved.headers["location"] == PAGE
    text = visible_text(read(client))
    assert "Example Report Company" in text and "Example Report Company (fictional)" not in text
    assert "No score is on record for this report." in text
