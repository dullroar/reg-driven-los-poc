"""An actual fee change flows through the CD send, receipt and deadline."""

import copy
import json
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from los.cli import main
from los.clock import FixedClock
from los.deadlines.engine import deadlines_of
from los.demo import run_portfolio
from los.notices.content import _pricing_terms
from los.operations.closing_disclosure_evidence import record_closing_disclosure_evidence
from los.operations.registry import Call
from los.runtime import close_runtime, open_runtime
from los.services import disclosures, pricing
from los.workflow.events import events_of


@pytest.mark.parametrize(("fee", "new_wait"), [("20000.00", True), ("100.00", False)])
def test_corrected_closing_disclosure_fee_only_end_to_end(tmp_path, fee, new_wait):
    db = tmp_path / "los.sqlite3"
    assert main(["load", "--db", str(db)]) == 0
    ids = run_portfolio(db)["07-closing"]
    instant = datetime(2027, 3, 1, 10, tzinfo=ZoneInfo("America/Chicago"))
    rt = open_runtime(db, clock=FixedClock(instant))
    try:
        app, request = ids["app"], ids["request"]
        rt.conn.execute(
            "INSERT INTO fee (id, credit_request_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            ("CD-TEST-FEE", request, instant.isoformat(), "u-officer"),
        )
        values = {
            "fee_type": "origination",
            "amount": Decimal(fee),
            "paid_by": "applicant",
            "paid_to_category": "creditor",
            "disclosure_section": "f1",
            "finance_charge_evidence": {
                "cash_comparable_amount": "0",
                "required_for_credit": True,
                "real_estate_service": False,
                "prepaid": True,
            },
            "tolerance_evidence": {
                "kind": "origination",
                "bona_fide": True,
                "best_information": True,
                "estimate_basis": "Fictional fee change",
            },
        }
        for key, value in values.items():
            rt.store.set("fee", "CD-TEST-FEE", key, value, source="staff_observed", collected_by="u-officer")
        rt.store.set(
            "fee", "CD-TEST-FEE", "tolerance_bucket", "zero", source="system_derived", collected_by="u-officer"
        )
        pricing.derive_fee_flags(rt, "CD-TEST-FEE", by="u-officer")
        terms = _pricing_terms(rt, request)
        calculation = copy.deepcopy(rt.store.get("pricing_terms", terms, "calculation_evidence").value)
        schedule = copy.deepcopy(rt.store.get("pricing_terms", terms, "apr_schedule").value)
        calculation["fee_allocations"].append(
            {"fee_id": "CD-TEST-FEE", "borrower_amount": fee, "financed": False, "prepaid": True}
        )
        prepaid = Decimal(schedule["prepaid_finance_charges"]) + Decimal(fee)
        schedule["prepaid_finance_charges"] = str(prepaid)
        schedule["advances"][0]["net"] = str(Decimal(schedule["advances"][0]["gross"]) - prepaid)
        pricing.price(rt, request, {"calculation_evidence": calculation, "apr_schedule": schedule}, by="u-officer")
        original = json.loads(
            rt.conn.execute(
                "SELECT data_snapshot FROM communication WHERE communication_id = ?", (ids["closing_disclosure"],)
            ).fetchone()[0]
        )
        prior = events_of(rt, app, "closing_disclosure_settlement_evidence_recorded")[-1].payload
        charges = copy.deepcopy(prior["charges"])
        charges.append(
            {
                "fee_id": "CD-TEST-FEE",
                "section": "f1",
                "label": "Origination fee",
                "amount": fee,
                "paid": {
                    "borrower_at": fee,
                    "borrower_before": "0",
                    "seller_at": "0",
                    "seller_before": "0",
                    "others": "0",
                },
            }
        )
        body = {
            "evidence_document_id": ids["cd_evidence"],
            "charges": charges,
            "general_lender_credits": Decimal("0"),
            "specific_lender_credits": Decimal("0"),
            "settlement": prior["settlement"],
        }
        record_closing_disclosure_evidence(
            Call(rt, {"user_id": "u-officer"}, {"application_id": app, "credit_request_id": request}, body=body)
        )
        sent = disclosures.send_closing_disclosure(
            rt, app, by="u-closer", method="in_person", credit_request_id=request
        )[0]
        corrected = json.loads(
            rt.conn.execute("SELECT data_snapshot FROM communication WHERE communication_id = ?", (sent,)).fetchone()[0]
        )
        assert original["credit_request_id"] == corrected["credit_request_id"] == request
        assert corrected["correction"]["new_wait_required"] is new_wait
        disclosures.record_closing_disclosure_receipt(rt, app, instant, by="u-closer")
        waits = events_of(rt, app, "corrected_cd_received")
        assert len(waits) == int(new_wait)
        if new_wait:
            assert any(
                row.deadline_rule_id == "DL-06" and row.due_at == date(2027, 3, 4) for row in deadlines_of(rt, app)
            )
    finally:
        close_runtime(rt)
