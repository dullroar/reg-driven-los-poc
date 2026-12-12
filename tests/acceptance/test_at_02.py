"""Acceptance test AT-02: presumed receipt of a mailed Loan Estimate and the earliest consummation (DL-02, CAL-2).

Specification Part II section 11, AT-02:

- Given: "Loan Estimate mailed Thu 2027-03-04"
- When: "Dates are computed"
- Then: "Presumed received Mon 2027-03-08 (Fri, Sat, Mon). Earliest consummation under DL-02 is Fri 2027-03-12"

The scenario is `s01-rural-home`: a consumer rural home loan with a first lien on the principal dwelling.
The test mails the Loan Estimate through the disclosure service. The send records EV-05. The deadline engine
makes the DL-02 row from EV-05. BD-P counts Saturdays, so the presumed receipt (3 BD-P, CAL-2) is the Monday and
the 7th BD-P is the Friday of the next week.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.calendars import presumed_receipt
from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import deadlines_of, earliest_consummation_date
from los.deadlines.trid import receipt_day
from los.rules import determinations
from los.rules.engine import run_rules
from los.services.disclosures import send_loan_estimate
from los.workflow.events import Event, events_of

pytestmark = pytest.mark.spec("AT-02")

APPLICATION = "s01-app-1"
CREDIT_REQUEST = "s01-cr-1"
OFFICER = "u-officer"
MAILED_ON = date(2027, 3, 4)
MAILED_AT = datetime(2027, 3, 4, 9, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


def _prepare_fictional_loan_estimate(rt):
    """Give the existing acceptance loan documented facts needed for a real notice."""
    from decimal import Decimal

    from los.operations.loan_estimate import record_loan_estimate_evidence
    from los.operations.originators import record_involvement
    from los.operations.registry import Call
    from los.services import pricing
    from tests.services.test_disclosures import key, put

    put(rt, "credit_request", CREDIT_REQUEST, "requested_amount", Decimal("252000"))
    key(rt, "address", "at02-mail", party_id="s01-party-1")
    for name, value in {
        "address_type": "mailing",
        "line1": "Example Lane",
        "city": "Exampleton",
        "state": "IA",
        "postal_code": "50000",
    }.items():
        put(rt, "address", "at02-mail", name, value)
    put(
        rt,
        "collateral",
        "s01-col-1",
        "address",
        {
            "line1": "Example Lane",
            "city": "Exampleton",
            "state": "IA",
            "postal_code": "50000",
        },
    )
    if rt.store.get("purpose_allocation", "s01-pa-1", "property_improved_or_acquired") is None:
        put(rt, "purpose_allocation", "s01-pa-1", "property_improved_or_acquired", "s01-col-1")
    run_rules(rt, APPLICATION, by=OFFICER)
    calculation = {
        "source": "fictional acceptance schedule",
        "regular_monthly_timing": True,
        "prepaid_interest": "0",
        "fee_allocations": [],
        "specific_credits": [],
        "schedule": [{"principal": "700", "interest": "0", "mortgage_insurance": "0"} for _ in range(360)],
    }
    pricing.price(
        rt, CREDIT_REQUEST, {"note_rate": "0", "rate_type": "fixed", "calculation_evidence": calculation}, by=OFFICER
    )
    key(rt, "document", "at02-le-document")
    path = {"application_id": APPLICATION, "credit_request_id": CREDIT_REQUEST}
    involvement = record_involvement(
        Call(
            rt,
            {"user_id": OFFICER},
            path,
            body={
                "originator_user_id": OFFICER,
                "nmlsr_identifier": "123456",
                "reporting_basis": {
                    "source": "fictional acceptance evidence",
                    "effective_from": "2027-01-01",
                    "assessed_on": "2027-02-01",
                    "acted_as_mlo": True,
                    "primary_responsibility": True,
                    "identifier_source": "fictional record",
                },
            },
        )
    )["involvement_id"]
    body = {
        "evidence_document_id": "at02-le-document",
        "rate_locked": False,
        "escrow_required": False,
        "cost_offer_expires_at": datetime(2027, 3, 20, 10, tzinfo=ZoneInfo(INSTITUTION_ZONE)),
        "transaction": {
            "purchases_property": True,
            "has_seller": True,
            "refinances_same_property": False,
            "new_construction": False,
            "sale_price": "300000",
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
            "third_party_payments": "300000",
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
            "appraisal_applies": True,
            "signature_line": False,
            "homeowners_insurance_statement": False,
        },
    }
    record_loan_estimate_evidence(Call(rt, {"user_id": OFFICER}, path, body=body))


def _mail_loan_estimate(rt) -> Event:
    """Run the rules, set the clock to the mail day, mail the Loan Estimate and return the EV-05 event."""
    _prepare_fictional_loan_estimate(rt)
    run_rules(rt, APPLICATION, by=OFFICER)
    # The loan is a TRID loan, so DL-02 applies.
    assert determinations.effective_outcome(rt.conn, "AR-04", CREDIT_REQUEST) == "covered"
    rt.clock.set(MAILED_AT)
    ids = send_loan_estimate(rt, APPLICATION, by=OFFICER, method="us_mail", sent_at=MAILED_AT)
    assert len(ids) == 1
    sent = events_of(rt, APPLICATION, "EV-05")
    assert len(sent) == 1
    assert sent[0].occurred_at == MAILED_AT
    return sent[0]


def test_loan_estimate_mailed_thursday_is_presumed_received_monday(seeded_rt):
    """Presumed received Mon 2027-03-08 (Fri, Sat, Mon)."""
    event = _mail_loan_estimate(seeded_rt)

    assert receipt_day(seeded_rt, event, presumed_by_default=True) == date(2027, 3, 8)
    assert presumed_receipt(MAILED_ON, seeded_rt.calendars) == date(2027, 3, 8)


def test_earliest_consummation_under_dl02_is_friday_2027_03_12(seeded_rt):
    """Earliest consummation under DL-02 is Fri 2027-03-12."""
    event = _mail_loan_estimate(seeded_rt)

    rows = [row for row in deadlines_of(seeded_rt, APPLICATION) if row.deadline_rule_id == "DL-02" and row.cls == "M"]
    assert len(rows) == 1
    row = rows[0]
    assert row.trigger_event_id == event.event_id
    assert row.due_at == date(2027, 3, 12)
    assert row.status == "open"
    assert earliest_consummation_date(seeded_rt, APPLICATION) == date(2027, 3, 12)
