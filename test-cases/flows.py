"""Steps that many test cases share: take an application from a persona, run the rules, clear the gates.

Run me when: I change how the system test builds an application or clears a gate.
"""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from harness import ADMIN, APPR1, APPRAISER, APPRAISER_PARTY, CLOSER, FAUTH, FREL, OFFICER, UW1, Case


def set_clock(c: Case, when: str):
    """Set the demonstration clock. `when` is a date or a timestamp."""
    stamp = when if "T" in when else f"{when}T09:00:00-06:00"
    c.ok(c.api.post("/clock", {"now": stamp}, ADMIN), f"set the clock to {stamp}")


def today(c: Case) -> str:
    return c.ok(c.api.get("/about"), "read the clock")["now"][:10]


def assign_originating_office(c: Case, app: str):
    """Record the named fictional institution and office for a planned offer."""
    return c.ok(
        c.api.post(
            f"/applications/{app}/organization",
            {
                "originating_institution_id": "demo-originating-institution",
                "originating_office_id": "demo-originating-office",
            },
            OFFICER,
        ),
        "record the originating institution and office",
    )


def record(c: Case, entity, entity_id, values, source="applicant_stated", user=OFFICER, reason=None):
    body = {"values": values, "source": source}
    if reason:
        body["change_reason"] = reason
    return c.ok(
        c.api.post(f"/entities/{entity}/{entity_id}/facts", body, user),
        f"record facts on {entity} {entity_id}",
    )


def child(c: Case, entity, entity_id, kind, values, source="applicant_stated", user=OFFICER) -> str:
    body = c.ok(
        c.api.post(f"/entities/{entity}/{entity_id}/children/{kind}", {"values": values, "source": source}, user),
        f"add {kind} to {entity} {entity_id}",
    )
    return body["entity_id"]


def add_party(c: Case, app, party, role, liability="primary", signs_note=True, user=OFFICER) -> str:
    body = {"party": party, "role": role, "liability": liability, "signs_note": signs_note}
    return c.ok(c.api.post(f"/applications/{app}/parties", body, user), f"add {role} {party['legal_name']}")["party_id"]


def determinations(c: Case, app) -> dict:
    c.ok(c.api.post(f"/applications/{app}/determinations/run", {}, OFFICER), "run the rules")
    items = c.ok(c.api.get(f"/applications/{app}/determinations", OFFICER), "list the determinations")["items"]
    return {d["rule_id"]: d for d in items}


def outcomes(c: Case, app) -> dict:
    return {rule: d["outcome"] for rule, d in determinations(c, app).items()}


