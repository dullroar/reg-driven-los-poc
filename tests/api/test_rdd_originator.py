"""Reviewed request-scoped originator corrections preserve prior evidence."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from los.clock import FixedClock
from los.db.connection import connect
from los.runtime import runtime_for
from tests.api.conftest import NOW, REFERENCE_DIR
from tests.api.test_b03_originator_recording import COMPLIANCE, EXAMINER, OFFICER, involvement
from tests.api.test_reports import sql
from tests.reports.test_reports import APP, CR, hrt

PATH = f"/applications/{APP}/credit-requests/{CR}/originator-involvements"
CORRECTIONS = f"/applications/{APP}/credit-requests/{CR}/originator-corrections"


def setup_register(api, catalog, *, locked=False, identifier="234567"):
    conn = connect(api.db)
    try:
        rt = runtime_for(conn, catalog, FixedClock(NOW), REFERENCE_DIR)
        hrt.__wrapped__(rt)
    finally:
        conn.close()
    prior = api.post(PATH, involvement(), OFFICER)
    assert prior.status_code == 200, prior.text
    assert api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE).status_code == 200
    if locked:
        result = api.post("/reports/hmda/2027Q1/lock", {}, COMPLIANCE)
        assert result.status_code == 200, result.text
    nxt = involvement()
    nxt["nmlsr_identifier"] = identifier
    if identifier is None:
        nxt["reporting_basis"]["identifier_not_assigned"] = True
        nxt["reporting_basis"]["identifier_not_required"] = False
    nxt["reporting_basis"]["source"] = "Corrected fictional source"
    successor = api.post(PATH, nxt, OFFICER)
    assert successor.status_code == 200, successor.text
    items = api.get(PATH, COMPLIANCE).json()["items"]
    old = next(x for x in items if x["involvement_id"] == prior.json()["involvement_id"])
    new = next(x for x in items if x["involvement_id"] == successor.json()["involvement_id"])
    return {
        "quarter": "2027Q1",
        "action_date": "2027-02-15",
        "prior_involvement_id": old["involvement_id"],
        "prior_basis_fact_id": old["fact_ids"]["reporting_basis"],
        "prior_versions": old["fact_ids"],
        "successor_involvement_id": new["involvement_id"],
        "successor_basis_fact_id": new["fact_ids"]["reporting_basis"],
        "successor_versions": new["fact_ids"],
        "source": "Fictional reviewed source",
        "reason": "Correct assessment",
    }


def stored(api):
    return tuple(
        sql(
            api,
            'SELECT r."row", l.sources FROM hmda_register_row r JOIN hmda_register_lineage l '
            "USING (credit_request_id, quarter) WHERE r.credit_request_id=?",
            (CR,),
            fetch=True,
        )[0]
    )


@pytest.mark.operation("originators.correct", "originators.corrections")
def test_open_correction_rebuilds_one_row_and_keeps_versions(api, catalog):
    body = setup_register(api, catalog)
    before = stored(api)
    sql(
        api,
        "INSERT INTO event (event_id, application_id, event_type, occurred_at, recorded_at, recorded_by) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (987654, APP, "fixture", "2027-02-15", "2027-02-15", OFFICER),
    )
    sql(
        api,
        "INSERT INTO deadline (deadline_id, application_id, deadline_rule_id, trigger_event_id, "
        "subject_id, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (987654, APP, "DL-31", 987654, CR, "2027-02-15"),
    )
    sql(
        api,
        "INSERT INTO hmda_row_completion VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (987654, "2027Q1", CR, before[0], before[1], "2027-03-01", "2027-03-01", COMPLIANCE),
    )
    sql(
        api,
        "INSERT INTO hmda_register_row VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("other-app", "other-request", "2027Q1", '{"other":1}', 1, "[]", "2027-03-01"),
    )
    sql(api, "INSERT INTO hmda_register_lineage VALUES (?, ?, ?)", ("other-request", "2027Q1", '{"other":2}'))
    assert api.post(CORRECTIONS, {**body, "source": ""}, COMPLIANCE).status_code == 422
    assert (
        api.post(
            CORRECTIONS, {**body, "prior_basis_fact_id": body["prior_basis_fact_id"] + 100000}, COMPLIANCE
        ).status_code
        == 409
    )
    assert api.post(CORRECTIONS, body, EXAMINER).status_code == 403
    result = api.post(CORRECTIONS, body, COMPLIANCE)
    assert result.status_code == 200, result.text
    assert result.json()["disposition"] == "applied"
    assert api.post(CORRECTIONS, body, COMPLIANCE).json() == result.json()
    after = stored(api)
    assert json.loads(after[0])["fig_values"]["95"] == ["234567", ""]
    assert after != before
    completion = sql(
        api, "SELECT row_snapshot,lineage_snapshot FROM hmda_row_completion WHERE deadline_id=?", (987654,), fetch=True
    )
    assert tuple(completion[0]) == before
    other = sql(
        api,
        'SELECT r."row", l.sources FROM hmda_register_row r JOIN hmda_register_lineage l '
        "USING (credit_request_id, quarter) WHERE r.credit_request_id=?",
        ("other-request",),
        fetch=True,
    )
    assert tuple(other[0]) == ('{"other":1}', '{"other":2}')
    item = api.get(CORRECTIONS, COMPLIANCE).json()["items"][0]
    assert item["original_row_sha256"] == hashlib.sha256(before[0].encode()).hexdigest()
    assert item["original_lineage_sha256"] == hashlib.sha256(before[1].encode()).hexdigest()
    assert item["current_row_sha256"] == hashlib.sha256(after[0].encode()).hexdigest()
    assert "original_row" not in api.get(CORRECTIONS, EXAMINER).json()["items"][0]


def test_locked_proposal_preserves_exact_raw_bytes(api, catalog):
    body = setup_register(api, catalog, locked=True)
    before = stored(api)
    result = api.post(CORRECTIONS, body, COMPLIANCE)
    assert result.status_code == 200, result.text
    assert result.json()["disposition"] == "pending_locked"
    assert stored(api) == before
    read = api.get(CORRECTIONS, COMPLIANCE).json()["items"][0]
    assert read["original_row_sha256"] == read["current_row_sha256"] == hashlib.sha256(before[0].encode()).hexdigest()
    assert (
        read["original_lineage_sha256"]
        == read["current_lineage_sha256"]
        == hashlib.sha256(before[1].encode()).hexdigest()
    )
    assert api.post(CORRECTIONS, body, COMPLIANCE).json() == result.json()


def test_correction_concurrent_retry(api, catalog):
    body = setup_register(api, catalog)
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: api.post(CORRECTIONS, body, COMPLIANCE), range(2)))
    assert [r.status_code for r in responses] == [200, 200]
    assert responses[0].json() == responses[1].json()
    assert len(api.get(CORRECTIONS, COMPLIANCE).json()["items"]) == 1


def test_competing_and_later_responsibility_stay_unresolved(api, catalog):
    body = setup_register(api, catalog)
    third = involvement()
    third["originator_user_id"] = "u-officer2"
    third["nmlsr_identifier"] = "345678"
    third["reporting_basis"]["source"] = "Another primary assessment"
    assert api.post(PATH, third, OFFICER).status_code == 200
    result = api.post(CORRECTIONS, body, COMPLIANCE)
    assert result.status_code == 200, result.text
    assert json.loads(stored(api)[0])["fig_values"]["95"][0] == ""
    later = involvement()
    later["originator_user_id"] = "u-officer2"
    later["nmlsr_identifier"] = "456789"
    later["reporting_basis"]["effective_from"] = "2027-02-20"
    later["reporting_basis"]["assessed_on"] = "2027-02-20"
    later["reporting_basis"]["source"] = "Later assignment"
    assert api.post(PATH, later, OFFICER).status_code == 200
    assert api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE).status_code == 200
    assert json.loads(stored(api)[0])["fig_values"]["95"][0] == ""


def test_self_review_and_wrong_action_are_held(api, catalog):
    conn = connect(api.db)
    try:
        hrt.__wrapped__(runtime_for(conn, catalog, FixedClock(NOW), REFERENCE_DIR))
    finally:
        conn.close()
    assert api.post(PATH, involvement(), COMPLIANCE).status_code == 200
    assert api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE).status_code == 200
    successor = involvement()
    successor["nmlsr_identifier"] = "234567"
    assert api.post(PATH, successor, OFFICER).status_code == 200
    old, new = api.get(PATH, COMPLIANCE).json()["items"]
    body = {
        "quarter": "2027Q1",
        "action_date": "2027-02-15",
        "prior_involvement_id": old["involvement_id"],
        "prior_basis_fact_id": old["fact_ids"]["reporting_basis"],
        "prior_versions": old["fact_ids"],
        "successor_involvement_id": new["involvement_id"],
        "successor_basis_fact_id": new["fact_ids"]["reporting_basis"],
        "successor_versions": new["fact_ids"],
        "source": "Fictional source",
        "reason": "Correction",
    }
    assert api.post(CORRECTIONS, {**body, "action_date": "2027-02-16"}, COMPLIANCE).status_code == 409
    assert api.post(CORRECTIONS, body, COMPLIANCE).status_code == 409
    assert api.get(CORRECTIONS, COMPLIANCE).json()["items"] == []


def test_unsupported_na_does_not_clear_gap(api, catalog):
    body = setup_register(api, catalog, identifier=None)
    result = api.post(CORRECTIONS, body, COMPLIANCE)
    assert result.status_code == 200, result.text
    assert json.loads(stored(api)[0])["fig_values"]["95"][0] == ""


def test_populated_upgrade_replay_keeps_records(api, catalog):
    from los.db.schema import init_db

    body = setup_register(api, catalog, locked=True)
    before = stored(api)
    conn = connect(api.db)
    try:
        conn.execute("DROP TABLE hmda_originator_correction")
        init_db(conn, catalog)
    finally:
        conn.close()
    assert stored(api) == before
    assert api.post(CORRECTIONS, body, COMPLIANCE).status_code == 200
    conn = connect(api.db)
    try:
        init_db(conn, catalog)
        init_db(conn, catalog)
    finally:
        conn.close()
    assert stored(api) == before
    read = api.get(CORRECTIONS, COMPLIANCE).json()["items"]
    assert len(read) == 1 and read[0]["disposition"] == "pending_locked"
    assert read[0]["original_row_sha256"] == hashlib.sha256(before[0].encode()).hexdigest()
    assert read[0]["original_lineage_sha256"] == hashlib.sha256(before[1].encode()).hexdigest()
