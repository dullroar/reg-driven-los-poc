# ruff: noqa: F811
"""The actual closing event locks the calculation and previews cannot create it."""

from decimal import Decimal

import pytest

from los.calc.tolerance import ToleranceResult
from los.services.decision import accept_commitment
from los.workflow.closing import consummate
from los.workflow.events import events_of
from tests.workflow.test_closing import APP, DAY, REQUEST, crt  # noqa: F401


@pytest.fixture
def dated_closing_runtime(rt):
    """Stage the original closing fixture before its historical notice."""
    from tests.services.test_disclosures import at

    rt.clock.set(at(2027, 2, 10))
    # Synthetic historical observation for this dated fixture; no future APOR is used.
    rt.conn.execute(
        "INSERT INTO apor (table_date, rate_type, term_years, apor) VALUES (?, ?, ?, ?)",
        ("2027-02-08", "fixed", 30, "6.550"),
    )
    return crt.__wrapped__(rt)


def _prepare_closing_loan_estimate(rt):
    """Add documented LE facts without rerunning the staged closing rules."""
    from datetime import date
    from decimal import ROUND_CEILING, ROUND_HALF_UP, localcontext

    from los.calc.apr import apr
    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.originators import record_involvement
    from los.operations.registry import Call
    from los.services import pricing
    from tests.services.test_disclosures import at
    from tests.workflow.test_closing import _determine, _fact, _row

    _fact(rt, "credit_request", REQUEST, "term_months", 120)
    _fact(rt, "credit_request", REQUEST, "maturity_date", date(2037, 3, 1))
    _fact(rt, "credit_request", REQUEST, "expected_closing_date", date(2027, 3, 1))
    _fact(rt, "pricing_terms", "PTERM", "rate_type", "fixed")
    _fact(rt, "pricing_terms", "PTERM", "rate_set_date", date(2027, 2, 10))
    _fact(rt, "pricing_terms", "PTERM", "accrual_basis", "actual_365")
    for field, value in {
        "paid_by": "applicant",
        "paid_to_category": "third_party",
        "disclosure_section": "f2",
        "finance_charge_evidence": {"cash_comparable_amount": "100", "prepaid": True},
        "tolerance_evidence": {
            "kind": "service",
            "service": "Credit report",
            "required": True,
            "may_shop": False,
            "payee": "third_party",
            "bona_fide": True,
            "best_information": True,
            "estimate_basis": "fictional quote",
        },
    }.items():
        _fact(rt, "fee", "FEE150", field, value)
    pricing.derive_fee_flags(rt, "FEE150", by="u-closer")
    with localcontext() as context:
        context.prec = 50
        principal, rate, term = Decimal("400000"), Decimal("5.25"), 120
        monthly_rate = rate / Decimal(1200)
        payment = (principal * monthly_rate / (1 - (1 + monthly_rate) ** -term)).quantize(
            Decimal("0.01"), ROUND_CEILING
        )
        balance, schedule = principal, []
        for index in range(term):
            interest = (balance * monthly_rate).quantize(Decimal("0.01"), ROUND_HALF_UP)
            principal_paid = payment - interest if index < term - 1 else balance
            balance -= principal_paid
            schedule.append({"principal": str(principal_paid), "interest": str(interest), "mortgage_insurance": "0"})
    calculation = {
        "source": "fictional equal-month pricing worksheet",
        "regular_monthly_timing": True,
        "prepaid_interest": "0",
        "fee_allocations": [{"fee_id": "FEE150", "borrower_amount": "100", "financed": False, "prepaid": True}],
        "specific_credits": [],
        "schedule": schedule,
    }
    from los.workflow.closing import record_executed_terms
    from los.workflow.terms import record_terms
    from tests.workflow.test_closing import TERMS

    accurate_terms = {**TERMS, "payment_amount": str(payment)}
    record_terms(rt, REQUEST, "approved", accurate_terms, by="u-appr")
    record_executed_terms(rt, REQUEST, accurate_terms, by="u-closer")
    _fact(rt, "pricing_terms", "PTERM", "calculation_evidence", calculation)
    pricing.derive_pricing(rt, REQUEST, by="u-closer")
    result = rt.store.get("pricing_terms", "PTERM", "loan_calculation_result").value
    rt.store.set(
        "pricing_terms",
        "PTERM",
        "apr",
        apr(
            Decimal(result["amount_financed"]),
            [Decimal(row["principal_and_interest"]) for row in result["projected_periods"]],
        ),
        source="system_derived",
        collected_by="u-closer",
    )
    _row(rt, "address", "T04-MAIL", party_id="P1")
    for field, value in {
        "address_type": "mailing",
        "line1": "Example Road",
        "city": "Sampletown",
        "state": "ST",
        "postal_code": "00000",
    }.items():
        _fact(rt, "address", "T04-MAIL", field, value)
    _fact(
        rt,
        "collateral",
        "COL1",
        "address",
        {"line1": "Property Road", "city": "Sampletown", "state": "ST", "postal_code": "00000"},
    )
    _determine(rt, "AR-07", REQUEST, "does_not_apply", appraisal_copies_required=False)
    rt.conn.execute(
        "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
        ("t04-officer", "Fictional Officer", '["loan_officer"]'),
    )
    _row(rt, "document", "T04-LE-EVIDENCE")
    path = {"application_id": APP, "credit_request_id": REQUEST}
    involvement = record_involvement(
        Call(
            rt,
            {"user_id": "u-closer"},
            path,
            body={
                "originator_user_id": "t04-officer",
                "nmlsr_identifier": "123456",
                "reporting_basis": {
                    "source": "fictional origination record",
                    "effective_from": "2027-01-01",
                    "assessed_on": "2027-02-10",
                    "acted_as_mlo": True,
                    "primary_responsibility": True,
                    "identifier_source": "fictional record",
                },
            },
        )
    )["involvement_id"]
    body = {
        "evidence_document_id": "T04-LE-EVIDENCE",
        "rate_locked": False,
        "escrow_required": False,
        "cost_offer_expires_at": at(2027, 2, 25),
        "transaction": {
            "purchases_property": True,
            "has_seller": True,
            "refinances_same_property": False,
            "new_construction": False,
            "sale_price": "450000",
            "loan_type": "Conventional",
            "product_features": [],
        },
        "contract": {
            "principal_may_increase": False,
            "rate_may_increase": False,
            "payment_may_increase": False,
            "prepayment_penalty": False,
            "balloon_payment": False,
            "payment_changes_other_than_rate": False,
            "seasonal": False,
            "assumable": False,
            "late_days": 15,
            "late_charge": "5",
            "late_charge_unit": "percent",
            "servicing": "retain",
        },
        "contact": {
            "involvement_id": involvement,
            "officer_email": "officer@example.invalid",
            "officer_phone": "555-0100",
            "creditor_identifier_status": "not_assigned",
            "broker_present": False,
        },
        "purchase": {
            "assumed_loans": "0",
            "third_party_payments": "450000",
            "deposit": "0",
            "seller_credits": "0",
            "other_adjustments": "0",
            "specific_lender_credits": "0",
            "general_lender_credits": "0",
            "property_tax_monthly": "100",
            "insurance_monthly": "50",
            "assessments_monthly": "0",
            "tax_basis": "Post-closing assessed value",
            "insurance_basis": "Replacement cost",
            "all_required_settlement_costs_identified": True,
            "appraisal_applies": False,
            "signature_line": False,
            "homeowners_insurance_statement": False,
        },
    }
    record_loan_estimate_evidence(Call(rt, {"user_id": "u-closer"}, path, body=body))


