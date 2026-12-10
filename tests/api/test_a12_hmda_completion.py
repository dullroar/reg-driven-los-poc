"""A12 red tests: local evidence recording, never external transmission."""

import json

import pytest

import los.services.valuation  # noqa: F401
from tests.api.test_reports import COMPLIANCE, CR, OFFICER, determine, sql, take_action

APP = "s01-app-1"
ADMIN = "u-admin"


def move(api, now):
    response = api.post("/clock", {"now": now}, ADMIN)
    assert response.status_code == 200, response.text


def persisted_row(api, build_at):
    take_action(api)  # Actual withdrawal sets action and date in state transition.
    determine(api, "AR-08", "reportable", collect_demographics=True)
    move(api, build_at)
    response = api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE)
    assert response.status_code == 200 and response.json()["row_count"] == 1, response.text
    row = sql(
        api,
        'SELECT "row",built_at FROM hmda_register_row WHERE credit_request_id=? AND quarter=?',
        (CR, "2027Q1"),
        fetch=True,
    )[0]
    assert json.loads(row["row"])["action_taken"] == "withdrawn"
    assert sql(
        api, "SELECT 1 FROM hmda_register_lineage WHERE credit_request_id=? AND quarter=?", (CR, "2027Q1"), fetch=True
    )
    return row


def deadline(api, rule):
    return sql(
        api,
        "SELECT status,due_at,satisfied_by_event_id,subject_id FROM deadline "
        "WHERE application_id=? AND deadline_rule_id=? AND class='M' ORDER BY deadline_id DESC",
        (APP, rule),
        fetch=True,
    )


@pytest.mark.parametrize(
    "build_at,expected", [("2027-04-29T09:00:00-06:00", "met"), ("2027-05-02T09:00:00-06:00", "missed")]
)
def test_hmda_completion_recorded_row_uses_real_quarter_and_record_time(api, build_at, expected):
    persisted_row(api, build_at)
    response = api.post("/reports/hmda/2027Q1/recorded-rows", {"credit_request_id": CR}, COMPLIANCE)
    assert response.status_code == 200, response.text
    rows = deadline(api, "DL-31")
    assert len(rows) == 1
    assert rows[0]["status"] == expected and rows[0]["due_at"].startswith("2027-04-30")
    assert rows[0]["subject_id"] == CR and rows[0]["satisfied_by_event_id"] is not None
    wrong = api.post("/reports/hmda/2027Q2/recorded-rows", {"credit_request_id": CR}, COMPLIANCE)
    assert wrong.status_code in (404, 409, 422)


@pytest.mark.parametrize(
    "submitted_at,expected", [("2027-02-26T09:00:00-06:00", "met"), ("2027-03-02T09:00:00-06:00", "missed")]
)
def test_hmda_completion_external_submission_is_year_scoped(api, submitted_at, expected):
    move(api, "2027-03-03T09:00:00-06:00")
    body = {
        "submitted_at": submitted_at,
        "issuing_agency": "Fictional regulator",
        "acknowledgment": "DEMO-2026-ACK",
        "certifier": "Fictional certifier",
        "supporting_document": "Demo acknowledgment",
    }
    response = api.post("/reports/hmda/2026/external-submission", body, COMPLIANCE)
    assert response.status_code == 200, response.text
    assert response.json()["year"] == 2026
    assert response.json()["status"] == expected
    wrong = api.post("/reports/hmda/2027/external-submission", body, COMPLIANCE)
    assert wrong.status_code in (409, 422)
    assert api.post("/reports/hmda/2026/external-submission", body, OFFICER).status_code == 403
