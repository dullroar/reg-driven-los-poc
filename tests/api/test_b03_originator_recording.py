"""Proposed B03 HTTP contracts; paths and body names await operation design.

All identifiers, documents and assessments are fictional attestations, not
external registry verification. Tests use public HTTP for the acts under test.
"""

import json

import pytest

from los.db.connection import connect
from tests.api.test_reports import COMPLIANCE, OFFICER, sql

APP = "s01-app-1"
CR = "s01-cr-1"
INVOLVEMENT = f"/applications/{APP}/credit-requests/{CR}/originator-involvements"
PROFILE = "/officers/u-officer/originator-profile"
EXAMINER = "u-exam"
UW = "u-uw1"


def profile():
    return {
        "nmlsr_identifier": "123456",  # synthetic, not registry-verified
        "assignment_evidence": {
            "source": "Fictional institution assignment record",
            "effective_from": "2027-01-01",
            "effective_to": None,
            "attested_on": "2027-03-01",
        },
    }


def involvement():
    return {
        "originator_user_id": "u-officer",
        "nmlsr_identifier": "123456",
        "reporting_basis": {
            "source": "Fictional transaction origination record",
            "effective_from": "2027-01-01",
            "effective_to": None,
            "assessed_on": "2027-02-15",
            "acted_as_mlo": True,
            "primary_responsibility": True,
            "primary_selection_source": "Fictional action-date assessment",
            "written_policy_source": "Fictional written policy",
            "identifier_source": "Fictional identifier assignment document",
            "identifier_not_assigned": False,
            "identifier_not_required": False,
        },
    }


@pytest.mark.parametrize("actor", [OFFICER, COMPLIANCE])
@pytest.mark.spec("114", "AT-44")
@pytest.mark.operation(
    "originators.record_profile", "originators.profiles", "originators.record_involvement", "originators.involvements"
)
def test_originator_profile_and_involvement_are_distinct_authorized_acts(api, actor):
    profile_result = api.post(PROFILE, profile(), COMPLIANCE)
    assert profile_result.status_code == 200, profile_result.text
    result = api.post(INVOLVEMENT, involvement(), actor)
    assert result.status_code == 200, result.text
    rows = api.get(INVOLVEMENT, actor)
    assert rows.status_code == 200
    record = rows.json()["items"][0]
    assert record["originator_user_id"] == "u-officer"
    assert record["reporting_basis"]["source"] == "Fictional transaction origination record"
    assert record["recorded_by"] == actor
    assert record["recorded_at"]
    assert not record.get("registry_verified", False)


def test_originator_profile_recording_requires_compliance(api):
    assert api.post(PROFILE, profile(), OFFICER).status_code == 403
    assert api.post(PROFILE, profile(), COMPLIANCE).status_code == 200


def test_originator_examiner_reads_but_cannot_record(api):
    assert api.post(PROFILE, profile(), EXAMINER).status_code == 403
    assert api.post(INVOLVEMENT, involvement(), EXAMINER).status_code == 403
    assert api.post(PROFILE, profile(), COMPLIANCE).status_code == 200
    assert api.get(PROFILE, EXAMINER).json()["items"]
    assert api.post(INVOLVEMENT, involvement(), OFFICER).status_code == 200
    response = api.get(INVOLVEMENT, EXAMINER)
    assert response.status_code == 200 and response.json()["items"]


def test_originator_wrong_application_and_unknown_request_refused(api):
    other_app = api.post(
        f"/applications/does-not-exist/credit-requests/{CR}/originator-involvements", involvement(), OFFICER
    )
    other_request = api.post(
        f"/applications/{APP}/credit-requests/missing/originator-involvements", involvement(), OFFICER
    )
    assert other_app.status_code in (404, 409, 422)
    assert other_request.status_code in (404, 409, 422)
    assert api.get(INVOLVEMENT, OFFICER).json()["items"] == []


