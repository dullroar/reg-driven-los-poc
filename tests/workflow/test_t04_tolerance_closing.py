# ruff: noqa: F811
"""The actual closing event locks the calculation and previews cannot create it."""

from decimal import Decimal

from los.calc.tolerance import ToleranceResult
from los.services.decision import accept_commitment
from los.workflow.closing import consummate
from los.workflow.events import events_of
from tests.workflow.test_closing import APP, DAY, REQUEST, crt  # noqa: F401


def test_tolerance_consummation_locks_request_result(crt, monkeypatch):
    monkeypatch.setattr(
        "los.services.tolerance.preview",
        lambda rt, app, request, at=None: ToleranceResult(Decimal("150"), Decimal("0"), Decimal("0"), Decimal("150")),
    )
    accept_commitment(crt, APP, by="u-closer")
    consummate(crt, APP, by="u-closer", consummation_date=DAY)
    (event,) = events_of(crt, APP, "EV-16")
    assert event.payload["tolerance_results"][REQUEST]["refund"] == "150"


def test_tolerance_consummation_opens_request_occurrence(crt, monkeypatch):
    monkeypatch.setattr(
        "los.services.tolerance.preview",
        lambda rt, app, request, at=None: ToleranceResult(Decimal("150"), Decimal("0"), Decimal("0"), Decimal("150")),
    )
    accept_commitment(crt, APP, by="u-closer")
    consummate(crt, APP, by="u-closer", consummation_date=DAY)
    (close,) = events_of(crt, APP, "EV-16")
    (occurrence,) = events_of(crt, APP, "tolerance_cure_occurrence")
    assert occurrence.payload["consummation_event_id"] == close.event_id
    assert occurrence.payload["credit_request_id"] == REQUEST


def test_tolerance_real_consummation_creates_150_cure_due_60_days(crt):
    from datetime import date

    from los.deadlines.engine import deadlines_of
    from los.services import disclosures
    from los.services.trid_completion import record_tolerance_evidence
    from tests.services.test_disclosures import at
    from tests.workflow.test_closing import _determine, _fact, _row

    _determine(crt, "AR-04", REQUEST, "covered")
    _fact(crt, "party", "P1", "legal_name", "Test Borrower")
    _fact(crt, "application_party", "AP1", "liability", "primary")
    _fact(crt, "credit_request", REQUEST, "requested_amount", Decimal("400000"))
    _fact(crt, "credit_request", REQUEST, "term_months", 240)
    _fact(crt, "credit_request", REQUEST, "payment_frequency", "monthly")
    _fact(crt, "credit_request", REQUEST, "first_payment_date", date(2027, 4, 1))
    _fact(crt, "credit_request", REQUEST, "maturity_date", date(2047, 3, 1))
    _row(crt, "pricing_terms", "PTERM", credit_request_id=REQUEST)
    _fact(crt, "pricing_terms", "PTERM", "note_rate", Decimal("5.25"))
    _row(crt, "fee", "FEE150", credit_request_id=REQUEST)
    _fact(crt, "fee", "FEE150", "fee_type", "credit_report")
    _fact(crt, "fee", "FEE150", "amount", Decimal("100"))
    _fact(crt, "fee", "FEE150", "tolerance_bucket", "zero", source="system_derived")
    disclosures.send_loan_estimate(crt, APP, by="u-closer", method="us_mail", sent_at=at(2027, 2, 10))
    disclosures.send_closing_disclosure(crt, APP, by="u-closer", method="us_mail", sent_at=at(2027, 2, 19))
    disclosures.record_closing_disclosure_receipt(crt, APP, at(2027, 2, 23), by="u-closer")
    _row(crt, "document", "FINAL")
    record_tolerance_evidence(
        crt,
        APP,
        {
            "credit_request_id": REQUEST,
            "evidence_document_id": "FINAL",
            "charges": [{"fee_id": "FEE150", "amount": "250", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": True,
        },
        by="u-closer",
    )
    accept_commitment(crt, APP, by="u-closer")
    consummate(crt, APP, by="u-closer", consummation_date=DAY)
    (close,) = events_of(crt, APP, "EV-16")
    assert Decimal(close.payload["tolerance_results"][REQUEST]["refund"]) == Decimal("150")
    (child,) = events_of(crt, APP, "tolerance_cure_occurrence")
    (duty,) = [
        row
        for row in deadlines_of(crt, APP)
        if row.deadline_rule_id == "DL-07a" and row.cls == "M" and row.trigger_event_id == child.event_id
    ]
    assert duty.due_at == date(2027, 4, 30)


def test_tolerance_after_closing_reads_locked_result(crt, monkeypatch):
    from los.services.tolerance import preview

    result = ToleranceResult(Decimal("150"), Decimal("0"), Decimal("0"), Decimal("150"))
    monkeypatch.setattr("los.services.tolerance.preview", lambda rt, app, request, at=None: result)
    accept_commitment(crt, APP, by="u-closer")
    consummate(crt, APP, by="u-closer", consummation_date=DAY)
    monkeypatch.undo()
    assert preview(crt, APP, REQUEST).refund == Decimal("150")
