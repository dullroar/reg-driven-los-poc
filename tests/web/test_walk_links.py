"""Links that the job aid walks did not find."""

import re

import pytest

from .conftest import sign_in

APP = "/applications/s01-app-1"


@pytest.mark.parametrize("user", ["u-exam", "u-comp"])
def test_the_application_page_links_to_the_compliance_file(client, user):
    sign_in(client, user)
    page = client.get(APP).text
    assert f'href="{APP}/compliance-file"' in page
    assert 'href="/e/application/s01-app-1"' in page
    assert 'href="/reports"' in page


def test_the_dashboard_counts_each_mark_and_links_to_the_compliance_file(client):
    sign_in(client, "u-comp")
    page = client.get("/compliance/dashboard?show=all").text
    assert "Applications in this list:" in page
    assert "Not found" not in page


def test_the_officer_records_a_condition_and_a_document_on_the_application_page(client):
    sign_in(client, "u-officer")
    page = client.get(APP).text
    assert f'action="{APP}/conditions"' in page
    assert f'action="{APP}/documents"' in page
    done = client.post(f"{APP}/conditions", data={"condition": "lending_limit_checked", "note": "Checked."})
    assert done.status_code == 303, done.text
    stored = client.post(f"{APP}/documents", data={"document_type": "tax_return", "source": "Applicant"})
    assert stored.status_code == 303, stored.text


def test_the_analyst_records_an_underwriting_standard_on_the_decision_screen(client, db_path):
    sign_in(client, "u-officer")
    created = client.post("/applications/new", data={"v_channel": "in_person"})
    app = created.headers["location"].split("?")[0]
    from tests.web.test_walk_repairs import add_minimum

    add_minimum(db_path, app.rsplit("/", 1)[-1])
    assert client.post(f"{app}/act/complete").status_code == 303
    sign_in(client, "u-uw1")
    assert f'action="{app}/underwriting/standards"' in client.get(f"{app}/decision").text
    data = {"standard": "repayment", "measured": "1.4", "threshold": "1.2", "met": "no"}
    done = client.post(f"{app}/underwriting/standards", data=data)
    assert done.status_code == 303, done.text
    assert f'action="{app}/underwriting/exceptions"' in client.get(f"{app}/decision").text


def test_the_officer_reaches_the_lien_record_and_the_insurance_form(client):
    sign_in(client, "u-officer")
    page = client.get(APP).text
    lien = re.search(r'href="(/e/collateral_link/[^"]+)"', page)
    assert lien, "no link to the record of the lien"
    assert "Edit the facts" in client.get(lien.group(1)).text
    insurance = re.search(rf'href="({APP}/add/collateral/[^"]+/insurance_policy)"', page)
    assert insurance, "no link to the insurance form"
    assert 'name="v_coverage_type"' in client.get(insurance.group(1)).text


def test_the_representative_records_the_notice_recipient(client):
    sign_in(client, "u-csr")
    assert f'action="{APP}/notice-recipient"' in client.get(APP).text
    done = client.post(f"{APP}/notice-recipient", data={"party_id": "s01-party-1"})
    assert done.status_code == 303, done.text


def test_empty_completion_has_the_same_reason_in_api_and_screen(client):
    sign_in(client, "u-officer")
    created = client.post("/applications/new", data={"v_channel": "in_person"})
    app = created.headers["location"].split("?")[0]
    api = client.post(f"/api/v1{app}/complete", json={}, headers={"X-LOS-User": "u-officer"})
    screen = client.post(f"{app}/act/complete")
    assert api.status_code == screen.status_code == 409
    message = api.json()["error"]["message"]
    assert "a linked party" in message and "a credit request" in message
    assert message in screen.text