def build_consumer_home(
    c: Case,
    p: dict,
    channel="in_person",
    user=OFFICER,
    before_pricing=None,
    include_repayment_source=True,
    appraisal_document=None,
) -> dict:
    """Take a consumer rural home application to the point where the six TRID elements are on file."""
    ids: dict = {}
    created = c.ok(c.api.post("/applications", {"channel": channel}, user), "take the application")
    app = ids["app"] = created["application_id"]
    c.expect(created["status"] == "received", "a new application has the status received", created)
    ids["parties"] = []
    for b in p["borrowers"]:
        party = add_party(c, app, b["party"], b["role"], user=user)
        ids["parties"].append(party)
        child(c, "party", party, "address", b["address"], user=user)
        record(
            c,
            "party",
            party,
            {
                "owns_agricultural_land": "N",
                "produces_agricultural_products": "N",
                "other_fcs_rural_home_loan": "N",
                "existing_exposure": "0.00",
                "identity_verification": '{"method": "drivers_license", "result": "verified"}',
                "alert_status": "none",
            },
            user=user,
        )
        statement = child(
            c,
            "party",
            party,
            "financial_statement",
            {"statement_type": "tax_return", "period_start": "2026-01-01", "period_end": "2026-12-31", "basis": "cash"},
            user=user,
        )
        record(
            c,
            "financial_statement",
            statement,
            {"income_relied_on": str(sum(__import__("decimal").Decimal(x) for _, x in b["income"]))},
            source="document",
            user=user,
        )
        for category, amount in b["income"]:
            child(
                c,
                "financial_statement",
                statement,
                "income_line",
                {
                    "source_category": category,
                    "amount": amount,
                    "agricultural": "false",
                    "recurring": "true",
                    "ownership_share_pct": "1.0",
                },
                user=user,
            )
    primary = ids["primary"] = ids["parties"][0]
    record(c, "application", app, {"notice_recipient_party_id": primary}, user=user)
    request = ids["request"] = c.ok(
        c.api.post(f"/applications/{app}/credit-requests", {"facts": p["request"], "purposes": p["purposes"]}, user),
        "add the credit request",
    )["credit_request_id"]
    collateral = ids["collateral"] = c.ok(
        c.api.post(
            f"/credit-requests/{request}/collateral",
            {"collateral": p["collateral"], "link": {"lien_position": "1"}},
            user,
        ),
        "add the collateral",
    )["collateral_id"]
    overview = c.ok(c.api.get(f"/applications/{app}", user), "read the application")
    ids["purpose"] = overview["credit_requests"][0]["purposes"][0]["purpose_allocation_id"]
    ids["link"] = overview["credit_requests"][0]["collateral"][0]["collateral_link_id"]
    place = {"population_of_place": p["population_of_place"]} if p["population_of_place"] else {}
    record(c, "collateral", collateral, {**place, "moderately_priced": "Y"}, user=user)
    record(c, "collateral", collateral, {"address": json.dumps(p["property_address"])}, user=user)
    if p.get("census_tract"):
        record(c, "collateral", collateral, {"census_tract": p["census_tract"]}, source="third_party", user=user)
    record(c, "purpose_allocation", ids["purpose"], {"property_improved_or_acquired": collateral}, user=user)
    record(
        c,
        "credit_request",
        request,
        {
            "first_payment_date": p["terms"]["first_payment_date"],
            "maturity_date": p["terms"]["maturity_date"],
            "amortization_months": p["request"]["term_months"],
            "expected_closing_date": p.get("expected_closing_date", "2027-03-26"),
        },
        user=user,
    )
    if include_repayment_source:
        child(
            c,
            "credit_request",
            request,
            "repayment_source",
            {
                "rank": "1",
                "description": p.get("repayment", "Wage income"),
                "depends_on_collateral_sale": "N",
                "depends_on_real_estate_rental": "N",
                "depends_on_future_income_of_property": "N",
            },
            user=user,
        )
    ids["flood_structure"] = child(
        c,
        "collateral",
        collateral,
        "structure",
        {
            "structure_kind": "building",
            "residential_use": "Y",
            "detached_from_primary_residence": "N",
            "insurable_value": p["insurable_value"],
        },
        user=user,
    )
    flood = p.get("flood", {"flood_zone": "x", "in_sfha": "N", "community_participates": "Y"})
    ids["flood_document"] = c.ok(
        c.api.post(
            "/documents",
            {"document_type": "flood_determination_form", "source": "Demonstration flood provider"},
            user,
        ),
        "record the standard flood determination form",
    )["document_id"]
    ids["flood_form"] = child(
        c,
        "collateral",
        collateral,
        "flood_determination",
        {
            "structure_id": ids["flood_structure"],
            "sfhdf_document_id": ids["flood_document"],
            "determination_date": today(c),
            "vendor": "CoreLogic Flood Services",
            "life_of_loan_tracking": "true",
            **flood,
        },
        source="third_party",
        user=user,
    )
    rate_set = today(c)
    ids["pricing"] = c.ok(
        c.api.post(
            f"/credit-requests/{request}/pricing",
            {
                "terms": {
                    "note_rate": p["note_rate"],
                    "rate_type": "fixed",
                    "accrual_basis": "actual_365",
                    "rate_set_date": rate_set,
                    **(before_pricing(c, ids) if before_pricing else {}),
                }
            },
            OFFICER,
        ),
        "price the credit request",
    )
    # The appraisal gives the estimated value: the sixth TRID element.
    # Only the appraiser who is the evaluator completes an appraisal, so the evaluator is the linked party.
    link = {"party_id": APPRAISER_PARTY, "role": "evaluator", "liability": "none", "signs_note": False}
    evaluator = ids["evaluator"] = c.ok(c.api.post(f"/applications/{app}/parties", link, user), "add the evaluator")[
        "party_id"
    ]
    valuation = ids["valuation"] = c.ok(
        c.api.post(f"/collateral/{collateral}/valuations", {"evaluator_party_id": evaluator}, user),
        "order the appraisal",
    )["valuation_id"]
    c.ok(
        c.api.post(
            f"/valuations/{valuation}/complete",
            {
                **({"document_id": appraisal_document(c, ids)} if appraisal_document else {}),
                "facts": {
                    "valuation_kind": "appraisal",
                    "value": p["appraisal"]["value"],
                    "value_basis": "as_is",
                    "effective_date": rate_set,
                    "report_date": rate_set,
                    "credential": p["appraisal"]["credential"],
                    "independence_attestation": "true",
                    "no_target_value_certification": "true",
                },
            },
            APPRAISER,
        ),
        "complete the appraisal",
    )
    return ids