@pytest.mark.parametrize("missing", ["source", "effective_from", "assessed_on", "acted_as_mlo"])
def test_originator_missing_transaction_evidence_rejected(api, missing):
    body = involvement()
    body["reporting_basis"].pop(missing)
    response = api.post(INVOLVEMENT, body, OFFICER)
    assert response.status_code in (409, 422), response.text


@pytest.mark.parametrize("missing", ["source", "effective_from", "attested_on"])
def test_originator_profile_missing_institution_evidence_rejected(api, missing):
    body = profile()
    body["assignment_evidence"].pop(missing)
    response = api.post(PROFILE, body, COMPLIANCE)
    assert response.status_code in (409, 422), response.text


def test_originator_profile_or_assigned_officer_alone_cannot_prove_action_date(api):
    assert api.post(PROFILE, profile(), COMPLIANCE).status_code == 200
    assert (
        api.post(f"/applications/{APP}/assignment", {"assigned_officer_user_id": OFFICER}, OFFICER).status_code == 200
    )
    assert api.get(INVOLVEMENT, COMPLIANCE).json()["items"] == []


def test_originator_generic_fact_recording_cannot_bypass_typed_evidence(api):
    made = api.post(INVOLVEMENT, involvement(), OFFICER)
    assert made.status_code == 200, made.text
    row_id = made.json()["involvement_id"]
    body = {"values": {"nmlsr_identifier": "999999"}, "source": "document", "change_reason": "test"}
    assert api.post(f"/entities/mortgage_originator_involvement/{row_id}/facts", body, OFFICER).status_code in (
        403,
        404,
        422,
    )


def test_originator_locked_hmda_row_survives_later_profile_and_assignment(api, catalog):
    # Existing hrt is the proven AT-37 register fixture; setup is controlled,
    # while involvement, build, lock, profile and reassignment are HTTP acts.
    from los.clock import FixedClock
    from los.runtime import runtime_for
    from tests.api.conftest import NOW, REFERENCE_DIR
    from tests.reports.test_reports import APP as REPORT_APP
    from tests.reports.test_reports import CR as REPORT_CR
    from tests.reports.test_reports import hrt

    conn = connect(api.db)
    try:
        rt = runtime_for(conn, catalog, FixedClock(NOW), REFERENCE_DIR)
        hrt.__wrapped__(rt)
        conn.commit()
    finally:
        conn.close()
    scoped = f"/applications/{REPORT_APP}/credit-requests/{REPORT_CR}/originator-involvements"
    assert api.post(scoped, involvement(), COMPLIANCE).status_code == 200
    built = api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE)
    assert built.status_code == 200, built.text
    row = sql(api, 'SELECT "row",quarter FROM hmda_register_row WHERE credit_request_id=?', (REPORT_CR,), fetch=True)[0]
    assert json.loads(row["row"])["fig_values"]["95"] == ["123456", ""]
    locked = api.post(f"/reports/hmda/{row['quarter']}/lock", {}, COMPLIANCE)
    assert locked.status_code == 200, locked.text
    query = (
        'SELECT r."row",l.sources FROM hmda_register_row r JOIN hmda_register_lineage l '
        "USING (credit_request_id,quarter) WHERE r.credit_request_id=?"
    )
    before = tuple(sql(api, query, (REPORT_CR,), fetch=True)[0])
    changed = profile()
    changed["nmlsr_identifier"] = "234567"
    assert api.post(PROFILE, changed, COMPLIANCE).status_code == 200
    assert (
        api.post(
            f"/applications/{REPORT_APP}/assignment",
            {"assigned_officer_user_id": "u-officer2", "change_reason": "Demo reassignment"},
            OFFICER,
        ).status_code
        == 200
    )
    after = tuple(sql(api, query, (REPORT_CR,), fetch=True)[0])
    assert after == before
    assert any(x.get("name") == "nmlsr_identifier" for x in json.loads(after[1])["fig:95"])


