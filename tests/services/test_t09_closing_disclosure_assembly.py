"""A supported fixed purchase uses documented final transaction amounts."""

from decimal import Decimal as D

import pytest

from los.notices.closing_disclosure import assemble_closing_disclosure


def test_closing_disclosure_assembly_uses_actual_purchase_and_exact_estimate():
    estimate = {
        "alternative_cash_table": False,
        "cash_to_close": {
            "closing_costs": "100.49",
            "closing_costs_financed": "0",
            "down_payment": "20000",
            "deposit": "-5000",
            "funds_for_borrower": "0",
            "seller_credits": "0",
            "other_adjustments": "0",
            "cash_to_close": "15100.49",
        },
        "cash_to_close_display": {
            "closing_costs": "100",
            "closing_costs_financed": "0",
            "down_payment": "20000",
            "deposit": "-5000",
            "funds_for_borrower": "0",
            "seller_credits": "0",
            "other_adjustments": "0",
            "cash_to_close": "15100",
        },
    }
    settlement = {
        "table": "purchase",
        "loan_amount": "80000",
        "sale_price": "100000",
        "assumed_loans": "0",
        "third_party_payments": "100000",
        "deposit": "5000",
        "seller_credits": "0",
        "other_adjustments": "0",
        "closing_date": "2027-03-20",
        "disbursement_date": "2027-03-20",
        "settlement_agent": "Example",
        "settlement_file_number": "F1",
    }
    allocation = {
        "borrower_closing_costs": D("100.50"),
        "borrower_paid_before": D("0"),
        "lines": [],
        "general_lender_credits": D("0"),
    }
    document = assemble_closing_disclosure(estimate, settlement, allocation, cost_references=("Total Loan Costs",))
    first = document["cash_to_close_comparison"][0]
    assert first["estimate_exact"] == D("100.49")
    assert first["estimate_display"] == "100"
    assert first["final"] == D("100.50")
    assert first["changed"] is True
    assert document["settlement"]["loan_amount"] == "80000"


def test_closing_disclosure_assembly_refuses_alternative_or_missing_actual_values():
    with pytest.raises(ValueError, match="purchase"):
        assemble_closing_disclosure({"alternative_cash_table": True}, {"table": "purchase"}, {})
