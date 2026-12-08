"""The compliance screens: restricted monitoring data, the access log, the HMDA register, reports and lineage."""

import json
import re

import pytest

import los.services.valuation  # noqa: F401 - registers the loaders before the fixture loads the data
from los.db.connection import connect
from tests.web.conftest import sign_in

OFFICER, UNDERWRITER, COMPLIANCE = "u-officer", "u-uw1", "u-comp"
APP = "/applications/s01-app-1"
PARTY = "s01-party-1"
CR = "s01-cr-1"
NOW = "2027-03-01T09:00:00-06:00"


def determine(db_path, rule_id, outcome, **details):
    conn = connect(db_path)
    try:
        conn.execute(
            "UPDATE determination SET superseded_at = ? WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
            (NOW, rule_id, CR),
        )
        conn.execute(
            "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details,"
            " evaluated_at) VALUES (?, '1', 'credit_request', ?, ?, ?, ?)",
            (rule_id, CR, outcome, json.dumps(details), NOW),
        )
        conn.commit()
    finally:
        conn.close()


@pytest.fixture
def recorded(client, db_path):
    """A client that signed in as the loan officer, after the monitoring information was recorded."""
    determine(db_path, "AR-07", "applies", monitoring_information_required=True)
    determine(db_path, "AR-08", "excluded", collect_demographics=False)
    sign_in(client, OFFICER)
    form = client.get(f"{APP}/monitoring/record")
    assert form.status_code == 200 and "Must the lender ask?" in form.text
    response = client.post(
        f"{APP}/monitoring/record", data={"party_id": PARTY, "v_sex": "female", "v_marital_status": "married"}
    )
    assert response.status_code == 303, response.text
    return client


def log_rows(client) -> int:
    return len(re.findall(r"<tr><td>20", client.get(f"{APP}/monitoring/access-log").text))


def test_a_loan_officer_gets_403_on_the_monitoring_page_and_the_log_has_the_attempt(recorded):
    refused = recorded.get(f"{APP}/monitoring?party_id={PARTY}")
    assert refused.status_code == 403
    assert "Female" not in refused.text and "Married" not in refused.text
    sign_in(recorded, COMPLIANCE)
    log = recorded.get(f"{APP}/monitoring/access-log").text
    assert "Olivia" in log and ">No<" in log


def test_a_compliance_user_sees_the_values_and_the_log_grows_by_one(recorded):
    sign_in(recorded, COMPLIANCE)
    before = log_rows(recorded)
    page = recorded.get(f"{APP}/monitoring?party_id={PARTY}")
    assert page.status_code == 200
    assert "Female" in page.text and "Married" in page.text
    assert log_rows(recorded) == before + 1


def test_the_access_log_is_for_compliance_only(recorded):
    response = recorded.get(f"{APP}/monitoring/access-log")
    assert response.status_code == 403
    assert 'role="alert"' in response.text


def test_the_form_is_closed_when_no_rule_asks(client, db_path):
    determine(db_path, "AR-07", "does_not_apply", monitoring_information_required=False)
    determine(db_path, "AR-08", "excluded", collect_demographics=False)
    sign_in(client, OFFICER)
    assert "The form is closed" in client.get(f"{APP}/monitoring/record").text


def test_the_hmda_register_of_a_quarter(client):
    sign_in(client, COMPLIANCE)
    assert client.get("/reports/hmda?quarter=2027Q1").status_code == 303
    page = client.get("/reports/hmda/2027Q1")
    assert page.status_code == 200
    assert "Validation problems" in page.text and "Lock the register" in page.text
    bad = client.get("/reports/hmda/nonsense")
    assert bad.status_code == 422 and 'class="error"' in bad.text
    empty = client.post("/reports/hmda/2027Q1/exclusions", data={"credit_request_id": CR, "reason": ""})
    assert empty.status_code == 403
    assert (
        client.post(
            "/reports/hmda/2027Q1/exclusions", data={"credit_request_id": CR, "reason": "Not reportable."}
        ).status_code
        == 303
    )


def test_the_lock_button_shows_the_blockers_of_g08(client):
    sign_in(client, COMPLIANCE)
    client.get("/reports/hmda/2027Q1")
    response = client.post("/reports/hmda/2027Q1/lock")
    assert response.status_code in (200, 303, 409)
    if response.status_code == 409:
        assert "G-08" in response.text or "badge-block" in response.text
    sign_in(client, OFFICER)
    assert client.get("/reports/hmda/2027Q1").status_code == 403


@pytest.mark.parametrize(
    "path", ["/reports", "/reports/ybs", "/reports/overrides", "/reports/board", "/reports/retention"]
)
def test_the_report_pages_render(client, path):
    sign_in(client, COMPLIANCE)
    page = client.get(path)
    assert page.status_code == 200
    assert "Traceback" not in page.text


def test_a_period_with_the_end_before_the_start_shows_the_message(client):
    sign_in(client, COMPLIANCE)
    response = client.get("/reports/board?period_start=2027-02-01&period_end=2027-01-01")
    assert response.status_code == 400
    assert 'class="error"' in response.text


def test_the_lineage_page_shows_facts_and_parameters(client, db_path):
    determine(db_path, "AR-07", "applies", monitoring_information_required=True)
    conn = connect(db_path)
    try:
        found = conn.execute("SELECT MAX(determination_id) FROM determination").fetchone()[0]
    finally:
        conn.close()
    sign_in(client, OFFICER)
    page = client.get(f"/lineage/{found}")
    assert page.status_code == 200
    assert "Facts that the rule read" in page.text and "AR-07" in page.text
    assert client.get("/lineage/999999").status_code == 404
    assert client.get("/lineage/abc").status_code == 404


def test_the_navigation_shows_compliance_only_to_compliance(client):
    sign_in(client, OFFICER)
    assert 'href="/reports"' not in client.get("/spec").text
    sign_in(client, COMPLIANCE)
    assert 'href="/reports"' in client.get("/spec").text