def _month(day: date, offset: int) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 + offset, 12)
    return date(year, month + 1, 1)


def purchase_disclosure_persona(p: dict, *, sale_price: str, first_payment: str | None = None) -> dict:
    """Give this fictional purchase its own payment, rather than a copied example's payment."""
    terms = p["terms"]
    principal = Decimal(p["request"]["requested_amount"])
    rate = Decimal(p["note_rate"]) / 1200
    months = int(p["request"]["term_months"])
    payment = principal * rate / (1 - (1 + rate) ** -months)
    first = date.fromisoformat(first_payment or terms["first_payment_date"])
    return {
        **p,
        "contract_sale_price": sale_price,
        "terms": {
            **terms,
            "first_payment_date": first.isoformat(),
            "maturity_date": _month(first, months - 1).isoformat(),
            "payment_amount": str(payment.quantize(Decimal("0.01"), ROUND_CEILING)),
        },
    }


def record_purchase_disclosure_evidence(c: Case, ids: dict, p: dict, *, flood_escrow: bool = False):
    """Supply a complete fictional purchase estimate through the same operations as an officer."""
    app, request = ids["app"], ids["request"]
    for party, borrower in zip(ids["parties"], p["borrowers"], strict=True):
        child(c, "party", party, "address", {**borrower["address"], "address_type": "mailing"})
    terms = p["terms"]
    principal, rate = Decimal(p["request"]["requested_amount"]), Decimal(p["note_rate"])
    months, payment = int(p["request"]["term_months"]), Decimal(terms["payment_amount"])
    first = date.fromisoformat(terms["first_payment_date"])
    closing = date.fromisoformat(p.get("expected_closing_date", "2027-03-26"))
    accrual = _month(first, -1)
    cents = Decimal("0.01")
    stub = (principal * rate * (accrual - closing).days / 36500).quantize(cents, ROUND_HALF_UP)
    balance, schedule, payments = principal, [], []
    for offset in range(months):
        interest = (balance * rate / 1200).quantize(cents, ROUND_HALF_UP)
        amount = payment - interest if offset < months - 1 else balance
        balance -= amount
        schedule.append({"principal": str(amount), "interest": str(interest), "mortgage_insurance": "0"})
        payments.append({"date": _month(first, offset).isoformat(), "amount": str(amount + interest)})
    calculation = {
        "source": "Fictional purchase disclosure worksheet",
        "regular_monthly_timing": True,
        "prepaid_interest": str(stub),
        "prepaid_interest_details": {
            "source": "Fictional closing day and first scheduled accrual",
            "settlement_on": closing.isoformat(),
            "scheduled_accrual_on": accrual.isoformat(),
        },
        "fee_allocations": ids.get("disclosure_fee_allocations", []),
        "specific_credits": [],
        "schedule": schedule,
    }
    apr = {
        "source": "Fictional purchase disclosure worksheet with documented stub",
        "note_rate": str(rate),
        "term_months": months,
        "payment_frequency": "monthly",
        "all_finance_charges_prepaid": True,
        "prepaid_finance_charges": str(stub),
        "finance_start": closing.isoformat(),
        "advances": [{"date": closing.isoformat(), "gross": str(principal), "net": str(principal - stub)}],
        "payments": payments,
    }
    c.ok(
        c.api.post(
            f"/credit-requests/{request}/pricing",
            {"terms": {"calculation_evidence": json.dumps(calculation), "apr_schedule": json.dumps(apr)}},
            OFFICER,
        ),
        "record the sourced purchase disclosure schedule",
    )
    day = today(c)
    scope = f"/applications/{app}/credit-requests/{request}"
    involvement = c.ok(
        c.api.post(
            f"{scope}/originator-involvements",
            {
                "originator_user_id": OFFICER,
                "nmlsr_identifier": "2726218",
                "reporting_basis": {
                    "source": "Fictional origination engagement",
                    "identifier_source": "Fictional assigned identifier",
                    "effective_from": day,
                    "assessed_on": day,
                    "acted_as_mlo": True,
                    "primary_responsibility": True,
                    "primary_selection_source": "Fictional origination assignment",
                },
            },
            OFFICER,
        ),
        "record the officer who originated the request",
    )["involvement_id"]
    document = c.ok(
        c.api.post(
            "/documents",
            {"document_type": "other", "source": "Fictional purchase contract, tax, coverage and estimate records"},
            OFFICER,
        ),
        "record the purchase disclosure evidence",
    )["document_id"]
    sale = p["contract_sale_price"]
    offer_day = date.fromisoformat(day) + timedelta(days=21)
    offer_expiry = datetime.combine(offer_day, time(17), tzinfo=ZoneInfo("America/Chicago")).isoformat()
    body = {
        "evidence_document_id": document,
        "rate_locked": False,
        "cost_offer_expires_at": offer_expiry,
        "escrow_required": flood_escrow,
        "transaction": {
            "purchases_property": True,
            "has_seller": True,
            "refinances_same_property": False,
            "new_construction": False,
            "sale_price": sale,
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
            "officer_email": "officer@example.com",
            "officer_phone": "515-555-0100",
            "creditor_identifier_status": "not_assigned",
            "broker_present": False,
        },
        "purchase": {
            "assumed_loans": "0",
            "third_party_payments": sale,
            "deposit": "0",
            "seller_credits": "0",
            "other_adjustments": "0",
            "specific_lender_credits": "0",
            "general_lender_credits": "0",
            "property_tax_monthly": "185",
            "insurance_monthly": "136" if flood_escrow else "100",
            "assessments_monthly": "0",
            "tax_basis": "Fictional post-closing assessed value",
            "insurance_basis": "Fictional insurer quotes for the initial year",
            "all_required_settlement_costs_identified": True,
            "appraisal_applies": True,
            "signature_line": False,
            "homeowners_insurance_statement": True,
        },
    }
    if flood_escrow:
        items = [
            ("homeowners_insurance", "insurance", 100),
            ("property_tax", "tax", 185),
            ("flood_insurance", "insurance", 36),
        ]
        body["escrow_analysis"] = {
            "first_payment_date": first.isoformat(),
            "charges": [
                {
                    "kind": kind,
                    "amount": str(monthly * 12),
                    "disbursement_date": _month(first, 4).isoformat(),
                    "source": document,
                    "deadlines_reviewed": True,
                }
                for _, kind, monthly in items
            ],
            "line_items": [
                {"category": category, "monthly_amount": str(monthly), "months_at_closing": 2}
                for category, _, monthly in items
            ],
        }
    c.ok(c.api.post(f"{scope}/loan-estimate-evidence", body, OFFICER), "record the fictional Loan Estimate terms")


