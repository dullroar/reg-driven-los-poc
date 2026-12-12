"""Checkpoint T: dated pricing and underwriting through the HTTP API."""

import json
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from cases import case, hp01
from flows import (
    add_party,
    build_consumer_home,
    record,
    record_atr_review,
    record_purchase_disclosure_evidence,
    set_clock,
)
from harness import OFFICER, UW1

import data


@case("CT-02", "An odd final payment uses the Appendix J APR")
def irregular_apr(c):
    set_clock(c, "2027-03-01")
    app = c.ok(c.api.post("/applications", {"channel": "in_person"}, OFFICER), "start an application")["application_id"]
    add_party(c, app, {"party_kind": "individual", "legal_name": "Fictional APR Applicant"}, "applicant")
    request = c.ok(
        c.api.post(
            f"/applications/{app}/credit-requests",
            {
                "facts": {
                    "requested_amount": "5000.00",
                    "term_months": "24",
                    "credit_form": "closed_end",
                    "product_id": "other",
                },
                "purposes": [
                    {
                        "use_of_proceeds": "family_living",
                        "amount": "5000.00",
                        "purpose_class": "personal_family_household",
                    }
                ],
            },
            OFFICER,
        ),
        "record the consumer credit request",
    )["credit_request_id"]
    c.ok(c.api.post(f"/applications/{app}/determinations/run", {}, OFFICER), "determine Regulation Z coverage")
    schedule = {
        "finance_start": "2027-03-10",
        "source": "Fictional payment schedule",
        "note_rate": "10.000",
        "prepaid_finance_charges": "0",
        "all_finance_charges_prepaid": True,
        "term_months": 24,
        "payment_frequency": "monthly",
        "advances": [{"date": "2027-03-10", "gross": "5000", "net": "5000"}],
        "payments": [
            {
                "date": date(2027 + (3 + n) // 12, (3 + n) % 12 + 1, 10).isoformat(),
                "amount": "280" if n == 23 else "230",
            }
            for n in range(24)
        ],
    }
    result = c.ok(
        c.api.post(
            f"/credit-requests/{request}/pricing",
            {"terms": {"note_rate": "10.000", "apr_schedule": json.dumps(schedule)}},
            OFFICER,
        ),
        "price the dated schedule",
    )
    c.expect(result["apr"] == "10.501" or result["apr"] == "10.500", "The APR rounds to 10.50 percent", result)


@case("CT-04", "Documented income and debt produce a debt-to-income ratio")
def debt_to_income(c):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, data.HALVORSON)
    doc = c.ok(
        c.api.post(
            "/documents",
            {"document_type": "other", "source": "Fictional income and debt evidence", "application_id": ids["app"]},
            OFFICER,
        ),
        "record supporting document",
    )["document_id"]
    evidence = {
        "loan": {
            "type": "amortizing",
            "principal": "200000",
            "term_months": 360,
            "introductory_rate": "0.06",
            "fully_indexed_rate": "0.075",
            "source": "terms",
            "verification": "verified",
        },
        "income": [
            {
                "description": "wages",
                "amount": "6000",
                "months": 1,
                "source": "payroll",
                "verification": "verified",
                "supporting_document_id": doc,
            }
        ],
        "debts": [
            {
                "description": "other",
                "amount": "701.57",
                "months": 1,
                "source": "application",
                "verification": "application_disclosed",
                "supporting_document_id": doc,
                "credit_report_document_id": doc,
                "absent_from_credit_report": True,
            }
        ],
        "income_complete": True,
        "debt_complete": True,
    }
    path = f"/credit-requests/{ids['request']}/dti"
    result = c.ok(c.api.post(path, {"evidence": evidence}, UW1), "record the calculation evidence")
    c.expect(result["dti_percent"] == "35.00", "The ratio is 35 percent", result)
    c.expect(result["monthly_debt"] == "2100.00", "Monthly debt is 2,100", result)
    current = c.ok(c.api.get(path, UW1), "read the calculation")
    c.expect(
        current["calculation_id"] == result["calculation_id"], "The calculation is retained on this request", current
    )


