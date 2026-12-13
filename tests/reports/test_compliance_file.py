"""Tests of the compliance file of one application: five parts, for a booked home loan and for a denied loan.

The two loans are made with the API. The API tests and the screen tests use the same builders.
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from los.api.app import create_api_app
from los.catalog import load_catalog
from los.clock import FixedClock
from los.db.connection import connect
from los.db.loader import load_reference, load_seed
from los.db.schema import init_db
from los.facts import FactStore
from los.monitoring import record as record_monitoring
from los.operations import all_operations
from los.params import load_parameters
from los.reports.compliance_file import NOTICE_REGIMES, compliance_file
from los.runtime import close_runtime, open_runtime
from tests.api import test_headless_scenario as headless
from tests.api.conftest import NOW, REFERENCE_DIR, SEED_DIR, Api
from tests.api.test_decisions import APP as DENIED_APP
from tests.api.test_decisions import COMP, OFFICER, PARTY, REQUEST, UW1, UW2, determine, prepare, set_status

# The values of the monitoring information that the tests record. No result and no page can hold them.
MONITORING_VALUES = {"sex": "female", "marital_status": "married"}
APPROVER = "u-appr1"


def load_database(path: Path, seed_dir: Path) -> Path:
    all_operations()  # imports every module that registers a reference loader or an event type
    catalog = load_catalog(REFERENCE_DIR)
    conn = connect(path)
    try:
        init_db(conn, catalog)
        load_reference(conn, REFERENCE_DIR)
        load_parameters(conn, REFERENCE_DIR)
        load_seed(conn, catalog, FactStore(conn, catalog, FixedClock(NOW)), seed_dir)
        conn.execute("INSERT INTO app_setting (key, value) VALUES ('demo_now', ?)", (NOW.isoformat(),))
    finally:
        conn.close()
    return path


def user_of(db_path: Path, role: str) -> str:
    conn = connect(db_path)
    try:
        for row in conn.execute("SELECT user_id, roles FROM app_user ORDER BY user_id"):
            if role in json.loads(row["roles"]):
                return row["user_id"]
    finally:
        conn.close()
    raise LookupError(role)


def run(db_path: Path, function):
    """Run `function(rt)` on a runtime of the database."""
    rt = open_runtime(db_path, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        return function(rt)
    finally:
        close_runtime(rt)


def file_of(db_path: Path, application_id: str) -> dict:
    return run(db_path, lambda rt: compliance_file(rt, application_id))


def api_of(db_path: Path) -> Api:
    return Api(TestClient(create_api_app(db_path, REFERENCE_DIR)), db_path)


def book_a_home_loan(path: Path) -> tuple[Path, str]:
    """Take one home loan from the first contact to booking, with the seed of the repository."""
    load_database(path, headless.SEED_DIR)
    headless.test_a_loan_goes_from_first_contact_to_booking_with_the_api_alone(
        api_of(path), lambda role: user_of(path, role)
    )
    conn = connect(path)
    try:
        row = conn.execute("SELECT application_id FROM event WHERE event_type = 'EV-18'").fetchone()
    finally:
        conn.close()
    return path, row["application_id"]


def deny_a_loan(path: Path) -> tuple[Path, str]:
    """Deny the seed application of the tests, with an exception, an override, the notice and monitoring facts."""
    load_database(path, SEED_DIR)
    api = api_of(path)
    determine(path, "AR-07", "applies", subject=REQUEST, monitoring_information_required=True)
    determine(path, "AR-08", "excluded", subject=REQUEST, collect_demographics=False)
    run(
        path,
        lambda rt: record_monitoring(rt, DENIED_APP, PARTY, MONITORING_VALUES, by=OFFICER, user_roles=["loan_officer"]),
    )
    set_status(path, "underwriting")
    prepare(path)
    base = f"/applications/{DENIED_APP}"
    standards = [{"standard": "dscr", "measured": "1.05", "threshold": "1.25", "met": False}]
    assert api.post(f"{base}/underwriting/standards", {"standards": standards}, UW1).status_code == 200
    exception = {"standard": "dscr", "compensating_factors": "Large cash reserve."}
    assert api.post(f"{base}/underwriting/exceptions", exception, UW1).status_code == 200
    body = {"decision": "deny", "risk_rating": 7, "reasons": ["repayment_capacity"]}
    decided = api.post(f"{base}/decision", body, UW1)
    assert decided.status_code == 200, decided.text
    decision_id = decided.json()["decision_id"]
    assert api.post(f"/decisions/{decision_id}/confirm-reasons", {}, UW2).status_code == 200
    sent = api.post(f"/decisions/{decision_id}/notice", {"method": "us_mail"}, COMP)
    assert sent.status_code == 200, sent.text
    found = api.get(f"{base}/determinations", OFFICER).json()["items"]
    ar17 = next(item for item in found if item["rule_id"] == "AR-17")
    override = api.post(
        f"/determinations/{ar17['determination_id']}/override",
        {"outcome": "content_required", "reason": "A credit report was part of the decision."},
        OFFICER,
    )
    assert override.status_code == 200, override.text
    approved = api.post(f"/overrides/{override.json()['override_id']}/approve", {}, APPROVER)
    assert approved.status_code == 200, approved.text
    return path, DENIED_APP


def regime(found: dict, regime_id: str) -> dict:
    return next(item for item in found["regimes"] if item["regime_id"] == regime_id)


def names(users: list[dict]) -> list[str]:
    return [user["user_id"] for user in users]


@pytest.fixture
def booked(tmp_path):
    return book_a_home_loan(tmp_path / "booked.sqlite3")


@pytest.fixture
def denied(tmp_path):
    return deny_a_loan(tmp_path / "denied.sqlite3")


def test_the_five_parts_of_a_booked_home_loan(booked):
    db_path, application_id = booked
    found = file_of(db_path, application_id)
    assert list(found) == ["head", "regimes", "other_notices", "decision", "people", "monitoring_information"]

    head = found["head"]
    assert head["status"] == "booked"
    assert [(party["name"], party["roles"]) for party in head["parties"]][0] == ("Rowan Example", ["applicant"])
    (request,) = head["credit_requests"]
    assert str(request["requested_amount"]) == "250000.00"
    assert request["purposes"][0]["use_of_proceeds"] == "purchase_dwelling"
    events = [item["event_type"] for item in head["main_events"]]
    assert events[0] == "EV-01" and {"EV-10", "EV-16", "EV-18"} <= set(events)

    assert [item["regime_id"] for item in found["regimes"]][:3] == ["reg_z_trid", "hpml", "ecoa"]
    trid = regime(found, "reg_z_trid")
    assert trid["mark"] and trid["reasons"]
    assert {item["rule_id"] for item in trid["determinations"]} == {"AR-03", "AR-04", "AR-22"}
    assert all(item["rationale"] and item["citations"] and item["evaluated_at"] for item in trid["determinations"])
    estimate = next(item for item in trid["deadlines"] if item["deadline_rule_id"] == "DL-01")
    assert estimate["status"] == "met" and estimate["due_at"] and estimate["met_by"]["event_type"] == "EV-05"
    assert estimate["subject_ref"] and estimate["trigger"]["event_type"] and estimate["trigger"]["occurred_at"]
    assert "note" in estimate
    assert [item["notice_id"] for item in trid["notices"]] == ["N-08-LE", "N-08-CD"]
    assert all(item["sent_at"] and item["method"] == "in_person" for item in trid["notices"])
    assert all(item["overrides"] == [] for item in found["regimes"])

    (decision,) = found["decision"]["items"]
    assert decision["decision"] == "approve"
    assert decision["basis"] == "judgmental"
    assert names(decision["decided_by"]) == [user_of(db_path, "approver")]
    assert decision["delegation"]["role"] == "approver"
    assert decision["reasons"] == [] and decision["exceptions"] == []
    assert decision["credit_narrative"] is None
    assert found["decision"]["compensating_controls"] == []

    people = found["people"]
    assert names(people["entered_financial_facts"]) == [user_of(db_path, "loan_officer")]
    assert names(people["ordered_valuation"]) == [user_of(db_path, "loan_officer")]
    assert names(people["decided"]) == [user_of(db_path, "approver")]
    assert names(people["authorized_funds"]) == [user_of(db_path, "funding_authorizer")]
    assert names(people["released_funds"]) == [user_of(db_path, "funding_releaser")]

    monitored = found["monitoring_information"]
    assert monitored["recorded"] is False and monitored["access_log_count"] == 0


@pytest.mark.spec("MI-2")
def test_the_five_parts_of_a_denied_loan(denied):
    db_path, application_id = denied
    found = file_of(db_path, application_id)

    assert found["head"]["status"] == "denied"
    assert found["head"]["parties"] and found["head"]["credit_requests"]

    fcra = regime(found, "fcra")
    ar17 = next(item for item in fcra["determinations"] if item["rule_id"] == "AR-17")
    assert (ar17["outcome"], ar17["effective_outcome"]) == ("not_required", "content_required")
    (override,) = fcra["overrides"]
    assert override["requested_by"]["user_id"] == OFFICER and override["approved_by"]["user_id"] == APPROVER
    assert [item["notice_id"] for item in fcra["notices"]][0] == "N-01"
    ecoa = regime(found, "ecoa")
    assert "N-01" in {item["notice_id"] for item in ecoa["notices"]}
    assert ecoa["mark"] and ecoa["reasons"]

    (decision,) = found["decision"]["items"]
    assert decision["decision"] == "deny" and decision["basis"] == "judgmental"
    assert names(decision["decided_by"]) == [UW1]
    assert decision["delegation"]["delegation_id"]
    assert decision["reasons"] == [{"rank": 1, "code": "repayment_capacity"}]
    assert decision["credit_narrative"] is None
    (exception,) = found["decision"]["exceptions_on_file"]
    assert exception == {"standard": "dscr", "compensating_factors": "Large cash reserve."}

    assert names(found["people"]["decided"]) == [UW1]
    assert found["people"]["authorized_funds"] == [] and found["people"]["released_funds"] == []

    monitored = found["monitoring_information"]
    assert monitored["required"] is True and monitored["recorded"] is True
    assert monitored["recorded_parties"] == 1 and monitored["access_log_count"] == 1
    text = repr(found)
    assert not any(value in text for value in MONITORING_VALUES.values())


def test_the_score_notices_show_under_fair_credit_reporting():
    assert NOTICE_REGIMES["N-12"] == ("fcra",)
    assert NOTICE_REGIMES["N-13"] == ("fcra",)


def test_a_compensating_control_is_in_the_decision_part(denied):
    db_path, application_id = denied
    run(
        db_path,
        lambda rt: rt.conn.execute(
            "INSERT INTO compensating_control (control_id, application_id, duty_pair, reason, approved_by,"
            " approved_at) VALUES ('cc1', ?, 'enter_facts_vs_approve', 'Small office.', ?, ?)",
            (application_id, COMP, NOW.isoformat()),
        ),
    )
    (control,) = file_of(db_path, application_id)["decision"]["compensating_controls"]
    assert control["reason"] == "Small office." and control["approved_by"]["user_id"] == COMP


def test_the_compliance_file_writes_nothing(denied):
    db_path, application_id = denied

    def build(rt):
        before = rt.conn.total_changes
        compliance_file(rt, application_id)
        return rt.conn.total_changes - before

    assert run(db_path, build) == 0