def record_respa_home_evidence(c: Case, ids: dict):
    """Document the actual request and property of this fictional consumer home case."""
    app, request = ids["app"], ids["request"]
    document = c.ok(
        c.api.post(
            "/documents",
            {"document_type": "other", "source": "Fictional home loan, title, and lender records"},
            OFFICER,
        ),
        "record the fictional RESPA evidence document",
    )["document_id"]
    evidence = {
        "property": {
            "source": "Fictional title and property record",
            "all_security_documented": True,
            "liens": [
                {
                    "collateral_link_id": ids["link"],
                    "collateral_id": ids["collateral"],
                    "mode": "present",
                    "structure_type": "one_to_four",
                }
            ],
        },
        "lender": {
            "source": "Fictional Farm Credit lender charter and loan funding",
            "limbs": [
                {
                    "kind": "regulated_or_insured",
                    "source": "Fictional FCA charter and documented funding",
                    "maker_id": "fictional-farm-credit-lender",
                    "federal_agency": "Farm Credit Administration",
                    "funds_this_loan": True,
                    "regulated_by_federal_agency": True,
                }
            ],
        },
        "transaction": {
            "source": "Fictional home purchase credit agreement",
            "kind": "ordinary",
            "assistance_3h": False,
            "integrated_disclosure_applicable": True,
        },
    }
    for kind, facts in evidence.items():
        c.ok(
            c.api.post(
                f"/applications/{app}/credit-requests/{request}/respa-evidence",
                {"kind": kind, "evidence": facts, "document_id": document, "as_of_date": today(c)},
                OFFICER,
            ),
            f"record the request-scoped fictional RESPA {kind} evidence",
        )
    c.ok(c.api.post(f"/applications/{app}/determinations/run", {}, OFFICER), "assess the documented RESPA evidence")
    rows = c.ok(c.api.get(f"/applications/{app}/determinations", OFFICER), "read the request determination")["items"]
    matches = [row for row in rows if row["rule_id"] == "AR-20" and row["subject_id"] == request]
    c.expect(len(matches) == 1 and matches[0]["outcome"] == "covered", "AR-20 covers this home request", matches)