@case("CT-05", "A non-QM loan retains an independent ability-to-repay conclusion")
def non_qm(c):
    set_clock(c, "2027-03-01")
    p = data.HALVORSON
    ids = build_consumer_home(c, p)
    record_atr_review(
        c,
        ids["app"],
        ids["request"],
        ids["parties"],
        p["terms"],
        p["request"]["term_months"],
        qm={
            "negative_amortization": False,
            "interest_only": False,
            "balloon": True,
            "substantially_equal": True,
            "forward_commitment": False,
        },
    )
    result = c.ok(c.api.get(f"/credit-requests/{ids['request']}/atr", UW1), "read the independent ATR assessment")
    c.expect(result["outcome"] == "non_qm", "The balloon product fails portfolio QM", result)
    c.expect(result["details"]["qm_status"] == "non_qm", "The portfolio QM status is non-QM", result)
    c.expect(result["details"]["general_atr_complete"] is True, "General ATR evidence is complete", result)
    c.expect(
        result["conclusion"] == "can_repay", "The analyst separately concluded that the borrower can repay", result
    )


@case("CT-01", "Tolerance excess is refunded and its disclosure is delivered")
def tolerance_refund(c):
    def checkpoint(stage, c, ids, p):
        app, request = ids["app"], ids["request"]
        if stage == "before_estimate":
            fee = c.ok(
                c.api.post(
                    f"/applications/{app}/fees",
                    {
                        "credit_request_id": request,
                        "fee_type": "credit_report",
                        "amount": "100.00",
                        "fee_evidence": {
                            "kind": "service",
                            "service": "Credit report",
                            "required": True,
                            "may_shop": False,
                            "payee": "third_party",
                            "bona_fide": True,
                            "best_information": True,
                            "estimate_basis": "Fictional credit report quote",
                        },
                    },
                    OFFICER,
                ),
                "record the estimated required credit report fee",
            )["fee_id"]
            record(
                c,
                "fee",
                fee,
                {"finance_charge_evidence": json.dumps({"cash_comparable_amount": "100", "prepaid": True})},
                source="document",
            )
            ids["t14_fee"] = fee
            ids["disclosure_fee_allocations"] = [
                {"fee_id": fee, "borrower_amount": "100.00", "financed": False, "prepaid": True}
            ]
        elif stage == "before_closing":
            doc = c.ok(
                c.api.post("/documents", {"document_type": "other", "source": "Fictional final settlement"}, OFFICER),
                "record final settlement evidence",
            )["document_id"]
            ids["t14_doc"] = doc
            body = {
                "credit_request_id": request,
                "evidence_document_id": doc,
                "charges": [{"fee_id": ids["t14_fee"], "amount": "250.00", "obtained": True}],
                "estimated_specific_credits": "0",
                "estimated_general_credits": "0",
                "actual_specific_credits": "0",
                "actual_general_credits": "0",
                "prior_refund": "0",
                "settlement_final": True,
            }
            c.ok(c.api.post(f"/applications/{app}/trid/tolerance-evidence", body, OFFICER), "record the final charge")
            result = c.ok(
                c.api.get(f"/applications/{app}/trid/tolerance/{request}", OFFICER), "preview the tolerance excess"
            )
            c.expect(
                result["status"] == "computed" and str(result["result"]["refund"]) in ("150", "150.00"),
                "The required refund is 150",
                result,
            )
        elif stage == "after_closing":
            events = c.ok(c.api.get(f"/applications/{app}/events", OFFICER), "read the closing event")["items"]
            close = next(e for e in events if e["event_type"] == "EV-16")
            now = c.ok(c.api.get("/about"), "read the current clock")["now"]
            doc = c.ok(
                c.api.post(
                    "/documents", {"document_type": "other", "source": "Fictional refund and delivery proof"}, OFFICER
                ),
                "record refund evidence",
            )["document_id"]
            cd = c.ok(
                c.api.post(
                    f"/applications/{app}/trid/corrected-disclosure",
                    {
                        "credit_request_id": request,
                        "recipient_party_id": ids["primary"],
                        "method": "in_person",
                        "delivered_at": now,
                        "evidence_document_id": doc,
                        "version_reference": "Refund correction",
                        "change_kind": "refund_amount",
                        "change_value": "150.00",
                    },
                    OFFICER,
                ),
                "record delivery of the corrected disclosure",
            )["communication_id"]
            result = c.ok(
                c.api.post(
                    f"/applications/{app}/trid/tolerance-cure",
                    {
                        "credit_request_id": request,
                        "consummation_event_id": close["event_id"],
                        "excess_evidence_document_id": ids["t14_doc"],
                        "refund_amount": "150.00",
                        "refund_occurred_at": now,
                        "refund_evidence_document_id": doc,
                        "corrected_cd_communication_id": cd,
                    },
                    OFFICER,
                ),
                "record the refund and corrected disclosure",
            )
            deadlines = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the refund duty")["legal"]
            c.expect(
                any(
                    row["deadline_rule_id"] == "DL-07a"
                    and row["status"] == "met"
                    and row["satisfied_by_event_id"] == result["event_id"]
                    for row in deadlines
                ),
                "The scoped refund duty is met",
                deadlines,
            )

    hp01(c, checkpoint=checkpoint)