def test_tolerance_consummation_locks_request_result(crt, monkeypatch):
    monkeypatch.setattr(
        "los.services.tolerance.preview",
        lambda rt, app, request, at=None, require_final=False: ToleranceResult(
            Decimal("150"), Decimal("0"), Decimal("0"), Decimal("150")
        ),
    )
    accept_commitment(crt, APP, by="u-closer")
    consummate(crt, APP, by="u-closer", consummation_date=DAY)
    (event,) = events_of(crt, APP, "EV-16")
    assert event.payload["tolerance_results"][REQUEST]["refund"] == "150"


def test_tolerance_consummation_opens_request_occurrence(crt, monkeypatch):
    monkeypatch.setattr(
        "los.services.tolerance.preview",
        lambda rt, app, request, at=None, require_final=False: ToleranceResult(
            Decimal("150"), Decimal("0"), Decimal("0"), Decimal("150")
        ),
    )
    accept_commitment(crt, APP, by="u-closer")
    consummate(crt, APP, by="u-closer", consummation_date=DAY)
    (close,) = events_of(crt, APP, "EV-16")
    (occurrence,) = events_of(crt, APP, "tolerance_cure_occurrence")
    assert occurrence.payload["consummation_event_id"] == close.event_id
    assert occurrence.payload["credit_request_id"] == REQUEST


def test_tolerance_real_consummation_creates_150_cure_due_60_days(dated_closing_runtime):
    crt = dated_closing_runtime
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
    _prepare_closing_loan_estimate(crt)
    disclosures.send_loan_estimate(crt, APP, by="u-closer", method="us_mail", sent_at=at(2027, 2, 10))
    crt.clock.set(at(2027, 2, 19))
    _row(crt, "document", "PRELIMINARY")
    record_tolerance_evidence(
        crt,
        APP,
        {
            "credit_request_id": REQUEST,
            "evidence_document_id": "PRELIMINARY",
            "charges": [{"fee_id": "FEE150", "amount": "200", "obtained": True}],
            "estimated_specific_credits": "0",
            "estimated_general_credits": "0",
            "actual_specific_credits": "0",
            "actual_general_credits": "0",
            "prior_refund": "0",
            "settlement_final": False,
        },
        by="u-closer",
    )
    from los.services.tolerance import preview

    assert preview(crt, APP, REQUEST).refund == Decimal("100")
    assert not events_of(crt, APP, "EV-16")
    disclosures.send_closing_disclosure(crt, APP, by="u-closer", method="us_mail", sent_at=at(2027, 2, 19))
    crt.clock.set(crt.clock._checked(crt.clock.now().replace(month=3, day=1, hour=9)))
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
    monkeypatch.setattr("los.services.tolerance.preview", lambda rt, app, request, at=None, require_final=False: result)
    accept_commitment(crt, APP, by="u-closer")
    consummate(crt, APP, by="u-closer", consummation_date=DAY)
    monkeypatch.undo()
    assert preview(crt, APP, REQUEST).refund == Decimal("150")


def test_tolerance_lock_keeps_per_charge_excess(crt, monkeypatch):
    result = ToleranceResult(
        Decimal("150"),
        Decimal("0"),
        Decimal("0"),
        Decimal("150"),
        zero_charge_excesses={"fee-a": Decimal("100"), "fee-b": Decimal("50")},
    )
    monkeypatch.setattr("los.services.tolerance.preview", lambda rt, app, request, at=None, require_final=False: result)
    accept_commitment(crt, APP, by="u-closer")
    consummate(crt, APP, by="u-closer", consummation_date=DAY)
    (event,) = events_of(crt, APP, "EV-16")
    assert event.payload["tolerance_results"][REQUEST]["zero_charge_excesses"] == {"fee-a": "100", "fee-b": "50"}
