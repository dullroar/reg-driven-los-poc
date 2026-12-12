"""One consumer rural home loan, from the first contact to a booked loan, with HTTP calls to the API alone.

No screen, no service function, no direct write to the database. The test reads the blockers of each gate from the
answer of the API and satisfies each one with an API call. It never skips a gate.

The database holds the reference files and the seed of the repository (`data/`), as `los load` builds it.
"""

import importlib.util
import json
from pathlib import Path

import pytest

from los.catalog import load_catalog
from los.clock import FixedClock
from los.db.connection import connect
from los.db.loader import load_reference, load_seed
from los.db.schema import init_db
from los.facts import FactStore
from los.operations import all_operations
from los.params import load_parameters
from tests.api.conftest import NOW, REFERENCE_DIR
from tests.api.respa_fixture import attest_home

SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed"


@pytest.fixture
def db_path(tmp_path) -> Path:
    """Replace the shared fixture: load the seed of the repository, not the fixed copy of the tests."""
    all_operations()  # imports every module that registers a reference loader or an event type
    path = tmp_path / "los.sqlite3"
    catalog = load_catalog(REFERENCE_DIR)
    conn = connect(path)
    try:
        init_db(conn, catalog)
        load_reference(conn, REFERENCE_DIR)
        load_parameters(conn, REFERENCE_DIR)
        load_seed(conn, catalog, FactStore(conn, catalog, FixedClock(NOW)), SEED_DIR)
        conn.execute("INSERT INTO app_setting (key, value) VALUES ('demo_now', ?)", (NOW.isoformat(),))
    finally:
        conn.close()
    return path


# The example is a script, not a package: load it from its path.
_PATH = Path(__file__).resolve().parents[2] / "examples" / "headless_client.py"
_SPEC = importlib.util.spec_from_file_location("headless_client", _PATH)
headless_client = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(headless_client)
LosClient, first_steps = headless_client.LosClient, headless_client.first_steps

TERMS = {
    "amount": "250000.00",
    "rate": "6.500",
    "maturity_date": "2057-03-01",
    "first_payment_date": "2027-04-01",
    "accrual_basis": "actual_365",
    "payment_frequency": "monthly",
    "payment_amount": "1580.17",
}
CLASSIFICATION = {
    "gl_account_map": {"loan": "1100"},
    "call_report_category": "RC-C 4",
    "cecl_segment": "residential_real_estate",
    "risk_weight": "50",
}
# The county of the home and of the applicant is inside the chartered territory (data/reference/territory.csv).
COUNTY = "19169"


def ok(response, status=200):
    """Check the status code. Return the data of the answer."""
    assert response.status_code == status, f"{response.status_code}: {response.text}"
    return response.json()


def codes(blockers):
    return [blocker["code"] for blocker in blockers]


def _fictional_signed_stub_terms():
    """Build exact monthly and dated evidence for the existing ACT/365 dates."""
    from datetime import date
    from decimal import ROUND_HALF_UP, Decimal, localcontext

    principal, annual, monthly = Decimal("250000"), Decimal("6.5"), Decimal("1580.17")
    settlement, accrual, first = date(2027, 3, 20), date(2027, 3, 1), date(2027, 4, 1)
    with localcontext() as context:
        context.prec = 50
        stub = (principal * annual / Decimal(36500) * (accrual - settlement).days).quantize(
            Decimal("0.01"), ROUND_HALF_UP
        )
        balance = principal
        schedule, dated = [], []
        for month in range(360):
            interest = (balance * annual / Decimal(1200)).quantize(Decimal("0.01"), ROUND_HALF_UP)
            paid_principal = monthly - interest if month < 359 else balance
            balance -= paid_principal
            schedule.append({"principal": str(paid_principal), "interest": str(interest), "mortgage_insurance": "0"})
            year, number = divmod(first.year * 12 + first.month - 1 + month, 12)
            dated.append({"date": date(year, number + 1, 1).isoformat(), "amount": str(paid_principal + interest)})
    calculation = {
        "source": "Fictional equal-month schedule with signed ACT/365 stub",
        "regular_monthly_timing": True,
        "prepaid_interest": str(stub),
        "prepaid_interest_details": {
            "source": "Fictional settlement and accrual worksheet",
            "settlement_on": settlement.isoformat(),
            "scheduled_accrual_on": accrual.isoformat(),
        },
        "fee_allocations": [],
        "specific_credits": [],
        "schedule": schedule,
    }
    dated_apr = {
        "source": "Fictional signed-stub and scheduled payment worksheet",
        "note_rate": str(annual),
        "term_months": 360,
        "payment_frequency": "monthly",
        "all_finance_charges_prepaid": True,
        "prepaid_finance_charges": str(stub),
        "finance_start": settlement.isoformat(),
        "advances": [{"date": settlement.isoformat(), "gross": str(principal), "net": str(principal - stub)}],
        "payments": dated,
    }
    return {"calculation_evidence": json.dumps(calculation), "apr_schedule": json.dumps(dated_apr)}


