"""Institution-year events, quarter lineage and annual drafts remain separate."""

import json

from tests.api.test_rdd_originator import setup_register, stored
from tests.api.test_rdd_year_end import read, run, scope, setup_institutions
from tests.api.test_reports import COMPLIANCE, sql


def test_two_daily_runs_preserve_year_scope_and_quarter_annual_lineage(api, catalog):
    setup_institutions(api)
    for institution, year, state in (
        ("fixture-one", 2025, "reporter"),
        ("fixture-one", 2026, "reporter"),
        ("fixture-one", 2027, "reporter"),
        ("fixture-no", 2026, "nonreporter"),
        ("fixture-unknown", 2026, "unknown"),
    ):
        response = scope(api, institution, year, state)
        assert response.status_code == 200, response.text
    setup_register(api, catalog, locked=True)
    locked_before = stored(api)
    assert api.get("/reports/hmda-file/2027", COMPLIANCE).status_code == 409
    draft_before = api.get("/reports/hmda-file/2027", COMPLIANCE, draft="true").json()
    assert draft_before["draft"] and not draft_before["locked"] and draft_before["line_count"] == 2
    quarter = api.get("/reports/hmda/2027Q1", COMPLIANCE).json()
    assert quarter["locked"] and len(quarter["rows"]) == 1
    assert api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE).status_code == 403
    assert run(api, "2028-01-01").status_code == 200  # future override cannot advance the real clock
    first = sql(api, "SELECT * FROM hmda_year_event ORDER BY institution_id,reporting_year", fetch=True)
    assert len(first) == 2
    assert [row["reporting_year"] for row in first] == [2025, 2026]
    assert read(api, "fixture-one", 2026)["scope_evidence"] == "attested_synthetic"
    assert read(api, "fixture-one", 2027)["event"] is None
    assert read(api, "fixture-no", 2026)["event"] is None
    assert read(api, "fixture-unknown", 2026)["event"] is None
    assert run(api, "2028-01-01").status_code == 200
    second = sql(api, "SELECT * FROM hmda_year_event ORDER BY institution_id,reporting_year", fetch=True)
    assert [tuple(row) for row in first] == [tuple(row) for row in second]
    assert stored(api) == locked_before
    draft_after = api.get("/reports/hmda-file/2027", COMPLIANCE, draft="true").json()
    assert draft_after["draft"] and draft_after["line_count"] == len(quarter["rows"]) + 1
    assert draft_after["content"] == draft_before["content"]
    stored_row = json.loads(locked_before[0])
    annual_records = [line.split("|") for line in draft_after["content"].splitlines()[1:]]
    assert len(annual_records) == 1
    assert annual_records[0][2] == stored_row["uli"]
    assert annual_records[0][94] == stored_row["fig_values"]["95"][0]
    assert api.get("/reports/hmda/2027/external-submission", COMPLIANCE).json()["submission"] is None
    assert read(api, "fixture-one", 2026)["submission_evidence"] == "missing"


def test_year_submission_is_separate_human_attestation_not_job_output(api):
    setup_institutions(api)
    assert scope(api, "fixture-one", 2025).status_code == 200
    assert scope(api, "fixture-one", 2026).status_code == 200
    assert run(api, "2027-03-01").status_code == 200
    assert read(api, "fixture-one", 2025)["submission_evidence"] == "missing"
    assert read(api, "fixture-one", 2026)["submission_evidence"] == "missing"
    body = {
        "submitted_at": "2027-02-26T09:00:00-07:00",
        "issuing_agency": "Synthetic agency",
        "acknowledgment": "Synthetic acknowledgment",
        "certifier": "Synthetic certifier",
        "supporting_document": "Synthetic evidence",
    }
    path = "/reports/hmda-year-end/fixture-one/2026/external-submission"
    response = api.post(path, body, COMPLIANCE)
    assert response.status_code == 200
    assert response.json()["submission_evidence"] == "attested_unverified"
    assert response.json()["deadline_status"] == "attested_timely"
    assert response.json()["draft"] is True
    assert read(api, "fixture-one", 2025)["submission_evidence"] == "missing"
    assert api.post(path, body, COMPLIANCE).json() == response.json()
    assert api.post(path, {**body, "acknowledgment": "different"}, COMPLIANCE).status_code == 409


def test_daily_job_reports_dated_policy_status_for_the_synthetic_year(api):
    setup_institutions(api)
    assert scope(api, "fixture-one", 2027).status_code == 200
    sql(api, "UPDATE app_setting SET value=? WHERE key='demo_now'", ("2028-01-03T09:00:00-06:00",))
    response = run(api, "2028-01-03")
    assert response.status_code == 200, response.text
    assert response.json()["hmda_year_policy_review"] == 0
    current = read(api, "fixture-one", 2027)
    assert current["event"]["effective_date"] == "2027-12-31"
    assert current["scope_evidence"] == "attested_synthetic"
    assert current["submission_evidence"] == "missing"