def record_respa_counseling_provision(c: Case, ids: dict) -> None:
    """Show the distinction between a synthetic preview and attested provision."""
    app, request, recipient = ids["app"], ids["request"], ids["primary"]
    path = f"/applications/{app}/credit-requests/{request}"

    def doc(source):
        return c.ok(
            c.api.post("/documents", {"document_type": "other", "source": source}, OFFICER),
            "record a synthetic counseling evidence document",
        )["document_id"]

    trigger = c.ok(
        c.api.post(
            f"{path}/respa-counseling-triggers",
            {
                "trigger_kind": "sufficient_information",
                "received_at": "2027-03-01T09:00:00-06:00",
                "received_by": "lender",
                "evidence_document_id": doc("Synthetic home loan information receipt"),
                "calendar_document_id": doc("Synthetic March office-open calendar"),
                "calendar_through": "2027-03-04",
                "office_open_dates": ["2027-03-02", "2027-03-03", "2027-03-04"],
            },
            OFFICER,
        ),
        "record when the lender received enough information for the counseling list",
    )["event_id"]

    def deadline():
        rows = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the counseling duty")["legal"]
        return next(row for row in rows if row["deadline_rule_id"] == "DL-35" and row["trigger_event_id"] == trigger)

    before = deadline()
    c.expect(before["due_at"] == "2027-03-04", "the office calendar puts the counseling list due Thursday", before)
    preview = c.ok(c.api.get(f"/applications/{app}/notices/N-14/preview", OFFICER), "preview the fictional list")
    c.expect(preview["text"].count("(fictional)") == 10, "all ten sample organizations are labeled fictional", preview)
    c.expect(deadline() == before, "a preview does not meet the duty")
    actual = c.ok(
        c.api.post(
            f"{path}/respa-counseling-provisions",
            {
                "trigger_event_id": trigger,
                "recipient_party_id": recipient,
                "provided_at": "2027-03-01T09:00:00-06:00",
                "delivery_method": "in_person",
                "list_document_id": doc("Controlled list evidence for a synthetic loan"),
                "delivery_document_id": doc("Controlled proof of provision for a synthetic loan"),
                "source_kind": "cfpb_website",
                "source_acquired_on": "2027-03-01",
            },
            OFFICER,
        ),
        "record attested distinct proof of prior provision for this synthetic loan",
    )
    after = deadline()
    c.expect(
        after["status"] == "met" and after["satisfied_by_event_id"] == actual["event_id"],
        "the distinct provision evidence meets the original counseling duty",
        after,
    )


