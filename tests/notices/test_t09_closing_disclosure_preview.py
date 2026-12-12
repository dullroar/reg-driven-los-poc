# ruff: noqa: F811
"""The CD summary prints a documented cash comparison when available."""

from decimal import Decimal

from los.notices import content
from los.notices.render import render
from tests.notices.test_n04_n11 import APP, app_rt  # noqa: F401


def test_closing_disclosure_summary_prints_documented_comparison(app_rt):
    data = content.n08_cd_data(app_rt, APP)
    data["cash_to_close_comparison"] = [
        {
            "label": "Total Closing Costs",
            "estimate_display": "100",
            "final_display": "100.50",
            "changed": True,
            "description": "See Total Loan Costs.",
        },
        {
            "label": "Cash to Close",
            "estimate_display": "100",
            "final_display": "100.50",
            "changed": None,
            "description": None,
        },
    ]
    data["settlement"] = {
        "closing_date": "2027-03-20",
        "disbursement_date": "2027-03-20",
        "settlement_agent": "Example Settlement",
        "settlement_file_number": "F1",
        "loan_amount": Decimal("1000"),
    }
    text = render("N-08-CD", data).text
    assert "Total Closing Costs: 100 | 100.50 | Yes" in text
    assert "See Total Loan Costs." in text
    assert "Cash to Close: 100 | 100.50" in text
    assert "Example Settlement" in text


def test_closing_disclosure_preview_joins_only_its_documented_request(app_rt, monkeypatch):
    from los.operations.closing_disclosure_evidence import EVIDENCE
    from los.workflow.events import record_event

    record_event(app_rt, APP, EVIDENCE, by="u1", payload={"credit_request_id": "CR1"})
    row = {
        "label": "Cash to Close",
        "estimate_display": "100",
        "final_display": "100.00",
        "changed": None,
        "description": None,
    }
    monkeypatch.setattr(
        "los.notices.closing_disclosure.purchase_settlement_comparison",
        lambda rt, app, request, as_of, tolerance: {
            "cash_to_close_comparison": [row],
            "settlement": {"loan_amount": "400000"},
        },
    )
    data = content.n08_cd_data(app_rt, APP)
    assert data["cash_to_close_comparison"] == [row]


def test_closing_disclosure_summary_distinguishes_excess_refund_and_previous_cure(app_rt, monkeypatch):
    from los.calc.tolerance import ToleranceResult

    result = ToleranceResult(Decimal("60"), Decimal("30"), Decimal("10"), Decimal("75"))
    monkeypatch.setattr("los.services.tolerance.preview", lambda *args, **kwargs: result)
    data = content.n08_cd_data(app_rt, APP)
    assert data["tolerance_excess"] == "100"
    assert data["tolerance_refund"] == "75"
    assert data["tolerance_already_cured"] == "25"


def test_closing_disclosure_preview_attaches_verified_wait_evidence(app_rt, monkeypatch):
    from los.operations.closing_disclosure_evidence import EVIDENCE
    from los.workflow.events import record_event

    baseline = content.n08_cd_data(app_rt, APP)
    record_event(app_rt, APP, EVIDENCE, by="u1", payload={"credit_request_id": "CR1"})
    monkeypatch.setattr(
        "los.notices.closing_disclosure.purchase_settlement_comparison",
        lambda *args, **kwargs: {
            "settlement": {"loan_amount": "400000", "product": "Fixed Rate", "prepayment_penalty": False},
            "settlement_charges": [
                {"fee_id": item["fee_id"], "amount": item["amount"]} for item in baseline["tolerance_charges"]
            ],
        },
    )
    monkeypatch.setattr(
        "los.notices.corrected_closing_disclosure.current_dated_wait_snapshot",
        lambda *args, **kwargs: {"credit_request_id": "CR1", "apr": "7.0"},
    )
    data = content.n08_cd_data(app_rt, APP)
    assert data["cd_wait_evidence"]["credit_request_id"] == "CR1"


def test_closing_disclosure_date_issued_uses_actual_send_date(app_rt):
    import json
    from datetime import UTC, datetime

    from los.services.disclosures import send_closing_disclosure

    sent = datetime(2027, 3, 2, 2, tzinfo=UTC)
    identifier = send_closing_disclosure(app_rt, APP, by="u1", method="in_person", sent_at=sent)[0]
    row = app_rt.conn.execute(
        "SELECT data_snapshot FROM communication WHERE communication_id = ?", (identifier,)
    ).fetchone()
    assert json.loads(row["data_snapshot"])["date_issued"] == "2027-03-01"


def test_closing_disclosure_correction_refuses_without_actual_wait_evidence(app_rt):
    import pytest

    from los.errors import FactError
    from los.services.disclosures import send_closing_disclosure

    send_closing_disclosure(app_rt, APP, by="u1", method="in_person")
    with pytest.raises(FactError, match="corrected.*evidence"):
        send_closing_disclosure(app_rt, APP, by="u1", method="in_person")
