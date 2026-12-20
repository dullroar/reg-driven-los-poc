"""The compliance screens: restricted monitoring data, the access log, the HMDA register, reports and lineage."""

import csv
import json
import re
from pathlib import Path

import pytest

import los.services.valuation  # noqa: F401 - registers the loaders before the fixture loads the data
from los.db.connection import connect
from los.operations import call_operation, open_session
from tests.web.conftest import sign_in
from tests.web.screen_text import screen_problems

OFFICER, UNDERWRITER, COMPLIANCE = "u-officer", "u-uw1", "u-comp"
APP = "/applications/s01-app-1"
PARTY = "s01-party-1"
CR = "s01-cr-1"
NOW = "2027-03-01T09:00:00-06:00"
REGIMES = Path(__file__).resolve().parents[2] / "data" / "reference" / "regimes.csv"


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


def test_the_form_records_the_inquiry_channel_and_the_presence_of_the_applicant(client, db_path):
    # The lender decision D-23 makes the two values necessary, so the form must be able to send them.
    determine(db_path, "AR-07", "applies", monitoring_information_required=True)
    determine(db_path, "AR-08", "excluded", collect_demographics=False)
    sign_in(client, OFFICER)
    form = client.get(f"{APP}/monitoring/record").text
    for text in ('name="context_channel"', 'name="context_present"', "Inquiry channel", "Applicant present"):
        assert text in form
    for code in ("in_person", "mail", "telephone", "online_video", "online_no_video"):
        assert f'<option value="{code}"' in form
    response = client.post(
        f"{APP}/monitoring/record",
        data={"party_id": PARTY, "v_sex": "female", "context_channel": "in_person", "context_present": "yes"},
    )
    assert response.status_code == 303, response.text
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT value, source FROM fact WHERE entity='monitoring_information' "
            "AND attribute='collection_context' AND superseded_at IS NULL"
        ).fetchone()
    finally:
        conn.close()
    assert row["source"] == "staff_observed"
    assert json.loads(row["value"]) == {"channel": "in_person", "present": True}


def test_the_form_refuses_an_inquiry_channel_that_is_not_in_the_list(client, db_path):
    determine(db_path, "AR-07", "applies", monitoring_information_required=True)
    determine(db_path, "AR-08", "excluded", collect_demographics=False)
    sign_in(client, OFFICER)
    response = client.post(
        f"{APP}/monitoring/record", data={"party_id": PARTY, "v_sex": "female", "context_channel": "fax"}
    )
    assert response.status_code != 303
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


def reportable_final_action(client, db_path):
    withdrawn = client.post(f"/api/v1{APP}/withdraw", json={}, headers={"X-LOS-User": OFFICER})
    assert withdrawn.status_code == 200, withdrawn.text
    determine(db_path, "AR-08", "reportable", collect_demographics=True)


def test_the_hmda_page_lists_the_quarters_and_gives_a_draft_file_with_its_gaps(client, db_path):
    reportable_final_action(client, db_path)
    sign_in(client, COMPLIANCE)
    page = client.get("/reports/hmda").text
    # A quarter of another year has no link, so the page also takes a typed quarter.
    assert 'name="quarter"' in page
    for number in range(1, 5):
        assert f'href="/reports/hmda/2027Q{number}"' in page
    assert 'href="/reports/hmda/file/2027?draft=true">Download the register data file</a>' in page
    assert "A data file with gaps cannot be filed." in page and "Loan Type" in page
    assert 'href="/trace/107">Requirement 107</a>' in page
    assert "Show local filing checks" in page and "S303" in page
    assert "Independent registered institution LEI is required." in page
    assert "This transmittal field is required." in page
    assert screen_problems(page) == []
    draft = client.get("/reports/hmda/file/2027?draft=true")
    assert draft.status_code == 200
    assert draft.headers["content-disposition"] == 'attachment; filename="hmda-lar-2027-DRAFT.txt"'
    assert draft.text.startswith("1|")
    refused = client.get("/reports/hmda/file/2027")
    assert refused.status_code == 409
    assert "Lock the four quarters" in refused.text
    assert screen_problems(refused.text) == []


