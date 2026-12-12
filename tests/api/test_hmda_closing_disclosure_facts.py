"""Exact documented Closing Disclosure facts used in HMDA."""

from decimal import Decimal

import pytest

from los.notices.closing_purchase import purchase_penalty_terms


@pytest.mark.spec("N-08", "119")
def test_hmda_closing_disclosure_penalty_months_are_not_the_display_year():
    terms = purchase_penalty_terms(
        {"prepayment_penalty": True, "penalty_terms": {"months": 18, "maximum": "1567.89"}}, 360
    )
    assert terms["prepayment_penalty_months"] == 18
    assert terms["prepayment_penalty_year_display"] == 2
    assert terms["prepayment_penalty_maximum"] == Decimal("1567.89")
    assert terms["prepayment_penalty_maximum_display"] == Decimal("1568")
    assert purchase_penalty_terms({"prepayment_penalty": False}, 360)["prepayment_penalty_months"] is None


@pytest.mark.spec("N-08", "119")
def test_hmda_closing_disclosure_penalty_requires_documented_valid_term():
    with pytest.raises(ValueError, match="exact term"):
        purchase_penalty_terms({"prepayment_penalty": True}, 360)
    with pytest.raises(ValueError, match="exact term"):
        purchase_penalty_terms({"prepayment_penalty": True, "penalty_terms": {"months": 361, "maximum": "100.00"}}, 360)


@pytest.mark.spec("119")
def test_hmda_approved_rate_uses_only_the_version_written_by_the_approval(monkeypatch):
    import sqlite3
    from datetime import UTC, datetime
    from types import SimpleNamespace

    from los.reports.hmda_fig_term_values import approved_rate_cell
    from los.reports.hmda_register_evidence import Evidence

    approved = datetime(2027, 3, 15, 14, tzinfo=UTC)
    event = SimpleNamespace(
        event_id=17,
        occurred_at=approved,
        recorded_at=approved,
        recorded_by="approver",
        payload={"state": "approved", "approved_request_ids": ["REQUEST"]},
    )
    monkeypatch.setattr("los.reports.hmda_fig_term_values.events_of", lambda *args: [event])
    with sqlite3.connect(":memory:") as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("CREATE TABLE term_set (term_set_id, rate, recorded_at, credit_request_id, stage, recorded_by)")
        conn.execute(
            "INSERT INTO term_set VALUES (12, '6.125', ?, 'REQUEST', 'approved', 'approver')", (approved.isoformat(),)
        )
        conn.execute(
            "INSERT INTO term_set VALUES (13, '7.25', ?, 'REQUEST', 'approved', 'other')", (approved.isoformat(),)
        )
        rt = SimpleNamespace(conn=conn, clock=SimpleNamespace(now=lambda: approved))
        evidence = Evidence()
        assert approved_rate_cell(rt, "APP", "REQUEST", "2027-03-31", evidence) == ["6.125", ""]
        assert {item["id"] for item in evidence.source()["fig:78"]} == {12, 17}
        assert approved_rate_cell(rt, "APP", "SIBLING", "2027-03-31") is None
        assert approved_rate_cell(rt, "APP", "REQUEST", "2027-03-14") is None


@pytest.mark.spec("119")
def test_hmda_annual_correction_preserves_the_locked_quarter_and_its_lineage(tmp_path):
    import json
    import shutil
    from datetime import datetime
    from pathlib import Path
    from zoneinfo import ZoneInfo

    from los.cli import main
    from los.clock import FixedClock
    from los.demo import run_portfolio
    from los.operations.closing_disclosure_evidence import EVIDENCE, record_closing_disclosure_evidence
    from los.operations.documents import record_document
    from los.operations.registry import Call
    from los.reports import hmda
    from los.runtime import close_runtime, open_runtime
    from los.services.disclosures import send_closing_disclosure
    from los.workflow.events import events_of
    from los.workflow.gates.g08 import lock_quarter

    db = tmp_path / "portfolio.sqlite3"
    seed = tmp_path / "seed"
    institution = Path(__file__).resolve().parents[2] / "data" / "seed" / "00-institution"
    shutil.copytree(institution, seed / institution.name)
    assert main(["load", "--db", str(db), "--seed", str(seed)]) == 0
    ids = run_portfolio(db)["08-booked-home"]
    app, request = ids["app"], ids["request"]
    zone = ZoneInfo("America/Chicago")
    clock = FixedClock(datetime(2027, 3, 31, 14, tzinfo=zone))
    rt = open_runtime(db, clock=clock)
    role = {"by": "u-comp", "user_roles": ("compliance",)}

    def quarter_snapshot():
        return tuple(
            rt.conn.execute(
                'SELECT r."row", l.sources FROM hmda_register_row r JOIN hmda_register_lineage l '
                "USING (credit_request_id, quarter) WHERE r.credit_request_id = ? AND r.quarter = '2027Q1'",
                (request,),
            ).fetchone()
        )

    try:
        hmda.build_quarter(rt, "2027Q1", **role)
        lock_quarter(rt, "2027Q1", by="u-comp")
        locked = quarter_snapshot()
        original_row, original_lineage = (json.loads(item) for item in locked)
        assert original_row["fig_values"]["77"] == ["", ""]
        assert ids["closing_disclosure"] in {item["id"] for item in original_lineage["fig:77"]}

        clock.set(datetime(2027, 4, 2, 12, tzinfo=zone))
        user = {"user_id": "u-officer"}
        document = record_document(
            Call(
                rt,
                user,
                {},
                body={
                    "document_type": "other",
                    "source": "Fictional April settlement correction for a $75 general lender credit",
                    "application_id": app,
                },
            )
        )
        (prior,) = [event for event in events_of(rt, app, EVIDENCE) if event.payload["credit_request_id"] == request]
        record_closing_disclosure_evidence(
            Call(
                rt,
                user,
                {"application_id": app, "credit_request_id": request},
                body={
                    "evidence_document_id": document["document_id"],
                    "charges": prior.payload["charges"],
                    "general_lender_credits": Decimal("75.00"),
                    "specific_lender_credits": Decimal("0.00"),
                    "settlement": prior.payload["settlement"],
                },
            )
        )
        (corrected,) = send_closing_disclosure(rt, app, by="u-closer", method="in_person", credit_request_id=request)
        report = hmda.lar_file(rt, "2027", **role, draft=True)
        (source,) = [item for item in report["cost_field_sources"] if item["credit_request_id"] == request]
        assert source["communication_id"] == corrected
        assert source["date_issued"] == "2027-04-02"
        assert source["cutoff"] == "2027-12-31"
        rows = [line.split("|") for line in report["content"].splitlines()[1:]]
        (annual,) = [row for row in rows if row[2] == original_row["uli"]]
        assert annual[76] == "75.00"
        assert quarter_snapshot() == locked
    finally:
        close_runtime(rt)
