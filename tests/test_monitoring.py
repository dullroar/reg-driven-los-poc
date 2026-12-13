"""Tests of the restricted store for monitoring information (MI-1, MI-2, 127)."""

import json
import re
import sqlite3
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from los import monitoring
from los.errors import ControlError, RestrictedError

pytestmark = pytest.mark.spec("MI-1", "MI-2")

APP = "APP1"
CR = "CR1"
PARTY = "P1"
NOW = "2027-03-01T00:00:00+00:00"


@pytest.fixture
def mrt(rt):
    """A runtime with one application, one credit request and one party."""
    conn = rt.conn
    for table, row_id, parents in (("party", PARTY, {}), ("application", APP, {})):
        columns = ["id", "created_at", "created_by", *parents]
        conn.execute(
            f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})",
            [row_id, NOW, "u1", *parents.values()],
        )
    conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by) "
        "VALUES ('AP1', ?, ?, ?, 'u1')",
        (APP, PARTY, NOW),
    )
    rt.store.set("application_party", "AP1", "role", "applicant", source="document", collected_by="u1")
    rt.store.set("party", PARTY, "party_kind", "individual", source="document", collected_by="u1")
    conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'u1')",
        (CR, APP, NOW),
    )
    return rt


def determine(rt, rule_id, outcome, **details):
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
        (NOW, rule_id, CR),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES (?, '1', 'credit_request', ?, ?, ?, ?)",
        (rule_id, CR, outcome, json.dumps(details), NOW),
    )


def requested(rt):
    determine(rt, "AR-07", "applies", monitoring_information_required=True)
    determine(rt, "AR-08", "excluded", collect_demographics=False)


def test_should_request_follows_the_two_determinations(mrt):
    assert monitoring.should_request(mrt, APP) == monitoring.Request(False, "not yet decided")
    determine(mrt, "AR-07", "indeterminate")
    determine(mrt, "AR-08", "indeterminate")
    assert monitoring.should_request(mrt, APP) == monitoring.Request(False, "not yet decided")
    determine(mrt, "AR-07", "does_not_apply", monitoring_information_required=False)
    determine(mrt, "AR-08", "excluded", collect_demographics=False)
    assert not monitoring.should_request(mrt, APP).requested
    determine(mrt, "AR-07", "applies", monitoring_information_required=True)
    result = monitoring.should_request(mrt, APP)
    assert result.requested
    assert "AR-07" in result.basis
    determine(mrt, "AR-07", "does_not_apply", monitoring_information_required=False)
    determine(mrt, "AR-08", "reportable", collect_demographics=True)
    result = monitoring.should_request(mrt, APP)
    assert result.requested
    assert "AR-08" in result.basis
    assert "disaggregated" in result.basis


def test_write_is_refused_when_no_rule_requests_the_data(mrt):
    determine(mrt, "AR-07", "does_not_apply", monitoring_information_required=False)
    determine(mrt, "AR-08", "excluded", collect_demographics=False)
    with pytest.raises(ControlError):
        monitoring.record(mrt, APP, PARTY, {"sex": "female"}, by="u-officer", user_roles=["loan_officer"])
    rows = monitoring.access_log_of(mrt, APP)
    assert [(row.action, row.allowed) for row in rows] == [("write", False)]
    assert mrt.conn.execute("SELECT COUNT(*) FROM monitoring_information").fetchone()[0] == 0


def test_underwriter_read_is_refused_and_logged_and_compliance_read_is_allowed_and_logged(mrt):
    requested(mrt)
    monitoring.record(
        mrt, APP, PARTY, {"sex": "female", "marital_status": "married"}, by="u-officer", user_roles=["loan_officer"]
    )
    with pytest.raises(RestrictedError):
        monitoring.read(mrt, APP, PARTY, by="u-under", user_roles=["underwriter"])
    # The refused row is committed.
    assert mrt.conn.execute("SELECT COUNT(*) FROM access_log WHERE allowed = 0").fetchone()[0] == 1
    values = monitoring.read(mrt, APP, PARTY, by="u-comp", user_roles=["compliance"])
    assert values["sex"] == "female"
    assert values["marital_status"] == "married"
    rows = monitoring.access_log_of(mrt, APP)
    assert [(row.user_id, row.action, row.allowed) for row in rows] == [
        ("u-officer", "write", True),
        ("u-under", "read", False),
        ("u-comp", "read", True),
    ]
    assert rows[1].roles == ("underwriter",)


def test_age_is_derived_at_the_application_date(mrt):
    requested(mrt)
    mrt.store.set("party", PARTY, "date_of_birth", date(1980, 3, 2), source="document", collected_by="u1")
    mrt.store.set(
        "application",
        APP,
        "received_at",
        datetime(2027, 3, 1, 9, 0, tzinfo=ZoneInfo("America/Chicago")),
        source="document",
        collected_by="u1",
    )
    stored = monitoring.record(mrt, APP, PARTY, {"sex": "male"}, by="u-officer", user_roles=["loan_officer"])
    assert stored["age"] == 46


def test_store_refuses_the_restricted_entity_without_the_keyword(mrt):
    requested(mrt)
    monitoring.record(mrt, APP, PARTY, {"sex": "male"}, by="u-officer", user_roles=["loan_officer"])
    row_id = mrt.conn.execute("SELECT id FROM monitoring_information").fetchone()["id"]
    with pytest.raises(RestrictedError):
        mrt.store.get("monitoring_information", row_id, "sex")


def test_no_view_of_the_restricted_entity_exists(mrt):
    names = {row[0] for row in mrt.conn.execute("SELECT name FROM sqlite_master WHERE type = 'view'").fetchall()}
    assert "monitoring_information_current" not in names
    assert not any(name.startswith("monitoring_information") for name in names)


def test_access_log_rows_are_never_changed_or_deleted(mrt):
    with pytest.raises(RestrictedError):
        monitoring.read(mrt, APP, PARTY, by="u-under", user_roles=["underwriter"])
    with pytest.raises(sqlite3.DatabaseError):
        mrt.conn.execute("UPDATE access_log SET allowed = 1")
    with pytest.raises(sqlite3.DatabaseError):
        mrt.conn.execute("DELETE FROM access_log")


def test_no_decision_module_names_the_restricted_store():
    root = Path(__file__).resolve().parents[1] / "src" / "los"
    name = re.compile(r"\bmonitoring_information\b|los\.monitoring\b|from los import monitoring")
    found = []
    for folder in ("rules", "workflow", "calc"):
        for path in (root / folder).rglob("*.py"):
            if name.search(path.read_text(encoding="utf-8")):
                found.append(str(path.relative_to(root)))
    assert found == []


def test_monitoring_unknown_recipient_evidence_is_review_not_an_inquiry_finding(mrt):
    requested(mrt)
    mrt.store.set(
        "application_party", "AP1", "role", "Unknown", source="document", collected_by="u1", change_reason="review"
    )
    with pytest.raises(ControlError, match="needs review"):
        monitoring.record(mrt, APP, PARTY, {"sex": "female"}, by="u-officer", user_roles=["loan_officer"])
    row = monitoring.access_log_of(mrt, APP)[-1]
    assert row.action == "write" and not row.allowed and "review" in row.reason
    assert mrt.conn.execute("SELECT COUNT(*) FROM monitoring_information").fetchone()[0] == 0