def clear_closing_gate(c: Case, app, ids, notice_body) -> list[str]:
    """Satisfy each blocker of gate G-05 with the act that the blocker names. Return the codes, in order."""
    seen: list[str] = []
    for _ in range(12):
        closing = c.ok(c.api.get(f"/applications/{app}/closing", OFFICER), "read the closing gate G-05")
        if closing["passed"]:
            return seen
        for blocker in closing["blockers"]:
            code = blocker["code"]
            seen.append(code)
            if code == "G05_INDETERMINATE_DETERMINATION":
                found = determinations(c, app)
                rule = blocker.get("spec_id")
                if rule not in found:
                    raise AssertionError(f"G-05 names an indeterminate rule {rule} that is not listed")
                override = c.ok(
                    c.api.post(
                        f"/determinations/{found[rule]['determination_id']}/override",
                        {
                            "outcome": ids.get("override", {}).get(rule, "not_ybs"),
                            "reason": "Reviewed the file by hand.",
                        },
                        OFFICER,
                    ),
                    f"ask to override {rule}",
                )
                c.ok(
                    c.api.post(f"/overrides/{override['override_id']}/approve", {}, APPR1),
                    f"approve the override of {rule}",
                )
            elif code == "G05_JOINT_INTENT_EVIDENCE_MISSING":
                raise AssertionError("Joint intent must be documented at application, before the credit decision.")
            elif code == "G05_SIGNING_AUTHORITY_MISSING":
                parties = c.ok(c.api.get(f"/applications/{app}", OFFICER), "read the application")["parties"]
                for row in parties:
                    if row["party_id"] in blocker["text"]:
                        record(
                            c,
                            "application_party",
                            row["application_party_id"],
                            {
                                "signing_authority_evidence": json.dumps(
                                    {"document": "operating agreement and member resolution", "date": today(c)}
                                )
                            },
                            source="document",
                        )
            elif code == "DL-25_NOT_MET":
                c.ok(c.api.post(f"/applications/{app}/notices/N-05/send", notice_body, OFFICER), "send N-05")
            elif code == "DL-28_NOT_MET":
                options = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read current insurance duties")
                choices = [item for item in options["insurance_options"] if item["credit_request_id"] == ids["request"]]
                c.need(
                    bool(choices),
                    "current flood insurance evidence supports a condition",
                    c.api.get(f"/applications/{app}/closing", OFFICER).body,
                )
                for duty in choices:
                    c.ok(
                        c.api.post(
                            f"/applications/{app}/conditions",
                            {
                                "condition": "flood_insurance_in_force",
                                "deadline_id": duty["deadline_id"],
                                "note": "Synthetic current building coverage recorded",
                            },
                            OFFICER,
                        ),
                        "record current flood insurance condition",
                    )
            elif code == "DL-26_NOT_MET":
                choices = c.ok(
                    c.api.get(f"/applications/{app}/flood-determination-completion-options", OFFICER),
                    "read the current flood determination duties",
                )["items"]
                (duty,) = [item for item in choices if item["credit_request_id"] == ids["request"]]
                c.ok(
                    c.api.post(
                        f"/applications/{app}/flood-determination-completions",
                        {
                            "deadline_id": duty["deadline_id"],
                            "flood_determination_id": ids["flood_form"],
                            "evidence_document_id": ids["flood_document"],
                        },
                        OFFICER,
                    ),
                    "record the exact building's flood determination",
                )
            elif code == "G05_BEFORE_EARLIEST_CONSUMMATION_DATE":
                earliest = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read deadlines")[
                    "earliest_consummation"
                ]["date"]
                set_clock(c, earliest)
            else:
                raise AssertionError(f"no act for the G-05 blocker {code}: {blocker['text']}")
    raise AssertionError(f"gate G-05 did not pass: {seen}")