@case("CT-03", "A corrected Closing Disclosure starts a new waiting period")
def corrected_cd_wait(c):
    def checkpoint(stage, c, ids, p):
        app, request = ids["app"], ids["request"]
        if stage == "before_cd":
            record_purchase_disclosure_evidence(c, ids, p)
            doc = c.ok(
                c.api.post("/documents", {"document_type": "other", "source": "Fictional settlement terms"}, OFFICER),
                "record settlement support",
            )["document_id"]
            amount = (Decimal(p["terms"]["amount"]) * Decimal(p["note_rate"]) * 6 / Decimal("36500")).quantize(
                Decimal("0.01"), ROUND_HALF_UP
            )
            money = str(amount)
            ids["cd_body"] = {
                "evidence_document_id": doc,
                "general_lender_credits": "0",
                "specific_lender_credits": "0",
                "charges": [
                    {
                        "fee_id": "prepaid-interest",
                        "kind": "prepaid_interest",
                        "section": "g2",
                        "label": "Prepaid Interest",
                        "amount": money,
                        "paid": {
                            "borrower_at": money,
                            "borrower_before": "0",
                            "seller_at": "0",
                            "seller_before": "0",
                            "others": "0",
                        },
                    }
                ],
                "settlement": {
                    "table": "purchase",
                    "closing_date": "2027-03-26",
                    "disbursement_date": "2027-03-26",
                    "settlement_agent": "Fictional Settlement",
                    "settlement_file_number": "CT03",
                    "loan_amount": p["terms"]["amount"],
                    "sale_price": p["contract_sale_price"],
                    "assumed_loans": "0",
                    "third_party_payments": p["contract_sale_price"],
                    "deposit": "0",
                    "seller_credits": "0",
                    "other_adjustments": "0",
                    "product": "Fixed Rate",
                    "prepayment_penalty": False,
                },
            }
            c.ok(
                c.api.post(
                    f"/applications/{app}/credit-requests/{request}/closing-disclosure-evidence",
                    ids["cd_body"],
                    OFFICER,
                ),
                "record original settlement terms",
            )
        if stage == "after_cd":
            set_clock(c, "2027-03-02")
            body = ids["cd_body"]
            body["settlement"]["prepayment_penalty"] = True
            c.ok(
                c.api.post(f"/applications/{app}/credit-requests/{request}/closing-disclosure-evidence", body, OFFICER),
                "record the added prepayment penalty",
            )
            sent = c.ok(
                c.api.post(
                    f"/applications/{app}/notices/N-08-CD/send",
                    {"method": "in_person", "recipient_party_id": ids["primary"]},
                    OFFICER,
                ),
                "send the corrected Closing Disclosure",
            )
            c.ok(
                c.api.post(
                    f"/communications/{sent['communication_ids'][0]}/receipt",
                    {"received_on": "2027-03-02", "receipt_note": "Fictional hand delivery"},
                    OFFICER,
                ),
                "record receipt of the correction",
            )
            deadlines = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the corrected waiting period")[
                "legal"
            ]
            c.expect(
                any(row["deadline_rule_id"] == "DL-06" and row["due_at"] == "2027-03-05" for row in deadlines),
                "The corrected disclosure starts a new wait through March 5",
                deadlines,
            )
            return True
        return False

    hp01(c, checkpoint=checkpoint)
