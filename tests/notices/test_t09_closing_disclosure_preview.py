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
        lambda rt, app, request, as_of: {"cash_to_close_comparison": [row], "settlement": {"loan_amount": "400000"}},
    )
    data = content.n08_cd_data(app_rt, APP)
    assert data["cash_to_close_comparison"] == [row]
