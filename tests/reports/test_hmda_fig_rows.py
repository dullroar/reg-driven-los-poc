"""FIG row source selection and missing-evidence behavior."""

import sqlite3
from datetime import UTC, date, datetime
from types import SimpleNamespace
from unittest.mock import patch

from los import monitoring
from los.reports.hmda import _application_date
from los.reports.hmda_fig_rows import applicant_slots, fig_values


def fixture():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    for sql in (
        "CREATE TABLE application_party (id TEXT, application_id TEXT, party_id TEXT)",
        "CREATE TABLE credit_decision (id TEXT, application_id TEXT)",
        "CREATE TABLE credit_report (id TEXT, party_id TEXT)",
        "CREATE TABLE credit_score (id TEXT, credit_report_id TEXT)",
    ):
        conn.execute(sql)
    values = {}

    def fact(_rt, entity, identifier, key):
        return values.get((entity, identifier, key))

    return SimpleNamespace(conn=conn), values, fact


def test_explicit_roles_not_sorted_id_and_ambiguous_first_coapplicant():
    rt, values, fact = fixture()
    rt.conn.executemany(
        "INSERT INTO application_party VALUES (?, 'a', ?)", [("z", "primary"), ("a", "co"), ("b", "other")]
    )
    values.update(
        {
            ("application_party", "z", "role"): "applicant",
            ("application_party", "a", "role"): "co_applicant",
            ("application_party", "b", "role"): "guarantor",
        }
    )
    slots = applicant_slots(rt, "a", fact)
    assert (slots["applicant_id"], slots["co_applicant_id"]) == ("primary", "co")
    values[("application_party", "b", "role")] = "co_applicant"
    assert applicant_slots(rt, "a", fact)["co_applicant_state"] == "unknown"


def test_action_sentinels_and_unrelated_score_do_not_prove_use():
    rt, values, fact = fixture()
    slots = {"applicant_id": "p", "co_applicant_id": None, "co_applicant_state": "none"}
    assert fig_values(rt, "a", slots, "4", fact, credit_request_id="cr")["63"] == ["8888", ""]
    rt.conn.execute("INSERT INTO credit_decision VALUES ('d', 'a')")
    rt.conn.execute("INSERT INTO credit_report VALUES ('r', 'other')")
    rt.conn.execute("INSERT INTO credit_score VALUES ('s', 'r')")
    values[("credit_decision", "d", "credit_reports_used")] = [{"credit_report_id": "r", "credit_score_ids": ["s"]}]
    values[("credit_score", "s", "score")] = 720
    with patch(
        "los.reports.hmda_fig_rows.events_of",
        return_value=[SimpleNamespace(payload={"decision_id": "d", "affected_request_ids": ["cr"]})],
    ):
        result = fig_values(rt, "a", slots, "1", fact, credit_request_id="cr")
        assert result["62"][1] and result["63"] == ["9999", ""]
        rt.conn.execute("UPDATE credit_report SET party_id = 'p'")
        values[("credit_score", "s", "model_name")] = "FICO Score"
        values[("credit_score", "s", "model_version")] = "8"
        result = fig_values(rt, "a", slots, "1", fact, credit_request_id="cr")
        assert result["62"] == ["720", ""] and result["64"] == ["12", ""]
        assert fig_values(rt, "a", slots, "1", fact, credit_request_id="sibling")["62"][1]
        for reserved in (1111, 7777, 8888, 9999):
            values[("credit_score", "s", "score")] = reserved
            assert fig_values(rt, "a", slots, "1", fact, credit_request_id="cr")["62"][1]
        values[("credit_decision", "d", "adverse_reasons")] = ["credit_history", "delinquency", "collateral_value"]
        result = fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")
        assert [result[str(i)][0] for i in range(68, 72)] == ["3", "4", "", ""]
        values[("credit_decision", "d", "adverse_reasons")] = ["repayment_capacity"]
        assert fig_values(rt, "a", slots, "3", fact, credit_request_id="cr")["68"][1]


def test_received_date_and_age_use_institution_zone():
    rt, values, fact = fixture()
    received = datetime(2027, 1, 1, 2, tzinfo=UTC)
    values[("application", "a", "received_at")] = received
    values[("party", "p", "date_of_birth")] = date(2000, 1, 1)
    rt.store = SimpleNamespace(
        get=lambda entity, key, attr: (
            SimpleNamespace(value=values[(entity, key, attr)]) if (entity, key, attr) in values else None
        )
    )
    assert _application_date(rt, "a") == date(2026, 12, 31)
    assert monitoring._age(rt, "a", "p") == 26
