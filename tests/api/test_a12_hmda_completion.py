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
@pytest.mark.spec("AT-38")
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
@pytest.mark.spec("AT-38")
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


def test_hmda_completion_annual_projection_matches_only_reporting_year(api):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from los.clock import INSTITUTION_ZONE, FixedClock
    from los.runtime import close_runtime, open_runtime
    from los.workflow.events import record_event
    from tests.api.conftest import REFERENCE_DIR

    determine(api, "AR-08", "reportable", collect_demographics=True)
    rt = open_runtime(
        api.db,
        clock=FixedClock(datetime(2027, 3, 3, 9, tzinfo=ZoneInfo(INSTITUTION_ZONE))),
        reference_dir=REFERENCE_DIR,
    )
    try:
        for year in (2025, 2026):
            record_event(
                rt,
                APP,
                "reporting_year_ended",
                by=OFFICER,
                occurred_at=datetime(year, 12, 31, 12, tzinfo=ZoneInfo(INSTITUTION_ZONE)),
            )
    finally:
        close_runtime(rt)
    move(api, "2027-03-03T09:00:00-06:00")
    body = {
        "submitted_at": "2027-02-26T09:00:00-06:00",
        "issuing_agency": "Fictional regulator",
        "acknowledgment": "DEMO-2026-ACK",
        "certifier": "Fictional certifier",
        "supporting_document": "Demo acknowledgment",
    }
    result = api.post("/reports/hmda/2026/external-submission", body, COMPLIANCE)
    assert result.status_code == 200, result.text
    rows = sql(
        api,
        "SELECT d.status, d.due_at, d.satisfied_by_event_id, e.occurred_at FROM deadline d "
        "JOIN event e ON e.event_id=d.trigger_event_id WHERE d.deadline_rule_id='DL-32' "
        "AND d.class='M' ORDER BY e.occurred_at",
        fetch=True,
    )
    assert len(rows) == 2
    assert rows[0]["satisfied_by_event_id"] is None
    assert rows[1]["due_at"] == "2027-03-01" and rows[1]["satisfied_by_event_id"] is not None
    assert rows[1]["status"] == "met"
    assert api.post("/reports/hmda/2026/external-submission", body, COMPLIANCE).status_code == 200
    assert len(sql(api, "SELECT 1 FROM event WHERE event_type='annual_register_submitted'", fetch=True)) == 1


@pytest.mark.operation("hmda.record_row_evidence")
def test_hmda_completion_row_needs_real_row_and_matching_action(api):
    take_action(api)
    determine(api, "AR-08", "reportable", collect_demographics=True)
    path = "/reports/hmda/2027Q1/recorded-rows"
    body = {"credit_request_id": CR}
    assert api.get("/reports/hmda/2027Q1", COMPLIANCE).status_code == 200
    assert api.post(path, body, COMPLIANCE).status_code == 409
    assert api.post(path, body, OFFICER).status_code == 403
    assert not sql(api, "SELECT 1 FROM event WHERE event_type='register_row_recorded'", fetch=True)
    assert api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE).status_code == 200
    assert api.post(path, body, COMPLIANCE).status_code == 200
    assert api.post(path, body, COMPLIANCE).status_code == 200
    assert len(sql(api, "SELECT 1 FROM event WHERE event_type='register_row_recorded'", fetch=True)) == 1


@pytest.mark.operation("hmda.record_external_submission")
def test_hmda_completion_annual_requires_proof_and_cannot_be_replaced(api):
    move(api, "2027-03-03T09:00:00-06:00")
    path = "/reports/hmda/2026/external-submission"
    body = {
        "submitted_at": "2027-02-26T09:00:00-06:00",
        "issuing_agency": "Fictional regulator",
        "acknowledgment": "DEMO-2026-ACK",
        "certifier": "Fictional certifier",
        "supporting_document": "Demo acknowledgment",
    }
    for field in body:
        assert api.post(path, {**body, field: ""}, COMPLIANCE).status_code == 422
    assert api.post(path, body, COMPLIANCE).status_code == 200
    assert api.post(path, {**body, "acknowledgment": "different"}, COMPLIANCE).status_code == 409
    assert len(sql(api, "SELECT 1 FROM hmda_external_submission", fetch=True)) == 1


@pytest.mark.operation("hmda.external_submission")
def test_hmda_completion_existing_annual_proof_applies_to_later_occurrence(api):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from los.clock import INSTITUTION_ZONE, FixedClock
    from los.runtime import close_runtime, open_runtime
    from los.workflow.events import record_event
    from tests.api.conftest import REFERENCE_DIR

    determine(api, "AR-08", "reportable", collect_demographics=True)
    move(api, "2027-03-03T09:00:00-06:00")
    body = {
        "submitted_at": "2027-02-26T09:00:00-06:00",
        "issuing_agency": "Fictional regulator",
        "acknowledgment": "DEMO-2026-ACK",
        "certifier": "Fictional certifier",
        "supporting_document": "Demo acknowledgment",
    }
    assert api.post("/reports/hmda/2026/external-submission", body, COMPLIANCE).status_code == 200
    rt = open_runtime(
        api.db,
        clock=FixedClock(datetime(2027, 3, 3, 9, tzinfo=ZoneInfo(INSTITUTION_ZONE))),
        reference_dir=REFERENCE_DIR,
    )
    try:
        record_event(
            rt,
            APP,
            "reporting_year_ended",
            by=OFFICER,
            occurred_at=datetime(2026, 12, 31, 12, tzinfo=ZoneInfo(INSTITUTION_ZONE)),
        )
    finally:
        close_runtime(rt)
    rows = deadline(api, "DL-32")
    assert len(rows) == 1 and rows[0]["status"] == "met" and rows[0]["satisfied_by_event_id"] is not None
    response = api.get("/reports/hmda/2026/external-submission", "u-exam")
    assert response.status_code == 200 and response.json()["submission"]["acknowledgment"] == "DEMO-2026-ACK"