@pytest.mark.operation(
    "applications.create",
    "applications.add_party",
    "applications.add_child",
    "applications.add_credit_request",
    "applications.add_collateral",
    "applications.price",
    "applications.get",
    "applications.intent_to_proceed",
    "applications.mark_complete",
    "facts.record",
    "valuations.order",
    "valuations.complete",
    "valuations.rely_on",
    "valuations.list",
    "deadlines.list",
    "flood.determination_completion_options",
    "flood.record_determination_completion",
    "notices.send",
    "notices.record_receipt",
    "underwriting.record_standards",
    "decisions.record",
    "decisions.get",
    "decisions.send_notice",
    "decisions.accept_commitment",
    "gates.check",
    "closing.get",
    "closing.record_executed_terms",
    "closing.consummate",
    "clock.set",
    "disbursements.authorize",
    "disbursements.list",
    "disbursements.release",
    "loans.book",
    "loans.snapshot",
    "events.list",
    "system.about",
    "reports.ybs",
)
def test_a_loan_goes_from_first_contact_to_booking_with_the_api_alone(api, user_with):
    _exercise_home_booking(api, user_with, eligible_farmer=False)


@pytest.mark.spec("AR-14", "104")
def test_eligible_farmer_consumer_loan_books_and_counts_in_the_ybs_report(api, user_with):
    _exercise_home_booking(api, user_with, eligible_farmer=True)