def test_originator_wrong_existing_request_and_non_employee_are_rejected(api):
    # The standard seeded borrower/request remains available; an existing other
    # application is created directly for a scope-only controlled fixture.
    from tests.api.test_reports import sql

    sql(api, "INSERT INTO application (id,created_at,created_by) VALUES ('OTHER','2027-03-01','test')")
    wrong = api.post(f"/applications/OTHER/credit-requests/{CR}/originator-involvements", involvement(), OFFICER)
    assert wrong.status_code == 404
    body = involvement()
    body["originator_user_id"] = "u-exam"
    assert api.post(INVOLVEMENT, body, OFFICER).status_code in (403, 422)


def test_originator_involvement_exact_replay_keeps_original_actor_and_single_primary(api):
    first = api.post(INVOLVEMENT, involvement(), OFFICER)
    assert first.status_code == 200, first.text
    again = api.post(INVOLVEMENT, involvement(), COMPLIANCE)
    assert again.status_code == 200, again.text
    assert again.json()["involvement_id"] == first.json()["involvement_id"]
    items = api.get(INVOLVEMENT, COMPLIANCE).json()["items"]
    assert len(items) == 1 and items[0]["recorded_by"] == OFFICER
    conflicting = involvement()
    conflicting["reporting_basis"]["source"] = "Different documented source"
    changed = api.post(INVOLVEMENT, conflicting, OFFICER)
    assert changed.status_code == 200 and changed.json()["involvement_id"] != first.json()["involvement_id"]
    assert len(api.get(INVOLVEMENT, COMPLIANCE).json()["items"]) == 2


def test_originator_profile_exact_replay_keeps_original_record(api):
    first = api.post(PROFILE, profile(), COMPLIANCE)
    again = api.post(PROFILE, profile(), COMPLIANCE)
    assert first.status_code == again.status_code == 200
    assert first.json()["profile_id"] == again.json()["profile_id"]
    items = api.get(PROFILE, EXAMINER).json()["items"]
    assert len(items) == 1 and items[0]["recorded_by"] == COMPLIANCE
    different = profile()
    different["assignment_evidence"]["source"] = "Distinct evidence"
    assert api.post(PROFILE, different, COMPLIANCE).json()["profile_id"] != first.json()["profile_id"]


@pytest.mark.parametrize("identifier", ["NA", "Exempt", "0", "00123", " 123", "123 ", "+123", "１２３", "1234567890"])
def test_originator_api_rejects_noncanonical_identifier(api, identifier):
    body = involvement()
    body["nmlsr_identifier"] = identifier
    assert api.post(INVOLVEMENT, body, OFFICER).status_code == 422
    body = profile()
    body["nmlsr_identifier"] = identifier
    assert api.post(PROFILE, body, COMPLIANCE).status_code == 422


def test_originator_api_rejects_contradictory_unassigned_flag(api):
    body = involvement()
    body["reporting_basis"]["identifier_not_assigned"] = True
    assert api.post(INVOLVEMENT, body, OFFICER).status_code == 422


def test_originator_api_attestation_uses_institution_date_across_utc_midnight(api):
    assert api.post("/clock", {"now": "2027-03-02T02:30:00+00:00"}, "u-admin").status_code == 200
    body = profile()
    body["assignment_evidence"]["attested_on"] = "2027-03-02"
    assert api.post(PROFILE, body, COMPLIANCE).status_code == 422
    body["assignment_evidence"]["attested_on"] = "2027-03-01"
    assert api.post(PROFILE, body, COMPLIANCE).status_code == 200


@pytest.mark.parametrize("bad", ["20270301", "2027-W09-1", "2027-03-01T00:00:00", ""])
def test_originator_api_strict_date_and_null_end(api, bad):
    body = profile()
    body["assignment_evidence"]["effective_to"] = bad
    assert api.post(PROFILE, body, COMPLIANCE).status_code == 422