def fund_and_book(c: Case, app, ids, p) -> str:
    """Consummate, authorize and release the disbursement, and book the loan. Return the loan ID."""
    day = today(c)
    consummated = c.ok(c.api.post(f"/applications/{app}/consummate", {"consummation_date": day}, CLOSER), "consummate")
    c.expect(consummated["status"] == "consummated", "the status is consummated", consummated)
    loan = consummated["loan_ids"][0]
    authorized = c.ok(
        c.api.post(
            f"/applications/{app}/disbursements",
            {
                "loan_id": loan,
                "amount": p["terms"]["amount"],
                "payee": p["settlement_agent"],
                "payee_verification": "call-back to known number",
            },
            FAUTH,
        ),
        "authorize the disbursement",
    )
    for _ in range(5):
        listed = c.ok(c.api.get(f"/applications/{app}/disbursements", FREL), "list disbursements")["items"]
        if not listed[0]["blockers"]:
            break
        for blocker in listed[0]["blockers"]:
            if blocker["code"] == "G06_LIEN_POSITION_NOT_CONFIRMED":
                record(c, "collateral_link", ids["link"], {"lien_position_confirmed": "true"}, source="staff_observed")
            elif blocker["code"] == "G06_HAZARD_INSURANCE_MISSING":
                child(
                    c,
                    "collateral",
                    ids["collateral"],
                    "insurance_policy",
                    {
                        "coverage_type": "hazard",
                        **p["hazard"],
                        "effective_date": day,
                        "expiry_date": f"{int(day[:4]) + 1}{day[4:]}",
                        "mortgagee_clause": "Demonstration Farm Credit, ACA, its successors and assigns",
                    },
                    source="document",
                )
            else:
                raise AssertionError(f"no act for the G-06 blocker {blocker['code']}: {blocker['text']}")
    released = c.ok(
        c.api.post(f"/disbursements/{authorized['disbursement_id']}/release", {}, FREL), "release the funds"
    )
    c.expect(released["status"] == "funded", "the status is funded", released)
    booked = c.ok(
        c.api.post(f"/loans/{loan}/book", {"booked_terms": p["terms"], "classification": p["classification"]}, CLOSER),
        "book the loan",
    )
    c.expect(booked["status"] == "booked", "the status is booked", booked)
    return loan


def build_business(c: Case, p: dict, channel="in_person", *, tax_year=2026) -> dict:
    """Take an agricultural or business application with an entity applicant and its owners."""
    ids: dict = {}
    app = ids["app"] = c.ok(c.api.post("/applications", {"channel": channel}, OFFICER), "take the application")[
        "application_id"
    ]
    e = p["entity"]
    entity = ids["primary"] = add_party(c, app, e["party"], "applicant")
    child(c, "party", entity, "address", e["address"])
    record(c, "party", entity, e["facts"])
    statement = child(
        c,
        "party",
        entity,
        "financial_statement",
        {
            "statement_type": "tax_return",
            "period_start": f"{tax_year}-01-01",
            "period_end": f"{tax_year}-12-31",
            "basis": "cash",
        },
    )
    for category, amount in e.get("income", [("crop_sales", e["gcfi"])]):
        child(
            c,
            "financial_statement",
            statement,
            "income_line",
            {
                "source_category": category,
                "amount": amount,
                "agricultural": "true",
                "recurring": "true",
                "ownership_share_pct": "1.0",
            },
            source="document",
        )
    record(c, "application", app, {"notice_recipient_party_id": entity, "speculation_attestation": "Y"})
    ids["owners"] = []
    for o in p.get("owners", []):
        owner = add_party(c, app, o["party"], "guarantor", liability="secondary", signs_note=True)
        ids["owners"].append(owner)
        record(
            c,
            "party",
            owner,
            {"year_began_farming": o["year_began_farming"], "existing_exposure": "0.00", "alert_status": "none"},
        )
        rel = c.api.post(
            f"/parties/{owner}/relationships",
            {
                "to_party_id": entity,
                "values": {
                    "relationship_type": "owns",
                    "ownership_pct": o["ownership_pct"],
                    **({"voting_pct": o["voting_pct"]} if "voting_pct" in o else {}),
                    "material_influence": "Y",
                },
                "source": "document",
            },
            OFFICER,
        )
        c.expect(
            rel.status == 200, "the officer can record that the owner owns the entity (party_relationship)", rel.body
        )
    request = ids["request"] = c.ok(
        c.api.post(f"/applications/{app}/credit-requests", {"facts": p["request"], "purposes": p["purposes"]}, OFFICER),
        "add the credit request",
    )["credit_request_id"]
    ids["repayment_source"] = child(
        c,
        "credit_request",
        request,
        "repayment_source",
        {
            "rank": "1",
            "description": p["repayment"],
            "depends_on_collateral_sale": "N",
            "depends_on_real_estate_rental": p.get("rental_dependent", "N"),
            "depends_on_future_income_of_property": "N",
        },
    )
    if p.get("transaction_value"):
        record(c, "credit_request", request, {"transaction_value": p["transaction_value"]}, source="document")
    if p.get("collateral"):
        ids["collateral"] = c.ok(
            c.api.post(
                f"/credit-requests/{request}/collateral",
                {"collateral": p["collateral"], "link": {"lien_position": "1"}},
                OFFICER,
            ),
            "add the collateral",
        )["collateral_id"]
    overview = c.ok(c.api.get(f"/applications/{app}", OFFICER), "read the application")
    ids["overview"] = overview
    links = overview["credit_requests"][0].get("collateral") or []
    ids["link"] = links[0]["collateral_link_id"] if links else None
    record(
        c,
        "credit_request",
        request,
        {
            "first_payment_date": p["terms"]["first_payment_date"],
            "maturity_date": p["terms"]["maturity_date"],
            "expected_closing_date": p.get("expected_closing_date", "2027-03-15"),
        },
    )
    ids["pricing"] = c.ok(
        c.api.post(
            f"/credit-requests/{request}/pricing",
            {
                "terms": {
                    "note_rate": p["note_rate"],
                    "rate_type": "fixed",
                    "accrual_basis": "actual_365",
                    "rate_set_date": today(c),
                }
            },
            OFFICER,
        ),
        "price the credit request",
    )
    return ids


