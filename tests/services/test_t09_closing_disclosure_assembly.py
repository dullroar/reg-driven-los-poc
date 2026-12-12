"""A supported fixed purchase uses documented final transaction amounts."""

from datetime import UTC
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


def test_closing_disclosure_assembly_refuses_mismatched_tables():
    with pytest.raises(ValueError, match="same cash-to-close table"):
        assemble_closing_disclosure({"alternative_cash_table": True}, {"table": "purchase"}, {})


@pytest.mark.spec("N-08")
def test_closing_disclosure_assembly_uses_actual_payoffs_for_the_alternative_table():
    estimate = {
        "alternative_cash_table": True,
        "cash_to_close": {
            "loan_amount": "200000",
            "closing_costs": "-6000",
            "payoffs": "-180000.50",
            "cash_to_close": "13999.50",
        },
        "cash_to_close_display": {
            "loan_amount": "200000",
            "closing_costs": "-6000",
            "payoffs": "-180001",
            "cash_to_close": "13999",
        },
    }
    settlement = {"table": "alternative", "loan_amount": "200000", "payoffs": "180000.49"}
    allocation = {"borrower_closing_costs": D("6000"), "borrower_paid_before": D("400")}
    result = assemble_closing_disclosure(estimate, settlement, allocation)
    rows = {row["key"]: row for row in result["cash_to_close_comparison"]}
    assert rows["payoffs"]["estimate_exact"] == D("-180000.50")
    assert rows["payoffs"]["final"] == D("-180000.49")
    assert rows["payoffs"]["changed"] is True
    assert rows["cash_to_close"]["final"] == D("14399.51")
    assert rows["cash_to_close"]["final_direction"] == "to the borrower"
    assert rows["closing_costs_financed"]["final"] == D("5600")


def test_closing_disclosure_evidence_selection_is_request_scoped_and_as_of(monkeypatch):
    from datetime import datetime
    from types import SimpleNamespace

    from los.notices.closing_disclosure import settlement_evidence

    instant = datetime(2027, 3, 10, tzinfo=UTC)
    doc_exists = SimpleNamespace(fetchone=lambda: (1,))
    rt = SimpleNamespace(
        conn=SimpleNamespace(execute=lambda *args: doc_exists), clock=SimpleNamespace(now=lambda: instant)
    )

    def event(identifier, request, occurred, recorded):
        return SimpleNamespace(
            event_id=identifier,
            payload={"credit_request_id": request},
            occurred_at=occurred,
            recorded_at=recorded,
            evidence_document_ids=("DOC",),
        )

    before = datetime(2027, 3, 9, tzinfo=UTC)
    after = datetime(2027, 3, 11, tzinfo=UTC)
    rows = [event(1, "one", before, before), event(2, "two", instant, instant), event(3, "one", before, after)]
    monkeypatch.setattr("los.workflow.events.events_of", lambda *args: rows)
    assert settlement_evidence(rt, "app", "one", as_of=instant).event_id == 1


def test_closing_disclosure_purchase_data_joins_exact_baseline_to_documented_settlement(monkeypatch):
    from datetime import UTC, datetime
    from types import SimpleNamespace

    from los.notices.closing_disclosure import settlement_comparison

    instant = datetime(2027, 3, 10, tzinfo=UTC)
    estimate = {
        "alternative_cash_table": False,
        "cash_to_close": {
            "closing_costs": "0",
            "closing_costs_financed": "0",
            "down_payment": "20000",
            "deposit": "-5000",
            "funds_for_borrower": "0",
            "seller_credits": "0",
            "other_adjustments": "0",
            "cash_to_close": "15000",
        },
        "cash_to_close_display": {
            "closing_costs": "0",
            "closing_costs_financed": "0",
            "down_payment": "20000",
            "deposit": "-5000",
            "funds_for_borrower": "0",
            "seller_credits": "0",
            "other_adjustments": "0",
            "cash_to_close": "15000",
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
    evidence = SimpleNamespace(
        event_id=12,
        payload={
            "settlement": settlement,
            "charges": [],
            "general_lender_credits": "0",
            "specific_lender_credits": "0",
        },
    )
    monkeypatch.setattr("los.notices.closing_disclosure.settlement_evidence", lambda *args, **kwargs: evidence)
    monkeypatch.setattr(
        "los.notices.closing_baseline.select_closing_disclosure_baseline",
        lambda *args: ({"communication_id": "LE1"}, estimate),
    )
    monkeypatch.setattr("los.workflow.events.events_of", lambda *args: [])
    rt = SimpleNamespace(conn=SimpleNamespace(execute=lambda *args: SimpleNamespace(fetchall=lambda: [])))
    result = settlement_comparison(rt, "app", "request", as_of=instant)
    assert result["loan_estimate_communication_id"] == "LE1"
    assert result["settlement_evidence_event_id"] == 12
    assert result["cash_to_close_comparison"][-1]["final"] == D("15000")


@pytest.mark.spec("N-08", "DL-07a")
def test_closing_disclosure_paid_refund_matches_locked_cure_and_lender_credit(monkeypatch):
    from datetime import datetime
    from types import SimpleNamespace

    from los.operations.closing_disclosure_evidence import verified_settlement_refund

    paid = datetime(2027, 3, 10, tzinfo=UTC)
    closed = datetime(2027, 3, 9, tzinfo=UTC)
    row = SimpleNamespace(
        occurred_at=closed, recorded_at=closed, payload={"tolerance_results": {"request": {"refund": "75"}}}
    )
    monkeypatch.setattr("los.operations.closing_disclosure_evidence.events_of", lambda *args: [row])
    db = SimpleNamespace(execute=lambda *args: SimpleNamespace(fetchone=lambda: ("paid-document",)))
    rt = SimpleNamespace(conn=db)
    evidence = {"amount": "75", "occurred_at": paid.isoformat(), "document_id": "paid-document"}
    assert verified_settlement_refund(rt, "app", "request", evidence, D("80"), as_of=paid)["amount"] == "75.00"
    with pytest.raises(ValueError, match="general lender credit"):
        verified_settlement_refund(rt, "app", "request", evidence, D("74"), as_of=paid)
    with pytest.raises(ValueError, match="locked tolerance cure"):
        verified_settlement_refund(rt, "app", "other-request", evidence, D("80"), as_of=paid)
    with pytest.raises(ValueError, match="locked tolerance cure"):
        verified_settlement_refund(rt, "app", "request", {**evidence, "amount": "74"}, D("80"), as_of=paid)
