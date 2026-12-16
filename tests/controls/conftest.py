"""Fixtures of the control tests.

The control tests run on the demonstration scenarios of `data/seed/`. The fixture `crt` loads them all, runs the
rules, and puts the applications `s02-app` and `s04-app` in the state `underwriting` with a verified identity, so
that the decision gate G-03 lets a decision through.
"""

from datetime import date
from pathlib import Path

import pytest

import los.workflow.decision  # noqa: F401  (registers the delegation loader)
from los.db.loader import load_seed
from los.rules.engine import run_rules
from los.services.decision import accept_commitment
from los.workflow.closing import authorize_disbursement, consummate, record_executed_terms, release_disbursement
from los.workflow.decision import record_decision
from los.workflow.events import record_event
from los.workflow.gates import check
from tests.organization_support import assign_office

SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed"

OPERATING_APP = "s02-app"
OPERATING_REQUEST = "s02-cr-operating"
EQUIPMENT_APP = "s04-app"
EQUIPMENT_REQUEST = "s04-cr-equipment"

OPERATING_TERMS = {
    "amount": "150000.00",
    "rate": "6.500",
    "maturity_date": date(2028, 2, 26),
    "first_payment_date": date(2028, 2, 26),
    "accrual_basis": "actual_365",
    "payment_frequency": "at_maturity",
    "payment_amount": "159750.00",
}
EQUIPMENT_TERMS = {
    "amount": "120000.00",
    "rate": "7.000",
    "maturity_date": date(2032, 6, 14),
    "first_payment_date": date(2028, 6, 14),
    "accrual_basis": "actual_365",
    "payment_frequency": "annual",
    "payment_amount": "29000.00",
}


def prepare_for_decision(rt, application_id: str) -> None:
    """Run the rules, verify the identities, and move the application to `underwriting`."""
    run_rules(rt, application_id, by="u-uw1")
    parties = [
        row["party_id"]
        for row in rt.conn.execute("SELECT party_id FROM application_party WHERE application_id = ?", (application_id,))
    ]
    for party_id in parties:
        rt.store.set(
            "party",
            party_id,
            "identity_verification",
            {"method": "document", "result": "verified"},
            source="document",
            collected_by="u-uw1",
        )
        rt.store.set("party", party_id, "alert_status", "none", source="system_derived", collected_by="u-uw1")
    rt.store.set(
        "application",
        application_id,
        "status",
        "underwriting",
        source="system_derived",
        collected_by="u-uw1",
        change_reason="ready for the decision",
    )
    assign_office(rt, application_id)
    result = check(rt, "G-03", application_id)
    assert result.passed, [blocker.code for blocker in result.blockers]


CLASSIFICATION = {
    "gl_account_map": {"loan": "1100"},
    "call_report_category": "RC-C 4",
    "cecl_segment": "farm_operating",
    "risk_weight": "100",
}


def meet_the_closing_conditions(rt, application_id: str, request_id: str) -> None:
    """Send the FCA notices N-04 and N-05, and file the at-risk disclosure and the signing authority.

    Record also the application and the check of the lending limit, which gate G-05 reads for DL-34. The AR-12
    determination that DL-33 reads comes from the rules run of `prepare_for_decision`.
    """
    for event_type in ("notice_sent:N-04", "notice_sent:N-05", "EV-01", "lending_limit_checked"):
        record_event(rt, application_id, event_type, by="u-closer")
    for row in rt.conn.execute("SELECT id FROM stock_purchase WHERE credit_request_id = ?", (request_id,)):
        rt.store.set(
            "stock_purchase", row["id"], "at_risk_disclosure_id", "DISC-1", source="document", collected_by="u-closer"
        )
    for row in rt.conn.execute("SELECT id FROM collateral_link WHERE credit_request_id = ?", (request_id,)):
        rt.store.set(
            "collateral_link", row["id"], "lien_position_confirmed", True, source="document", collected_by="u-closer"
        )
    for row in rt.conn.execute("SELECT id FROM application_party WHERE application_id = ?", (application_id,)):
        rt.store.set(
            "application_party",
            row["id"],
            "signing_authority_evidence",
            "Resolution of the members",
            source="document",
            collected_by="u-closer",
        )


def fund_loan(rt, application_id: str, request_id: str, terms: dict) -> str:
    """Decide, execute, consummate and fund one application. Return the loan ID. The loan is not booked."""
    if rt.store.get("credit_request", request_id, "expected_closing_date") is None:
        rt.store.set(
            "credit_request",
            request_id,
            "expected_closing_date",
            rt.clock.today(),
            source="system_derived",
            collected_by="u-officer",
        )
    if request_id == OPERATING_REQUEST:
        # This funded variant documents the material owner's work on the farm. The seed alone does not.
        rt.store.set(
            "party", "s02-p-owner", "produces_agricultural_products", "Y", source="document", collected_by="u-officer"
        )
        run_rules(rt, application_id, by="u-officer")
    record_decision(rt, application_id, "approve", by="u-appr1", risk_rating=5, approved_terms={request_id: terms})
    record_executed_terms(rt, request_id, terms, by="u-closer")
    meet_the_closing_conditions(rt, application_id, request_id)
    accept_commitment(rt, application_id, by="u-officer")
    loan_id = consummate(rt, application_id, by="u-closer", consummation_date=rt.clock.today())[0]
    disbursement_id = authorize_disbursement(
        rt, loan_id, terms["amount"], "Seller of the goods", by="u-fauth", payee_verification="call-back"
    )
    release_disbursement(rt, disbursement_id, by="u-frel")
    return loan_id


@pytest.fixture
def crt(rt):
    """The runtime with all the seed scenarios, and two applications ready for a decision."""
    load_seed(rt.conn, rt.catalog, rt.store, SEED_DIR)
    for application_id in (OPERATING_APP, EQUIPMENT_APP):
        prepare_for_decision(rt, application_id)
    return rt
