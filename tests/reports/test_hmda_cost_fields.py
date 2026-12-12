"""HMDA values preserve disclosure amounts and distinct reporting states."""

from los.reports.hmda_cost_fields import disclosure_cells


def test_hmda_cost_fields_use_stored_actual_values():
    snapshot = {
        "closing_disclosure": {
            "costs": {"loan_costs": "1250.30", "general_lender_credits": "-150.00", "discount_points": "125.50"},
            "loan": {
                "interest_rate": "6.125",
                "term_months": 360,
                "prepayment_penalty": True,
                "prepayment_penalty_months": 30,
            },
        },
        "settlement_charges": [{"section": "f1", "paid": {"borrower_at": "250.20", "borrower_before": "10.00"}}],
    }
    cells = disclosure_cells(snapshot)
    assert [cells[str(i)][0] for i in (73, 75, 76, 77, 78, 79)] == [
        "1250.30",
        "260.20",
        "125.50",
        "150.00",
        "6.125",
        "30",
    ]
    snapshot["closing_disclosure"]["settlement"] = {"prepayment_penalty": False}
    assert disclosure_cells(snapshot)["79"][1]


def test_hmda_cost_fields_keep_zero_blank_and_review_distinct():
    snapshot = {
        "closing_disclosure": {
            "costs": {"loan_costs": "0.00", "general_lender_credits": "0.00"},
            "loan": {"interest_rate": "0", "term_months": 360, "prepayment_penalty_months": None},
            "settlement": {"prepayment_penalty": False},
        },
        "settlement_charges": [],
    }
    cells = disclosure_cells(snapshot)
    assert [cells[str(i)] for i in (73, 75, 76, 77, 78, 79)] == [
        ["0.00", ""],
        ["0", ""],
        ["", ""],
        ["", ""],
        ["0", ""],
        ["NA", ""],
    ]
    snapshot["settlement_charges"] = [{"section": "f1", "paid": {"borrower_at": "1", "borrower_before": "0"}}]
    assert disclosure_cells(snapshot)["76"][1]


def test_hmda_cost_fields_selects_scoped_verified_delivery_and_cutoff():
    import hashlib
    import json
    import sqlite3
    from datetime import UTC, date, datetime
    from types import SimpleNamespace
    from unittest.mock import patch

    from los.reports.hmda_cost_fields import select_disclosure

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE communication (communication_id, application_id, template_id, is_copy, "
        "sent_at, method, content, content_sha256, data_snapshot)"
    )
    body = "disclosure"
    snap = {"credit_request_id": "r", "date_issued": "2027-04-01", "closing_disclosure": {}}
    conn.execute(
        "INSERT INTO communication VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            "c",
            "a",
            "N-08-CD",
            0,
            "2027-04-01T12:00:00+00:00",
            "electronic",
            body,
            hashlib.sha256(body.encode()).hexdigest(),
            json.dumps(snap),
        ),
    )
    event = SimpleNamespace(
        event_id="e",
        occurred_at=datetime(2027, 4, 1, 12, tzinfo=UTC),
        recorded_at=datetime(2027, 4, 1, 12, tzinfo=UTC),
        payload={"communication_ids": ["c"], "credit_request_id": "r", "method": "electronic"},
    )
    rt = SimpleNamespace(conn=conn, clock=SimpleNamespace(now=lambda: datetime(2027, 8, 1, tzinfo=UTC)))
    with patch("los.workflow.events.events_of", return_value=[event]):
        assert select_disclosure(rt, "a", "r", date(2027, 3, 31))[0] is None
        assert select_disclosure(rt, "a", "r", date(2027, 12, 31))[0] == snap
        assert select_disclosure(rt, "a", "other", date(2027, 12, 31))[0] is None
        late = {**snap, "date_issued": "2027-07-01", "closing_disclosure": {"costs": {"loan_costs": "20"}}}
        conn.execute(
            "INSERT INTO communication VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                "later",
                "a",
                "N-08-CD",
                0,
                "2027-07-01T12:00:00+00:00",
                "electronic",
                body,
                hashlib.sha256(body.encode()).hexdigest(),
                json.dumps(late),
            ),
        )
        later_event = SimpleNamespace(
            event_id="later-event",
            occurred_at=datetime(2027, 7, 1, 12, tzinfo=UTC),
            recorded_at=datetime(2027, 7, 1, 12, tzinfo=UTC),
            payload={"communication_ids": ["later"], "credit_request_id": "r", "method": "electronic"},
        )
        with patch("los.workflow.events.events_of", return_value=[event, later_event]):
            assert select_disclosure(rt, "a", "r", date(2027, 6, 30))[0] == snap
            assert select_disclosure(rt, "a", "r", date(2027, 12, 31))[0] == late


def test_hmda_cost_fields_application_and_provenance():
    from datetime import date
    from unittest.mock import patch

    from los.reports.hmda_cost_fields import apply_cost_fields
    from los.reports.hmda_register_evidence import Evidence

    snapshot = {
        "closing_disclosure": {
            "costs": {"loan_costs": "0.00", "general_lender_credits": "0.00", "discount_points": "0"},
            "loan": {"interest_rate": "6.5", "term_months": 360, "prepayment_penalty": False},
            "settlement": {"atr_subject": True},
        },
        "settlement_charges": [],
    }
    source = {"communication_id": "c", "event_id": "e", "sha256": "digest", "date_issued": "2027-01-01"}
    row = {
        "application_id": "a",
        "credit_request_id": "r",
        "action_taken_external": "1",
        "business_purpose_flag": False,
        "fig_values": {"108": ["2", ""], "109": ["2", ""]},
    }
    evidence = Evidence()
    with patch("los.reports.hmda_cost_fields.select_disclosure", return_value=(snapshot, source)):
        apply_cost_fields(None, row, date(2027, 3, 31), evidence=evidence)
    assert row["fig_values"]["73"] == ["0.00", ""]
    assert row["fig_values"]["74"] == ["NA", ""]
    assert row["fig_values"]["76"] == ["", ""]
    assert row["fig_values"]["79"] == ["NA", ""]
    assert {item["id"] for item in evidence.source()["fig:73"]} >= {"c", "e", "digest"}


def test_hmda_cost_fields_demo_booked_home(tmp_path):
    import json
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from los.cli import main
    from los.clock import FixedClock
    from los.demo import run_portfolio
    from los.reports import hmda
    from los.runtime import close_runtime, open_runtime

    db = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    portfolio = run_portfolio(db)
    ids = portfolio["08-booked-home"]
    rt = open_runtime(db, clock=FixedClock(datetime(2027, 4, 1, 12, tzinfo=ZoneInfo("America/Chicago"))))
    try:
        row = hmda.build_row(rt, ids["request"], by="u-compliance", user_roles=["compliance"])
        stored = json.loads(
            rt.conn.execute(
                "SELECT data_snapshot FROM communication WHERE communication_id = ?", (ids["closing_disclosure"],)
            ).fetchone()[0]
        )
        expected = disclosure_cells(stored)
        assert (row["business_purpose_flag"], row["fig_values"].get("108"), row["fig_values"].get("109")) == (
            False,
            ["2", ""],
            ["2", ""],
        )
        assert {str(n): row["fig_values"][str(n)] for n in (73, 75, 76, 77, 78, 79)} == expected
        denied = hmda.build_row(
            rt, portfolio["10-denied-scored"]["request"], by="u-compliance", user_roles=["compliance"]
        )
        assert [denied["fig_values"][str(n)][0] for n in (73, 75, 76, 77, 78, 79)] == ["NA"] * 6
    finally:
        close_runtime(rt)