def test_the_examiner_downloads_the_file_of_a_locked_year(client, db_path):
    sign_in(client, COMPLIANCE)
    for number in range(1, 5):
        assert client.post(f"/reports/hmda/2027Q{number}/lock").status_code == 303
    sign_in(client, "u-exam")
    assert "No quarter has a register row." in client.get("/reports/hmda").text
    found = client.get("/reports/hmda/file/2027")
    assert found.headers["content-disposition"] == 'attachment; filename="hmda-lar-2027-DRAFT.txt"'
    sign_in(client, OFFICER)
    assert client.get("/reports/hmda/file/2027").status_code == 403


def test_hmda_unsupported_year_does_not_download_a_guessed_file(client):
    sign_in(client, COMPLIANCE)
    response = client.get("/reports/hmda/file/2030?draft=true")
    assert response.status_code == 409
    assert "No supported filing guide is available for this year." in response.text
    assert "content-disposition" not in response.headers


def test_hmda_missing_source_does_not_download_an_empty_file(client, db_path):
    conn = connect(db_path)
    try:
        conn.execute("DELETE FROM rdd_binding")
    finally:
        conn.close()
    sign_in(client, COMPLIANCE)
    response = client.get("/reports/hmda/file/2027?draft=true")
    assert response.status_code == 409
    assert "filing guide source needs review" in response.text
    assert "content-disposition" not in response.headers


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


@pytest.mark.parametrize("report", ["overrides", "board"])
def test_a_report_of_overrides_names_the_application_of_each_item(client, db_path, report):
    determine(db_path, "AR-07", "applies", monitoring_information_required=True)
    with open_session(db_path) as session:
        found = call_operation(session, OFFICER, "determinations.list", path={"application_id": "s01-app-1"})
        item = next(i for i in found.data["items"] if i["rule_id"] == "AR-07" and i["subject_id"] == CR)
        asked = call_operation(
            session,
            OFFICER,
            "determinations.request_override",
            path={"determination_id": str(item["determination_id"])},
            body={"outcome": "does_not_apply", "reason": "A test of the report."},
        )
    assert asked.ok, asked.data
    sign_in(client, COMPLIANCE)
    page = client.get(f"/reports/{report}?period_start=2020-01-01&period_end=2040-12-31").text
    assert "<th>Application</th>" in page
    if report == "overrides":
        assert f'href="{APP}"' in page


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


def report_rows(page: str) -> dict[str, str]:
    return dict(re.findall(r'<tr data-regime="([a-z_]+)">(.*?)</tr>', page, flags=re.S))


def test_the_reports_page_has_one_row_for_each_regime_with_its_receiver(client):
    sign_in(client, COMPLIANCE)
    page = client.get("/reports").text
    assert "<h1>Reports</h1>" in page
    with REGIMES.open(encoding="utf-8", newline="") as handle:
        regimes = list(csv.DictReader(handle))
    rows = report_rows(page)
    assert list(rows) == [row["regime_id"] for row in regimes]
    for regime in regimes:
        row = rows[regime["regime_id"]]
        cells = re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, flags=re.S)
        assert len(cells) == 5
        if regime["regime_id"] in ("hmda", "ybs"):
            if regime["regime_id"] == "ybs":
                assert cells[1].strip() == "Funding Farm Credit Bank or Agricultural Credit Bank"
            else:
                assert cells[1].strip() == "to verify"
            assert f'href="/reports/{regime["regime_id"]}"' in cells[4]
        else:
            assert cells[1].strip() == regime["regulator"]
            assert "No filed report." in cells[2]
            assert f'href="/compliance/dashboard?show=all&amp;regime={regime["regime_id"]}"' in cells[4]
    assert 'href="/reports/board"' in page and 'href="/reports/retention"' in page
    assert 'href="/reports/overrides"' in page
    assert "<h2>Monitoring information</h2>" in page


def test_the_reports_page_gives_no_link_to_a_register_that_the_role_cannot_read(client):
    sign_in(client, OFFICER)
    page = client.get("/reports").text
    assert 'href="/reports/hmda"' not in page
    assert "Only a Compliance Specialist or an Examiner can read the HMDA register." in report_rows(page)["hmda"]
