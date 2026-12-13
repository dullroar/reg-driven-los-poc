"""The monitoring operations over HTTP, with no screen (AT-22 by the API). The store decides who reads (MI-2)."""

import json

import pytest

import los.services.valuation  # noqa: F401 - registers the loaders before the fixture loads the data
from los.db.connection import connect

APP = "/applications/s01-app-1/monitoring"
PARTY = "s01-party-1"
CR = "s01-cr-1"
NOW = "2027-03-01T09:00:00-06:00"
OFFICER, UNDERWRITER, COMPLIANCE, ADMIN = "u-officer", "u-uw1", "u-comp", "u-admin"


def determine(api, rule_id, outcome, **details):
    conn = connect(api.db)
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


def request_information(api):
    determine(api, "AR-07", "applies", monitoring_information_required=True)
    determine(api, "AR-08", "excluded", collect_demographics=False)


def record(api, user=OFFICER):
    return api.post(APP, {"party_id": PARTY, "values": {"sex": "female", "marital_status": "married"}}, user)


@pytest.mark.operation("monitoring.should_request")
def test_should_request_follows_the_rules(api):
    first = api.get(f"{APP}/request", OFFICER)
    assert first.status_code == 200
    assert first.json() == {"requested": False, "basis": "not yet decided"}
    request_information(api)
    second = api.get(f"{APP}/request", UNDERWRITER).json()
    assert second["requested"] is True
    assert "AR-07" in second["basis"]


@pytest.mark.operation("monitoring.should_request")
def test_should_request_unknown_application_is_404(api):
    response = api.get("/applications/nothing/monitoring/request", OFFICER)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.operation("monitoring.record", "monitoring.get", "monitoring.access_log")
def test_underwriter_is_refused_and_logged_and_compliance_reads(api):
    request_information(api)
    assert record(api).status_code == 200

    refused = api.get(APP, UNDERWRITER, party_id=PARTY)
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "restricted"
    assert "female" not in refused.text
    assert "married" not in refused.text

    log = api.get(f"{APP}/access-log", COMPLIANCE).json()["items"]
    attempts = [row for row in log if row["action"] == "read"]
    assert [(row["user_id"], row["allowed"]) for row in attempts] == [(UNDERWRITER, False)]
    count = len(log)

    allowed = api.get(APP, COMPLIANCE, party_id=PARTY)
    assert allowed.status_code == 200, allowed.text
    values = allowed.json()["values"]
    assert values["sex"] == "female"
    assert values["marital_status"] == "married"
    after = api.get(f"{APP}/access-log", COMPLIANCE).json()["items"]
    assert len(after) == count + 1
    assert after[-1]["allowed"] is True
    assert after[-1]["user_id"] == COMPLIANCE


@pytest.mark.operation("monitoring.get")
@pytest.mark.spec("MI-2")
def test_get_needs_a_party(api):
    assert api.get(APP, UNDERWRITER).status_code == 403
    log = api.get(f"{APP}/access-log", COMPLIANCE).json()["items"]
    assert log[-1]["user_id"] == UNDERWRITER and not log[-1]["allowed"]
    response = api.get(APP, COMPLIANCE)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "bad_request"


@pytest.mark.operation("monitoring.record")
def test_record_is_refused_when_no_rule_requests_it(api):
    determine(api, "AR-07", "does_not_apply", monitoring_information_required=False)
    determine(api, "AR-08", "excluded", collect_demographics=False)
    response = record(api)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "control"
    log = api.get(f"{APP}/access-log", COMPLIANCE).json()["items"]
    assert [(row["action"], row["allowed"]) for row in log] == [("write", False)]


@pytest.mark.operation("monitoring.record")
def test_record_refusals_for_a_party_and_a_value(api):
    request_information(api)
    stranger = api.post(APP, {"party_id": "nobody", "values": {"sex": "female"}}, OFFICER)
    assert stranger.status_code == 404
    derived = api.post(APP, {"party_id": PARTY, "values": {"age": "40"}}, OFFICER)
    assert derived.status_code == 422
    assert derived.json()["error"]["code"] == "invalid_fact"
    empty = api.post(APP, {"party_id": PARTY, "values": {}}, OFFICER)
    assert empty.status_code == 400, empty.text