def record_atr_review(c: Case, app: str, request: str, parties: list[str], terms: dict, term_months: str, *, qm=None):
    """Record documented synthetic income and a separate underwriter conclusion."""
    document = c.ok(
        c.api.post(
            "/documents",
            {"document_type": "other", "source": "Synthetic underwriting records", "application_id": app},
            OFFICER,
        ),
        "link the underwriting evidence document",
    )["document_id"]
    rate = str(Decimal(terms["rate"]) / 100)
    evidence = {
        "loan": {
            "type": "amortizing",
            "principal": terms["amount"],
            "term_months": int(term_months),
            "introductory_rate": rate,
            "fully_indexed_rate": rate,
            "source": "note terms",
            "verification": "verified",
        },
        "income": [
            {
                "description": "synthetic wages",
                "amount": "6000",
                "months": 1,
                "source": "payroll",
                "verification": "verified",
                "supporting_document_id": document,
                "kind": "wages",
                "party_id": party,
            }
            for party in parties
        ],
        "debts": [
            {
                "description": "synthetic property tax and required insurance",
                "amount": "300",
                "months": 1,
                "source": "property cost records",
                "verification": "verified",
                "supporting_document_id": document,
                "kind": "mortgage_obligations",
            }
        ],
        "income_complete": True,
        "debt_complete": True,
    }
    calculation = c.ok(
        c.api.post(f"/credit-requests/{request}/dti", {"evidence": evidence}, UW1),
        "record the verified DTI evidence",
    )
    review = {
        "document_id": document,
        "calculation_id": calculation["calculation_id"],
        "terms": terms,
        "conclusion": "can_repay",
        "rationale": "Reviewed income, obligations and remaining income.",
        "income_review": {"document_id": document, "future_changes_considered": True},
        "employment": [
            {"party_id": party, "method": "oral", "notes": "Verified current employment with payroll."}
            for party in parties
        ],
        "simultaneous_loan": {"document_id": document, "included": False},
        "mortgage_obligations": {"document_id": document, "included": True},
        "current_debt": [{"party_id": party, "document_id": document} for party in parties],
        "credit_history": [{"party_id": party, "document_id": document} for party in parties],
    }
    if qm is not None:
        review["qm"] = {**qm, "document_id": document}
    return c.ok(
        c.api.post(f"/credit-requests/{request}/atr", {"evidence": review}, UW1),
        "record the underwriter ability-to-repay conclusion",
    )