def _exercise_home_booking(api, user_with, *, eligible_farmer):
    officer = user_with("loan_officer")
    underwriter = user_with("underwriter")
    approver = user_with("approver")
    closer = user_with("closer")
    authorizer = user_with("funding_authorizer")
    releaser = user_with("funding_releaser")
    admin = user_with("administrator")

    def entity_child(entity, entity_id, child, values, source="applicant_stated"):
        body = {"values": values, "source": source}
        return ok(api.post(f"/entities/{entity}/{entity_id}/children/{child}", body, officer))["entity_id"]

    def record(entity, entity_id, values, source="applicant_stated"):
        ok(api.post(f"/entities/{entity}/{entity_id}/facts", {"values": values, "source": source}, officer))

    # ------------------------------------------------------------------------------------------------
    # Stage 1. A loan officer takes the application, the party, the credit request with its purposes,
    # and the collateral with its structure and address. The facts that completeness needs follow.
    # ------------------------------------------------------------------------------------------------
    about = ok(api.get("/about"))
    day_one = about["now"][:10]
    created = ok(api.post("/applications", {"channel": "in_person"}, officer))
    app = created["application_id"]
    assert created["status"] == "received"

    party = ok(
        api.post(
            f"/applications/{app}/parties",
            {
                "party": {
                    "party_kind": "individual",
                    "legal_name": "Rowan Example",
                    "tax_id": "000-00-0002",
                    "tax_id_type": "ssn",
                    "date_of_birth": "1988-04-12",
                    "citizenship_status": "us_citizen",
                },
                "role": "applicant",
                "liability": "primary",
                "signs_note": True,
            },
            officer,
        )
    )["party_id"]
    entity_child(
        "party",
        party,
        "address",
        {
            "address_type": "residence",
            "line1": "100 Example Lane",
            "city": "Exampleton",
            "state": "IA",
            "postal_code": "50000",
            "county_fips": COUNTY,
        },
    )
    request = ok(
        api.post(
            f"/applications/{app}/credit-requests",
            {
                "facts": {
                    "requested_amount": "250000.00",
                    "credit_form": "closed_end",
                    "product_id": "rural_home",
                    "term_months": "360",
                    "payment_frequency": "monthly",
                },
                "purposes": [
                    {
                        "use_of_proceeds": "purchase_dwelling",
                        "amount": "250000.00",
                        "purpose_class": "personal_family_household",
                    }
                ],
            },
            officer,
        )
    )["credit_request_id"]
    linked = ok(
        api.post(
            f"/credit-requests/{request}/collateral",
            {
                "collateral": {
                    "collateral_type": "dwelling_1_4",
                    "hmda_primary_agricultural_use": "N",
                    "state": "IA",
                    "county_fips": COUNTY,
                    "has_structure": "Y",
                    "residential_units": "1",
                    "construction_method": "site_built",
                    "occupancy": "principal_residence",
                },
                "link": {"lien_position": "1"},
            },
            officer,
        )
    )
    collateral = linked["collateral_id"]
    overview = ok(api.get(f"/applications/{app}", officer))
    purpose = overview["credit_requests"][0]["purposes"][0]["purpose_allocation_id"]
    assert overview["status"] == "received"
    assert [p["role"] for p in overview["parties"]] == ["applicant"]

    # The facts that the rules read: the notice recipient, the farmer tests, the rural home tests, the
    # use of the proceeds, the identity check, the property address and the dates of the note.
    record("application", app, {"notice_recipient_party_id": party})
    if eligible_farmer:
        record("application", app, {"speculation_attestation": "Y"}, source="document")
    record(
        "party",
        party,
        {
            "owns_agricultural_land": "N",
            "produces_agricultural_products": "Y" if eligible_farmer else "N",
            **({"year_began_farming": "2022", "farming_posture": "part_time"} if eligible_farmer else {}),
            "other_fcs_rural_home_loan": "N",
            "existing_exposure": "0.00",
            "identity_verification": '{"method": "id", "result": "verified"}',
            "alert_status": "none",
        },
    )
    record("collateral", collateral, {"population_of_place": "2000", "moderately_priced": "Y"})
    record(
        "collateral",
        collateral,
        {"address": '{"line1": "200 Sample Road", "city": "Exampleton", "state": "IA", "postal_code": "50000"}'},
    )
    record("purpose_allocation", purpose, {"property_improved_or_acquired": collateral})
    record(
        "credit_request",
        request,
        {
            "first_payment_date": "2027-04-01",
            "maturity_date": "2057-03-01",
            "amortization_months": "360",
            "expected_closing_date": "2027-03-20",
        },
    )
    record(
        "credit_request",
        request,
        {
            "fca_lending_authority": "producer" if eligible_farmer else "rural_home_613_3030",
            "ybs_reporting_basis": json.dumps(
                {
                    "filing_year": 2027,
                    "lending_title": "title_ii",
                    "loan_type": "real_estate_mortgage" if eligible_farmer else "rural_home",
                    "record_type": "loan",
                    "filing_treatment": "included" if eligible_farmer else "excluded",
                    "supporting_document": "DEMO-HEADLESS-2027-PRODUCER"
                    if eligible_farmer
                    else "DEMO-HEADLESS-2027-RURAL",
                }
            ),
        },
        source="document",
    )
    structure = entity_child(
        "collateral",
        collateral,
        "structure",
        {
            "structure_kind": "building",
            "residential_use": "Y",
            "detached_from_primary_residence": "N",
            "insurable_value": "300000.00",
        },
    )
    flood_document = ok(
        api.post("/documents", {"document_type": "flood_determination_form", "source": "Example Flood Co"}, officer)
    )["document_id"]
    flood_form = entity_child(
        "collateral",
        collateral,
        "flood_determination",
        {
            "structure_id": structure,
            "sfhdf_document_id": flood_document,
            "determination_date": day_one,
            "vendor": "Example Flood Co",
            "life_of_loan_tracking": "true",
            "flood_zone": "x",
            "in_sfha": "N",
            "community_participates": "Y",
        },
        source="third_party",
    )
    statement = entity_child(
        "party",
        party,
        "financial_statement",
        {"statement_type": "tax_return", "period_start": "2026-01-01", "period_end": "2026-12-31", "basis": "cash"},
    )
    entity_child(
        "financial_statement",
        statement,
        "income_line",
        {
            "source_category": "wages",
            "amount": "90000.00",
            "agricultural": "false",
            "recurring": "true",
            "ownership_share_pct": "1.0",
        },
    )
    if eligible_farmer:
        entity_child(
            "financial_statement",
            statement,
            "income_line",
            {
                "source_category": "crop_sales",
                "amount": "32500.00",
                "agricultural": "true",
                "recurring": "true",
                "ownership_share_pct": "1.0",
            },
            source="document",
        )
    pricing = ok(
        api.post(
            f"/credit-requests/{request}/pricing",
            {
                "terms": {
                    "note_rate": "6.500",
                    "rate_type": "fixed",
                    "accrual_basis": "actual_365",
                    "rate_set_date": day_one,
                }
            },
            officer,
        )
    )
    assert pricing["apr"] == "6.500"
    assert pricing["apor"] is not None
    ok(api.post(f"/credit-requests/{request}/pricing", {"terms": _fictional_signed_stub_terms()}, officer))

    # ------------------------------------------------------------------------------------------------
    # Stage 2. The valuation gives the sixth TRID element (the estimated value). Then the six elements are
    # on file, the Loan Estimate deadline exists, and the Loan Estimate goes out.
    # ------------------------------------------------------------------------------------------------
    # The evaluator is the party of the institution that the user of the appraiser is linked to.
    evaluator = ok(
        api.post(
            f"/applications/{app}/parties",
            {
                "party_id": "inst-party-appraiser",
                "role": "evaluator",
                "liability": "none",
                "signs_note": False,
            },
            officer,
        )
    )["party_id"]
    valuation = ok(api.post(f"/collateral/{collateral}/valuations", {"evaluator_party_id": evaluator}, officer))[
        "valuation_id"
    ]
    ok(
        api.post(
            f"/valuations/{valuation}/complete",
            {
                "facts": {
                    "valuation_kind": "appraisal",
                    "value": "310000.00",
                    "value_basis": "as_is",
                    "effective_date": day_one,
                    "report_date": day_one,
                    "credential": "state_certified",
                    "independence_attestation": "true",
                    "no_target_value_certification": "true",
                }
            },
            user_with("appraiser"),
        )
    )
    assert api.get(f"/collateral/{collateral}/valuation-list", officer).json()["items"][0]["value"] == "310000.00"
    kinds = [event["event_type"] for event in ok(api.get(f"/applications/{app}/events", officer))["items"]]
    assert "EV-03" in kinds  # the six elements of the application are on file
    deadlines = ok(api.get(f"/applications/{app}/deadlines", officer))
    assert "DL-01" in [row["deadline_rule_id"] for row in deadlines["legal"]]  # the Loan Estimate deadline

    # The valuation is relied on, and its copy goes to the applicant with the notice N-03.
    ok(api.post(f"/valuations/{valuation}/rely-on", {}, underwriter))
    notice_body = {"recipient_party_id": party, "method": "in_person"}
    ok(api.post(f"/applications/{app}/notices/N-03/send", {**notice_body, "valuation_id": valuation}, officer))

    # ------------------------------------------------------------------------------------------------
    # Stage 3. The Loan Estimate goes out. The applicant receives it and says that they want to proceed.
    # ------------------------------------------------------------------------------------------------
    entity_child(
        "party",
        party,
        "address",
        {
            "address_type": "mailing",
            "line1": "100 Example Lane",
            "city": "Exampleton",
            "state": "IA",
            "postal_code": "50000",
            "county_fips": COUNTY,
        },
    )
    source_document = ok(
        api.post("/documents", {"document_type": "other", "source": "Fictional Loan Estimate evidence"}, officer)
    )["document_id"]
    involvement = ok(
        api.post(
            f"/applications/{app}/credit-requests/{request}/originator-involvements",
            {
                "originator_user_id": officer,
                "nmlsr_identifier": "123456",
                "reporting_basis": {
                    "source": "Fictional origination record",
                    "effective_from": day_one,
                    "assessed_on": day_one,
                    "acted_as_mlo": True,
                    "primary_responsibility": True,
                    "identifier_source": "Fictional record",
                },
            },
            officer,
        )
    )["involvement_id"]
    evidence = {
        "evidence_document_id": source_document,
        "rate_locked": False,
        "escrow_required": False,
        "cost_offer_expires_at": "2027-03-15T17:00:00-05:00",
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
    ok(api.post(f"/applications/{app}/credit-requests/{request}/loan-estimate-evidence", evidence, officer))
    loan_estimate = ok(api.post(f"/applications/{app}/notices/N-08-LE/send", notice_body, officer))
    ok(
        api.post(
            f"/communications/{loan_estimate['communication_ids'][0]}/receipt",
            {"received_on": day_one, "receipt_note": "Applicant signed the receipt."},
            officer,
        )
    )
    intent = ok(
        api.post(f"/applications/{app}/intent-to-proceed", {"method": "in_person", "who": "Rowan Example"}, officer)
    )
    assert intent["status"] == "received"

    # ------------------------------------------------------------------------------------------------
    # Stage 4. The application is complete. The decision comes from a user with authority.
    # ------------------------------------------------------------------------------------------------
    ok(
        api.post(
            f"/applications/{app}/organization",
            {
                "originating_institution_id": "demo-originating-institution",
                "originating_office_id": "demo-originating-office",
            },
            officer,
        )
    )
    blocked = ok(api.get(f"/applications/{app}/gates/G-03", officer))
    assert blocked["passed"] is False
    assert "G03_STATUS" in codes(blocked["blockers"])  # the application is not complete yet
    complete = ok(api.post(f"/applications/{app}/complete", {}, officer))
    assert complete["status"] == "underwriting"
    # Each flag of the conditions before the decision: the lending limit check (DL-34) is done by the lender.
    ok(
        api.post(
            f"/applications/{app}/conditions",
            {"condition": "lending_limit_checked", "note": "Checked the lending limit."},
            officer,
        )
    )
    # Verify the known income and property obligations before the separate underwriter conclusion.
    atr_document = ok(
        api.post(
            "/documents",
            {"document_type": "other", "source": "Synthetic payroll and property records", "application_id": app},
            officer,
        )
    )["document_id"]
    dti_evidence = {
        "loan": {
            "type": "amortizing",
            "principal": "250000.00",
            "term_months": 360,
            "introductory_rate": "0.065",
            "fully_indexed_rate": "0.065",
            "source": "note terms",
            "verification": "verified",
        },
        "income": [
            {
                "description": "wages",
                "amount": "90000.00",
                "months": 12,
                "source": "payroll",
                "verification": "verified",
                "supporting_document_id": atr_document,
                "party_id": party,
                "kind": "wages",
            }
        ],
        "debts": [
            {
                "description": "tax and required insurance",
                "amount": "150",
                "months": 1,
                "source": "property cost records",
                "verification": "verified",
                "supporting_document_id": atr_document,
                "kind": "mortgage_obligations",
            }
        ],
        "income_complete": True,
        "debt_complete": True,
    }
    dti = ok(api.post(f"/credit-requests/{request}/dti", {"evidence": dti_evidence}, underwriter))
    review = {
        "document_id": atr_document,
        "calculation_id": dti["calculation_id"],
        "terms": TERMS,
        "conclusion": "can_repay",
        "rationale": "Reviewed recurring income and documented obligations.",
        "income_review": {"document_id": atr_document, "future_changes_considered": True},
        "employment": [{"party_id": party, "method": "oral", "notes": "Verified current employment with payroll."}],
        "simultaneous_loan": {"document_id": atr_document, "included": False},
        "mortgage_obligations": {"document_id": atr_document, "included": True},
        "current_debt": [{"party_id": party, "document_id": atr_document}],
        "credit_history": [{"party_id": party, "document_id": atr_document}],
    }
    ok(api.post(f"/credit-requests/{request}/atr", {"evidence": review}, underwriter))
    gate = ok(api.get(f"/applications/{app}/gates/G-03", officer))
    assert gate["passed"] is True, gate["blockers"]

    ok(
        api.post(
            f"/applications/{app}/underwriting/standards",
            {"standards": [{"standard": "ltv", "measured": "80", "threshold": "90", "met": True}]},
            underwriter,
        )
    )
    decided = ok(
        api.post(
            f"/applications/{app}/decision",
            {"decision": "approve", "risk_rating": 4, "approved_terms": {request: TERMS}},
            approver,
        )
    )
    assert decided["status"] == "approved"
    decision = ok(api.get(f"/applications/{app}/decision", officer))
    assert decision["decision"] == "approve"
    assert decision["decided_by"] == [approver]
    assert decision["reasons"] == []  # an approval has no adverse reasons, so no second user confirms any
    # The notice of action (N-01) prints the address of the institution, from the reference data.
    ok(api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "in_person"}, officer))
    accepted = ok(api.post(f"/applications/{app}/commitment/accept", {}, officer))
    assert accepted["status"] == "closing_prep"

    # ------------------------------------------------------------------------------------------------
    # Stage 5. The closer records the executed terms. The Closing Disclosure goes out. Gate G-05 names each
    # blocker; the test satisfies each one and moves the clock past each waiting period.
    # ------------------------------------------------------------------------------------------------
    ok(api.post(f"/credit-requests/{request}/executed-terms", {"terms": TERMS}, closer))
    closing_disclosure = ok(api.post(f"/applications/{app}/notices/N-08-CD/send", notice_body, officer))
    ok(
        api.post(
            f"/communications/{closing_disclosure['communication_ids'][0]}/receipt",
            {"received_on": day_one, "receipt_note": "Applicant signed the receipt."},
            officer,
        )
    )

    before = ok(api.get(f"/applications/{app}/closing", officer))
    assert "AR-20" in {blocker["spec_id"] for blocker in before["blockers"]}
    attest_home(api, app, request, linked["collateral_link_id"], collateral, officer, day_one)
    after = ok(api.get(f"/applications/{app}/closing", officer))
    assert "AR-20" not in {blocker["spec_id"] for blocker in after["blockers"]}

    satisfied: list[str] = []
    for _ in range(10):
        closing = ok(api.get(f"/applications/{app}/closing", officer))
        if closing["passed"]:
            break
        assert closing["blockers"], "gate G-05 is not passed and names no blocker"
        for blocker in closing["blockers"]:
            code = blocker["code"]
            satisfied.append(code)
            if code == "DL-25_NOT_MET":
                ok(api.post(f"/applications/{app}/notices/N-05/send", notice_body, officer))
            elif code == "DL-26_NOT_MET":
                options = ok(api.get(f"/applications/{app}/flood-determination-completion-options", officer))["items"]
                (duty,) = [item for item in options if item["credit_request_id"] == request]
                assert any(
                    form["flood_determination_id"] == flood_form and form["evidence_document_id"] == flood_document
                    for form in duty["forms"]
                )
                ok(
                    api.post(
                        f"/applications/{app}/flood-determination-completions",
                        {
                            "deadline_id": duty["deadline_id"],
                            "flood_determination_id": flood_form,
                            "evidence_document_id": flood_document,
                        },
                        officer,
                    )
                )
            elif code == "G05_BEFORE_EARLIEST_CONSUMMATION_DATE":
                earliest = ok(api.get(f"/applications/{app}/deadlines", officer))["earliest_consummation"]["date"]
                ok(api.post("/clock", {"now": f"{earliest}T09:00:00-06:00"}, admin))
            else:
                pytest.fail(f"the test has no act for the blocker {code}: {blocker['text']}")
    else:
        pytest.fail(f"gate G-05 still has blockers: {closing['blockers']}")
    assert "G05_BEFORE_EARLIEST_CONSUMMATION_DATE" in satisfied  # the clock moved past a waiting period

    # ------------------------------------------------------------------------------------------------
    # Stage 6. Gate G-05 has no blocker. The closer consummates. Two users disburse. The loan is booked.
    # ------------------------------------------------------------------------------------------------
    today = ok(api.get("/about"))["now"][:10]
    consummated = ok(api.post(f"/applications/{app}/consummate", {"consummation_date": today}, closer))
    assert consummated["status"] == "consummated"
    loan = consummated["loan_ids"][0]
    authorized = ok(
        api.post(
            f"/applications/{app}/disbursements",
            {"loan_id": loan, "amount": "250000.00", "payee": "Example Title Co", "payee_verification": "call-back"},
            authorizer,
        )
    )
    # Gate G-06 runs at the release. `disbursements.list` shows its blockers: satisfy each one.
    link = ok(api.get(f"/applications/{app}", officer))["credit_requests"][0]["collateral"][0]["collateral_link_id"]
    for _ in range(5):
        listed = ok(api.get(f"/applications/{app}/disbursements", releaser))["items"]
        assert [item["state"] for item in listed] == ["authorized"]
        if not listed[0]["blockers"]:
            break
        for blocker in listed[0]["blockers"]:
            if blocker["code"] == "G06_LIEN_POSITION_NOT_CONFIRMED":
                record("collateral_link", link, {"lien_position_confirmed": "true"}, source="staff_observed")
            elif blocker["code"] == "G06_HAZARD_INSURANCE_MISSING":
                entity_child(
                    "collateral",
                    collateral,
                    "insurance_policy",
                    {
                        "coverage_type": "hazard",
                        "carrier": "Example Mutual",
                        "policy_number": "HZ-0001",
                        "building_coverage": "300000.00",
                        "effective_date": today,
                        "expiry_date": "2028-03-09",
                        "mortgagee_clause": "The institution, its successors and assigns",
                    },
                    source="document",
                )
            else:
                pytest.fail(f"the test has no act for the blocker {blocker['code']}: {blocker['text']}")
    else:
        pytest.fail(f"gate G-06 still has blockers: {listed[0]['blockers']}")
    released = ok(api.post(f"/disbursements/{authorized['disbursement_id']}/release", {}, releaser))
    assert released["status"] == "funded"
    booked = ok(api.post(f"/loans/{loan}/book", {"booked_terms": TERMS, "classification": CLASSIFICATION}, closer))
    assert booked["status"] == "booked"

    # ------------------------------------------------------------------------------------------------
    # Stage 7. The application is booked. The snapshot is stored. The event log has the path in order.
    # ------------------------------------------------------------------------------------------------
    assert ok(api.get(f"/applications/{app}", officer))["status"] == "booked"
    snapshot = ok(api.get(f"/loans/{loan}/snapshot", officer))
    assert snapshot["content"]["terms"][request]["booked"]["rate"] == "6.500"
    ybs_scope = next(
        item
        for item in snapshot["content"]["determinations"]
        if item["rule_id"] == "AR-14" and item["subject_id"] == request
    )
    assert ybs_scope["outcome"] == ybs_scope["effective_outcome"] == ("ybs" if eligible_farmer else "not_applicable")
    assert ybs_scope["details"]["scope_status"] == ("included" if eligible_farmer else "excluded")
    assert f"credit_request:{request}:ybs_reporting_basis" in ybs_scope["facts_read"]
    if eligible_farmer:
        assert snapshot["content"]["loan"]["ybs_beginning"] is True
    else:
        assert all(f"ybs_{name}" not in snapshot["content"]["loan"] for name in ("young", "beginning", "small"))
    reg_z_purpose = next(
        item
        for item in snapshot["content"]["determinations"]
        if item["rule_id"] == "AR-01" and item["subject_id"] == request
    )
    assert reg_z_purpose["outcome"] == "consumer"
    report = ok(api.get("/reports/ybs", officer, period_start="2027-01-01", period_end="2027-12-31"))
    assert report["loans"] == report["beginning"]["count"] == int(eligible_farmer)
    assert report["unflagged"] == []
    assert snapshot["content"]["terms"][request]["approved"]["amount"] == "250000.00"
    events = ok(api.get(f"/applications/{app}/events", officer))["items"]
    chronological = [event["event_type"] for event in reversed(events)]
    path = [
        "EV-01",  # the application is received
        "EV-03",  # the sixth TRID element
        "EV-08",  # the valuation is complete
        "EV-05",  # the Loan Estimate is sent
        "EV-06",  # the applicant wants to proceed
        "EV-04",  # the application is complete
        "EV-10",  # the credit decision
        "notice_sent:N-08-CD",  # the Closing Disclosure
        "EV-14",  # the applicant received the Closing Disclosure
        "EV-16",  # consummation
        "EV-17",  # the funds go out
        "EV-18",  # the loan is booked
    ]
    remaining = iter(chronological)
    for wanted in path:
        assert any(kind == wanted for kind in remaining), f"{wanted} is missing or out of order in {chronological}"


@pytest.mark.operation(
    "system.about", "system.operations", "applications.create", "applications.add_party", "deadlines.list"
)
def test_the_example_client_works_over_the_api(api, user_with):
    """`examples/headless_client.py` runs its first steps against the API. No server starts."""

    def send(method, url, headers, body):
        response = api.client.request(method, url, headers=headers, content=body)
        return response.status_code, response.content

    client = LosClient("http://testserver", user_with("loan_officer"), send=send)
    lines = first_steps(client)
    assert [line.split(":")[0] for line in lines] == [
        "system.about",
        "system.operations",
        "applications.create",
        "applications.add_party",
        "deadlines.list",
    ]
    assert all(": 200 " in line for line in lines), lines
    assert "is received" in lines[2]
