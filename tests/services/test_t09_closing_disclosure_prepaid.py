"""A settlement charge must match the executed note and dated pricing evidence."""

from datetime import date
from decimal import Decimal

import pytest

from los.errors import FactError
from los.operations.closing_disclosure_evidence import record_closing_disclosure_evidence
from los.operations.registry import Call
from los.workflow.closing import record_executed_terms
from tests.notices.test_n04_n11 import APP, CR, app_rt, loan_estimate_original_values  # noqa: F401


@pytest.mark.spec("N-08")
def test_closing_disclosure_settlement_verifies_the_prepaid_interest_against_executed_terms(
    loan_estimate_original_values,  # noqa: F811
):
    rt = loan_estimate_original_values
    record_executed_terms(
        rt,
        CR,
        {
            "amount": Decimal("400000"),
            "rate": Decimal("7.25"),
            "maturity_date": date(2047, 4, 1),
            "first_payment_date": date(2027, 5, 1),
            "accrual_basis": "actual_365",
            "payment_frequency": "monthly",
            "payment_amount": Decimal("3161.51"),
        },
        by="u1",
    )

    def charge(fee_id, label, section, value, **details):
        return {
            "fee_id": fee_id,
            "label": label,
            "section": section,
            "amount": value,
            "paid": {
                "borrower_at": value,
                "borrower_before": "0",
                "seller_at": "0",
                "seller_before": "0",
                "others": "0",
            },
            **details,
        }

    body = {
        "evidence_document_id": "LE-ORIGINAL-DOC",
        "charges": [
            charge("F1", "Origination fee", "f1", "2000.00"),
            charge("F2", "Appraisal fee", "f3", "750.00"),
            charge("prepaid-interest", "Prepaid Interest", "g2", "953.42", kind="prepaid_interest"),
        ],
        "general_lender_credits": Decimal(0),
        "specific_lender_credits": Decimal(0),
        "settlement": {
            "table": "purchase",
            "closing_date": "2027-03-20",
            "disbursement_date": "2027-03-20",
            "settlement_agent": "Fictional Settlement Agent",
            "settlement_file_number": "CD-COSTS",
            "loan_amount": "400000.00",
            "product": "Fixed Rate",
            "prepayment_penalty": False,
            "sale_price": "450000.00",
            "third_party_payments": "450000.00",
            "assumed_loans": "0",
            "deposit": "0",
            "seller_credits": "0",
            "other_adjustments": "0",
        },
    }
    path = {"application_id": APP, "credit_request_id": CR}
    assert record_closing_disclosure_evidence(Call(rt, {"user_id": "u1"}, path, body=body))["event_id"]
    body["settlement"]["product"] = "5/1 Adjustable Rate"
    with pytest.raises(FactError, match="product must match the priced rate type"):
        record_closing_disclosure_evidence(Call(rt, {"user_id": "u1"}, path, body=body))
    body["settlement"]["product"] = "Fixed Rate"
    body["charges"][-1] = charge("prepaid-interest", "Prepaid Interest", "g2", "9.99", kind="prepaid_interest")
    with pytest.raises(FactError, match="match the priced amount"):
        record_closing_disclosure_evidence(Call(rt, {"user_id": "u1"}, path, body=body))
    body["settlement"]["loan_amount"] = "401000.00"
    with pytest.raises(FactError, match="executed terms"):
        record_closing_disclosure_evidence(Call(rt, {"user_id": "u1"}, path, body=body))