@pytest.mark.operation("monitoring.access_log")
def test_access_log_is_for_compliance_only(api):
    response = api.get(f"{APP}/access-log", UNDERWRITER)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "role"
    assert api.get(f"{APP}/access-log", ADMIN).status_code == 403


@pytest.mark.operation("monitoring.record")
@pytest.mark.parametrize(
    ("role", "kind", "allowed"),
    [
        ("co_applicant", "individual", True),
        ("guarantor", "individual", False),
        ("applicant", "legal_entity", False),
    ],
)
def test_record_monitoring_checks_the_actual_recipient(api, role, kind, allowed):
    request_information(api)
    added = api.post(
        "/applications/s01-app-1/parties",
        {
            "party": {"party_kind": kind, "legal_name": "Synthetic Participant"},
            "role": role,
            "liability": "primary",
            "signs_note": True,
        },
        OFFICER,
    )
    assert added.status_code == 200, added.text
    party = added.json()["party_id"]
    response = api.post(APP, {"party_id": party, "values": {"sex": "female"}}, OFFICER)
    assert response.status_code == (200 if allowed else 403), response.text
    log = api.get(f"{APP}/access-log", COMPLIANCE).json()["items"]
    assert log[-1]["party_id"] == party and log[-1]["allowed"] is allowed
    assert "female" not in json.dumps(log)


def test_hmda_only_does_not_authorize_reg_b_marital_monitoring(api):
    determine(api, "AR-07", "does_not_apply", monitoring_information_required=False)
    determine(api, "AR-08", "reportable", collect_demographics=True)
    response = api.post(APP, {"party_id": PARTY, "values": {"sex": "female", "marital_status": "married"}}, OFFICER)
    assert response.status_code == 403
    assert api.get(APP, COMPLIANCE, party_id=PARTY).json()["values"] == {}
    assert (
        api.post(
            APP, {"party_id": PARTY, "values": {"applicant_declined": json.dumps({"marital_status": True})}}, OFFICER
        ).status_code
        == 403
    )
    assert api.post(APP, {"party_id": PARTY, "values": {"sex": "female"}}, OFFICER).status_code == 200


@pytest.mark.parametrize(
    "context", [{"channel": []}, {"channel": {}}, {"present": 1}, {"present": "false"}, {"unknown": True}]
)
def test_monitoring_rejects_malformed_collection_context_without_values(api, context):
    request_information(api)
    response = api.post(APP, {"party_id": PARTY, "values": {"collection_context": json.dumps(context)}}, OFFICER)
    assert response.status_code == 403, response.text
    assert api.get(APP, COMPLIANCE, party_id=PARTY).json()["values"] == {}


def test_monitoring_collection_context_is_staff_observed(api):
    request_information(api)
    context = {"channel": "online_no_video", "present": True}
    response = api.post(APP, {"party_id": PARTY, "values": {"collection_context": json.dumps(context)}}, OFFICER)
    assert response.status_code == 200, response.text
    conn = connect(api.db)
    try:
        row = conn.execute(
            "SELECT source FROM fact WHERE entity='monitoring_information' "
            "AND attribute='collection_context' AND superseded_at IS NULL"
        ).fetchone()
        assert row["source"] == "staff_observed"
    finally:
        conn.close()


@pytest.mark.parametrize("attribute", ["marital_status", "age"])
def test_monitoring_does_not_record_observation_for_unsupported_items(api, attribute):
    request_information(api)
    value = json.dumps({attribute: True})
    response = api.post(APP, {"party_id": PARTY, "values": {"collected_by_observation_or_surname": value}}, OFFICER)
    assert response.status_code == 403
    assert api.get(APP, COMPLIANCE, party_id=PARTY).json()["values"] == {}
