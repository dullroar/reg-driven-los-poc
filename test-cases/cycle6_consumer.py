"""Checkpoint C: documented Regulation X and MLA scenarios, HTTP only."""

from cases import case
from flows import (
    add_party,
    assign_originating_office,
    build_consumer_home,
    child,
    record,
    record_respa_home_evidence,
    set_clock,
)
from harness import APPR1, EXAM, OFFICER

import data


def _document(c, source):
    return c.ok(c.api.post("/documents", {"document_type": "other", "source": source}, OFFICER), source)["document_id"]


def _determination(c, app, request, rule):
    c.ok(c.api.post(f"/applications/{app}/determinations/run", {}, OFFICER), "run the rules")
    rows = c.ok(c.api.get(f"/applications/{app}/determinations", EXAM), "read exact request determinations")["items"]
    rows = [r for r in rows if (r["rule_id"], r["subject_id"]) == (rule, request)]
    c.need(len(rows) == 1, f"{rule} is linked to the exact request", rows)
    return c.ok(c.api.get(f"/determinations/{rows[0]['determination_id']}", EXAM), f"read the {rule} evidence")


def _order(c, app, request, party):
    evidence = {
        "party_id": party,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": _document(c, "Fictional reviewed active-duty order"),
        "source_reference": "Fictional active-duty source, no legal safe harbor",
    }
    return c.ok(
        c.api.post(f"/applications/{app}/credit-requests/{request}/mla/own-status", evidence, OFFICER),
        "record the scoped staff review",
    )


@case("CC-01", "Documented purchase mortgage is covered by Regulation X origination rules")
def covered_respa(c):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, data.HALVORSON)
    record_respa_home_evidence(c, ids)
    result = _determination(c, ids["app"], ids["request"], "AR-20")
    c.expect(result["outcome"] == "covered", "The actual mortgage and lender record establish coverage", result)
    c.expect(
        result["details"]["disclosure_route"] == "partial_trid",
        "Integrated route does not exempt the loan from all of Regulation X",
        result,
    )
    trigger = c.ok(
        c.api.post(
            f"/applications/{ids['app']}/credit-requests/{ids['request']}/respa-counseling-triggers",
            {
                "trigger_kind": "sufficient_information",
                "received_at": "2027-03-01T09:00:00-06:00",
                "received_by": "lender",
                "evidence_document_id": _document(c, "Fictional home loan application information receipt"),
                "calendar_document_id": _document(c, "Fictional March open-office calendar"),
                "calendar_through": "2027-03-04",
                "office_open_dates": ["2027-03-02", "2027-03-03", "2027-03-04"],
            },
            OFFICER,
        ),
        "record the exact independent counseling trigger",
    )["event_id"]
    path = f"/applications/{ids['app']}/deadlines"
    deadlines = c.ok(c.api.get(path, EXAM), "read legal Regulation X deadline states")["legal"]
    c.expect(
        any(
            (r["deadline_rule_id"], r["status"], r["trigger_event_id"], r["due_at"])
            == ("DL-35", "open", trigger, "2027-03-04")
            for r in deadlines
        ),
        "Independent counseling duty remains open",
        deadlines,
    )


@case("CC-02", "Documented agricultural operating credit is exempt from Regulation X")
def exempt_respa(c):
    set_clock(c, "2027-03-01")
    app = c.ok(c.api.post("/applications", {"channel": "in_person"}, OFFICER), "take an agricultural application")[
        "application_id"
    ]
    add_party(c, app, {"party_kind": "individual", "legal_name": "Fictional Cycle Six Farm Applicant"}, "applicant")
    request = c.ok(
        c.api.post(
            f"/applications/{app}/credit-requests",
            {
                "facts": {"requested_amount": "250000.00", "credit_form": "closed_end", "product_id": "other"},
                "purposes": [
                    {"use_of_proceeds": "operating_inputs", "amount": "250000.00", "purpose_class": "agricultural"}
                ],
            },
            OFFICER,
        ),
        "document a wholly agricultural operating purpose",
    )["credit_request_id"]
    purpose = _determination(c, app, request, "AR-01")
    result = _determination(c, app, request, "AR-20")
    c.expect(purpose["outcome"] == "agricultural", "The current purpose is agricultural", purpose)
    c.expect(result["outcome"] == "exempt", "Regulation X is exempt on this request", result)
    c.expect(
        result["outcomes_read"].get(f"AR-01:{request}") == "agricultural" and not result["missing_facts"],
        "The reason is the agricultural-purpose route, not a missing collateral record",
        result,
    )


@case("CC-03", "Covered borrower is refused an above-limit Military Lending Act offer")
def blocked_mapr(c):
    set_clock(c, "2027-03-01")
    app = c.ok(c.api.post("/applications", {"channel": "in_person"}, OFFICER), "take a fictional consumer application")[
        "application_id"
    ]
    party = add_party(
        c,
        app,
        {
            "party_kind": "individual",
            "legal_name": "Fictional Cycle Six Service Member",
            "tax_id": "000-00-0529",
            "tax_id_type": "ssn",
            "date_of_birth": "1988-04-12",
            "citizenship_status": "us_citizen",
        },
        "applicant",
    )
    child(
        c,
        "party",
        party,
        "address",
        {
            "address_type": "residence",
            "line1": "100 Example Lane",
            "city": "Exampleton",
            "state": "IA",
            "postal_code": "50000",
            "county_fips": "19169",
        },
    )
    record(
        c,
        "party",
        party,
        {
            "owns_agricultural_land": "Y",
            "produces_agricultural_products": "Y",
            "farming_posture": "part_time",
            "existing_exposure": "0.00",
            "identity_verification": '{"method":"id","result":"verified"}',
            "alert_status": "none",
        },
        source="document",
    )
    record(
        c, "application", app, {"notice_recipient_party_id": party, "speculation_attestation": "Y"}, source="document"
    )
    assign_originating_office(c, app)
    request = c.ok(
        c.api.post(
            f"/applications/{app}/credit-requests",
            {
                "facts": {"requested_amount": "12000.00", "credit_form": "closed_end", "product_id": "other"},
                "purposes": [
                    {
                        "use_of_proceeds": "machinery_equipment",
                        "amount": "10000.00",
                        "purpose_class": "personal_family_household",
                    },
                    {"use_of_proceeds": "other", "amount": "2000.00", "purpose_class": "personal_family_household"},
                ],
            },
            OFFICER,
        ),
        "make separate tractor and cash allocations",
    )["credit_request_id"]
    asset = c.ok(
        c.api.post(
            f"/credit-requests/{request}/collateral",
            {
                "collateral": {
                    "collateral_type": "equipment",
                    "state": "IA",
                    "county_fips": "19169",
                    "has_structure": "N",
                },
                "link": {"lien_position": "1"},
            },
            OFFICER,
        ),
        "link the exact tractor",
    )["collateral_id"]
    overview = c.ok(c.api.get(f"/applications/{app}", OFFICER), "read actual allocation IDs")
    request_row = next(r for r in overview["credit_requests"] if r["credit_request_id"] == request)
    purchase = next(a for a in request_row["purposes"] if a["use_of_proceeds"] == "machinery_equipment")
    record(
        c,
        "purpose_allocation",
        purchase["purpose_allocation_id"],
        {"property_improved_or_acquired": asset},
        source="document",
    )
    path = f"/applications/{app}/credit-requests/{request}/mla"
    c.ok(
        c.api.post(
            path + "/transaction",
            {
                "purpose": "personal_property_purchase",
                "financed_object": asset,
                "secured_object": asset,
                "cash_out": True,
                "reg_z_disclosures_apply": True,
                "consumer_credit": True,
                "source_document_id": _document(c, "Fictional tractor and separate cash terms"),
                "source_reference": "Fictional purchase with unrelated cash proceeds",
            },
            OFFICER,
        ),
        "record exact mixed credit terms",
    )
    _order(c, app, request, party)
    coverage = _determination(c, app, request, "AR-21")
    c.expect(
        coverage["outcome"] == "covered",
        "The cash advance defeats purchase-only exclusion for the reviewed member",
        coverage,
    )
    c.expect(
        coverage["details"]["safe_harbor"] == "not_established", "No statutory-source safe harbor is claimed", coverage
    )
    terms = {
        "amount": "12000.00",
        "rate": "36.000",
        "maturity_date": "2027-04-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "12360.10",
    }
    c.ok(
        c.api.post(
            path + "/mapr-evidence",
            {
                "terms": terms,
                "months": 1,
                "advance_on": "2027-03-01",
                "fee_inventory": [],
                "document_id": _document(c, "Fictional exact payment and charges"),
                "source_reference": "One regular monthly payment",
            },
            OFFICER,
        ),
        "record terms and the complete fee inventory for 36.01 percent",
    )
    clause_review = {
        "waiver_legal_recourse": False,
        "mandatory_arbitration": False,
        "onerous_legal_notice": False,
        "unreasonable_legal_action_notice": False,
        "prepayment_prohibited": False,
        "prepayment_penalty": False,
        "required_allotment": False,
        "account_access": "none",
        "vehicle_title_security": False,
        "same_creditor_rollover": False,
    }
    c.ok(
        c.api.post(
            path + "/terms-evidence",
            {
                "stage": "offer",
                "terms": terms,
                "document_id": _document(c, "Fictional offered contract"),
                "source_reference": "Scoped clause review on the offered version",
                "clauses": clause_review,
            },
            OFFICER,
        ),
        "record exact proposed contract evidence",
    )
    c.ok(c.api.post(f"/applications/{app}/complete", {}, OFFICER), "complete the application")
    _determination(c, app, request, "AR-21")
    offer = c.api.post(
        f"/applications/{app}/decision",
        {
            "decision": "approve",
            "risk_rating": 3,
            "approved_terms": {request: terms},
        },
        APPR1,
    )
    c.expect(offer.status == 409, "The above-limit offer is refused", offer.body)
    c.expect("G03_MLA_MAPR_EXCEEDS" in offer.blocker_codes, "The refusal specifically names the MAPR cap", offer.body)


@case("CC-04", "Documented covered-member home borrower has a dwelling-secured MLA exclusion")
def home_mla(c):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, data.HALVORSON)
    evidence = _order(c, ids["app"], ids["request"], ids["parties"][0])
    c.expect(bool(evidence["status_event_id"]), "The exact applicant active-duty evidence was retained", evidence)
    result = _determination(c, ids["app"], ids["request"], "AR-21")
    c.expect(
        result["outcome"] == "not_covered" and result["details"]["basis"] == "dwelling_lien",
        "A real dwelling lien excludes this request independently of the status",
        result,
    )
    c.expect(
        result["details"]["collateral_link_id"] == ids["link"], "The rule names this request’s actual lien", result
    )
