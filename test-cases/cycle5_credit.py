"""B07 credit evidence cases: HTTP only, fictional facts and independent outcomes."""

import copy
import json
from decimal import Decimal

from cases import case, rc05, record_ybs_scope
from flows import (
    assign_originating_office,
    build_business,
    build_consumer_home,
    clear_closing_gate,
    fund_and_book,
    outcomes,
    record,
    set_clock,
)
from harness import APPR1, CLOSER, COMP, EXAM, OFFICER, UW1

import data as d


def _application(c, name, exposure, amount, purpose="personal_family_household"):
    app = c.ok(c.api.post("/applications", {"channel": "in_person"}, OFFICER), "create application")["application_id"]
    party = c.ok(
        c.api.post(
            f"/applications/{app}/parties",
            {
                "party": {"party_kind": "individual", "legal_name": name, "existing_exposure": exposure},
                "role": "applicant",
                "liability": "primary",
                "signs_note": True,
            },
            OFFICER,
        ),
        "add applicant",
    )["party_id"]
    request = c.ok(
        c.api.post(
            f"/applications/{app}/credit-requests",
            {
                "facts": {"requested_amount": amount, "credit_form": "closed_end"},
                "purposes": [{"amount": amount, "use_of_proceeds": "operating_inputs", "purpose_class": purpose}],
            },
            OFFICER,
        ),
        "add credit request",
    )["credit_request_id"]
    return app, party, request


def _fact(c, entity, row, name):
    return c.ok(c.api.get(f"/entities/{entity}/{row}/facts", OFFICER), "read the current fact")["facts"][name]


def _ar15(c, app):
    c.ok(c.api.post(f"/applications/{app}/determinations/run", {}, OFFICER), "run the determinations")
    items = c.ok(c.api.get(f"/applications/{app}/determinations", OFFICER), "list determinations")["items"]
    row = next(item for item in items if item["rule_id"] == "AR-15")
    return c.ok(c.api.get(f"/determinations/{row['determination_id']}", OFFICER), "read lending limit")


@case("CB-02", "A guarantee adds only its documented amount and can end")
def guarantee(c):
    set_clock(c, "2027-03-01")
    app, provider, _ = _application(c, "CB02 Example Provider", "10000000", "1000000")
    before = _ar15(c, app)
    c.need(
        Decimal(before["details"]["borrower_total"]) == Decimal("11000000"), "initial exposure is 11,000,000", before
    )
    other, protected, request = _application(c, "CB02 Example Protected", "2000000", "2000000")
    doc = c.ok(
        c.api.post("/documents", {"document_type": "other", "source": "CB02 fictional loan record"}, OFFICER),
        "record supporting document",
    )["document_id"]
    coverage = {
        "obligation_id": request,
        "outstanding_amount": "2000000",
        "as_of": "2027-03-01",
        "provider_exposure_fact_id": str(_fact(c, "party", provider, "existing_exposure")["fact_id"]),
        "already_in_provider_exposure": False,
    }
    body = {
        "credit_request_id": request,
        "provider_party_id": provider,
        "protected_party_id": protected,
        "values": {
            "covered_amount": "500000",
            "effective_date": "2027-02-28",
            "document_id": doc,
            "signature_basis": "voluntary",
            "coverage_base": coverage,
            "signature_evidence": {
                "document_id": doc,
                "applicant_qualifies": True,
                "additional_liability_needed": False,
                "applicant_selected_provider": True,
                "creditor_required": False,
                "business_role": None,
                "relationship": "none",
            },
        },
    }
    prefix = f"/applications/{other}/guarantees"
    first = c.ok(c.api.post(prefix, body, OFFICER), "record the guarantee")["guarantee_id"]
    replay = c.ok(c.api.post(prefix, body, OFFICER), "retry the same guarantee")["guarantee_id"]
    c.expect(replay == first, "the same evidence is not duplicated", replay)
    partial = _ar15(c, app)
    c.expect(
        Decimal(partial["details"]["borrower_total"]) == Decimal("11500000"),
        "500,000 is attributed, not 2,000,000",
        partial,
    )
    c.ok(
        c.api.post(
            f"/entities/party/{provider}/facts",
            {
                "values": {"existing_exposure": "10050000"},
                "source": "staff_observed",
                "change_reason": "Updated aggregate",
            },
            OFFICER,
        ),
        "update provider exposure",
    )
    stale = _ar15(c, app)
    c.expect(stale["outcome"] == "indeterminate", "changed source leaves stale guarantee under review", stale)
    coverage["provider_exposure_fact_id"] = str(_fact(c, "party", provider, "existing_exposure")["fact_id"])
    c.ok(
        c.api.post(
            f"{prefix}/{first}/change",
            {"values": {"covered_amount": "250000", "coverage_base": coverage}, "reason": "Reviewed source and amount"},
            OFFICER,
        ),
        "change guarantee evidence",
    )
    changed = _ar15(c, app)
    c.expect(
        Decimal(changed["details"]["borrower_total"]) == Decimal("11300000"), "revised total is 11,300,000", changed
    )
    c.ok(
        c.api.post(f"{prefix}/{first}/end", {"end_date": "2027-03-01", "reason": "Release effective today"}, OFFICER),
        "end guarantee",
    )
    ended = _ar15(c, app)
    c.expect(
        Decimal(ended["details"]["borrower_total"]) == Decimal("11050000"),
        "released guarantee no longer adds exposure",
        ended,
    )
    prior = c.ok(c.api.get(f"/determinations/{partial['determination_id']}", OFFICER), "read earlier determination")
    c.expect(
        Decimal(prior["details"]["borrower_total"]) == Decimal("11500000") and prior["superseded_at"] is not None,
        "earlier amount remains in history",
        prior,
    )
    for reverse in (False, True):
        spouse_app, spouse, _ = _application(c, f"CB02 Spouse {reverse}", "0", "1000")
        target_app, applicant, obligation = _application(c, f"CB02 Applicant {reverse}", "0", "2000")
        first_party, second_party = (applicant, spouse) if reverse else (spouse, applicant)
        c.ok(
            c.api.post(
                f"/parties/{first_party}/relationships",
                {"to_party_id": second_party, "values": {"relationship_type": "spouse_of"}},
                OFFICER,
            ),
            "record spouse relationship",
        )
        candidate = copy.deepcopy(body)
        candidate.update(credit_request_id=obligation, provider_party_id=spouse, protected_party_id=applicant)
        candidate["values"]["covered_amount"] = "500"
        candidate["values"]["coverage_base"].update(
            obligation_id=obligation,
            outstanding_amount="2000",
            provider_exposure_fact_id=str(_fact(c, "party", spouse, "existing_exposure")["fact_id"]),
        )
        candidate["values"]["signature_basis"] = "needed_additional_party"
        candidate["values"]["signature_evidence"].update(
            applicant_qualifies=False,
            additional_liability_needed=True,
            applicant_selected_provider=True,
            creditor_required=True,
            relationship="spouse",
        )
        target = f"/applications/{target_app}/guarantees"
        c.refused(c.api.post(target, candidate, OFFICER), "creditor cannot require spouse as additional party", 422)
        c.expect(
            c.ok(c.api.get(target, OFFICER), "read guarantees after refusal")["items"] == [],
            "refusal creates no guarantee",
        )
        candidate["values"]["signature_evidence"]["creditor_required"] = False
        c.ok(c.api.post(target, candidate, OFFICER), "record applicant-selected voluntary spouse")


@case("CB-03", "Office assignment and actual originator evidence remain distinct")
def organization(c):
    set_clock(c, "2027-03-01")
    app, _, request = _application(c, "CB03 Example Applicant", "0", "100000")
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03?decision=approve", OFFICER), "check offer prerequisites")
    c.expect(
        any(row["code"] == "G03_ORGANIZATION_MISSING" for row in gate["blockers"]),
        "missing office blocks an offer",
        gate,
    )
    facts = c.ok(c.api.get(f"/entities/application/{app}/facts", OFFICER), "read assignment facts")["facts"]
    officer_version = facts["assigned_officer_user_id"]["fact_id"]
    c.ok(
        c.api.post(
            f"/applications/{app}/organization",
            {
                "originating_institution_id": "demo-originating-institution",
                "originating_office_id": "demo-originating-office",
            },
            OFFICER,
        ),
        "record office",
    )
    facts = c.ok(c.api.get(f"/entities/application/{app}/facts", OFFICER), "read recorded office")["facts"]
    c.expect(
        facts["originating_office_id"]["value"] == "demo-originating-office"
        and facts["assigned_officer_user_id"]["fact_id"] == officer_version,
        "office is explicit and officer assignment is unchanged",
        facts,
    )
    involvements = f"/applications/{app}/credit-requests/{request}/originator-involvements"
    c.expect(
        c.ok(c.api.get(involvements, OFFICER), "read originators")["items"] == [],
        "office and officer do not establish actual involvement",
    )
    profile = {
        "nmlsr_identifier": "123456",
        "assignment_evidence": {
            "source": "CB03 fictional institution record",
            "effective_from": "2027-01-01",
            "effective_to": None,
            "attested_on": "2027-03-01",
        },
    }
    c.ok(c.api.post("/officers/u-officer/originator-profile", profile, COMP), "record fictional profile")
    c.expect(
        c.ok(c.api.get(involvements, OFFICER), "read originators again")["items"] == [],
        "profile alone does not establish transaction involvement",
    )
    involvement = {
        "originator_user_id": "u-officer",
        "nmlsr_identifier": "123456",
        "reporting_basis": {
            "source": "CB03 fictional transaction record",
            "effective_from": "2027-01-01",
            "effective_to": None,
            "assessed_on": "2027-03-01",
            "acted_as_mlo": True,
            "primary_responsibility": True,
            "primary_selection_source": "CB03 responsibility assessment",
            "written_policy_source": "CB03 written policy",
            "identifier_source": "CB03 assignment document",
            "identifier_not_assigned": False,
            "identifier_not_required": False,
        },
    }
    c.ok(c.api.post(involvements, involvement, OFFICER), "record actual involvement")
    items = c.ok(c.api.get(involvements, EXAM), "examiner reads involvement")["items"]
    c.expect(
        len(items) == 1 and items[0]["nmlsr_identifier"] == "123456" and items[0]["recorded_by"] == OFFICER,
        "the recorded originator and actor are available",
        items,
    )
    c.refused(c.api.post(involvements, involvement, EXAM), "examiner cannot record involvement", 403)
    _originator_q4_lock(c, involvement)


@case("CB-04", "Activity classification needs evidence and does not change booked history")
def classification(c):
    set_clock(c, "2027-03-01")
    app, _, request = _application(c, "CB04 Example Farmer", "0", "125000", "agricultural")
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03?decision=approve", OFFICER), "check activity requirement")
    c.expect(
        any(row["code"] == "G03_ACTIVITY_CLASS_MISSING" for row in gate["blockers"]),
        "unclassified agricultural offer is blocked",
        gate,
    )
    before = c.ok(c.api.get("/reports/classification", COMP), "read booked activity totals")
    path = f"/credit-requests/{request}/classifications"
    entry = {"code": "farm_operation", "source": "CB04 fictional farm operating plan", "effective_date": "2027-03-01"}
    c.ok(c.api.post(path, {"classifications": {"business_activity_class": entry}}, OFFICER), "record dated activity")
    fact = _fact(c, "credit_request", request, "business_activity_class")
    basis = _fact(c, "credit_request", request, "classification_basis")
    c.expect(
        fact["value"] == "farm_operation" and basis["value"]["business_activity_class"] == entry,
        "class and its code-bound source agree",
        basis,
    )
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03?decision=approve", OFFICER), "recheck activity")
    c.expect(
        not any(row["code"] == "G03_ACTIVITY_CLASS_MISSING" for row in gate["blockers"]),
        "supported activity clears its own blocker",
        gate,
    )
    after = c.ok(c.api.get("/reports/classification", COMP), "read booked totals again")
    c.expect(after == before, "an unbooked request does not change booked amounts", after)
    bad = c.api.post(
        path,
        {
            "classifications": {
                "business_activity_class": {"code": "other_identified", "source": "", "effective_date": "2027-03-01"}
            }
        },
        OFFICER,
    )
    c.refused(bad, "classification without source is refused", 422)
    _booked_classification_delta(c)


def _booked_classification_delta(c):
    """Book a distinct farm loan through the ordinary HTTP acts and preserve its classification."""
    persona = copy.deepcopy(d.HARTWIG)
    persona["entity"]["party"].update(legal_name="CB04 Example Grain LLC", tax_id="00-0007142")
    for i, owner in enumerate(persona["owners"]):
        owner["party"].update(legal_name=f"CB04 Example Owner {i + 1}", tax_id=f"000-00-71{i + 10:02d}")
    ids = build_business(c, persona)
    app, request = ids["app"], ids["request"]
    assign_originating_office(c, app)
    entry = {"code": "farm_operation", "source": "CB04 fictional crop operating plan", "effective_date": "2027-03-01"}
    c.ok(
        c.api.post(
            f"/credit-requests/{request}/classifications",
            {"classifications": {"business_activity_class": entry}},
            OFFICER,
        ),
        "classify the farm loan",
    )
    record_ybs_scope(c, request, "producer", "production_intermediate_term", "included", "CB04 fictional producer loan")
    for owner in ids["owners"]:
        record(c, "party", owner, {"produces_agricultural_products": "Y"}, source="applicant_stated")
    c.ok(c.api.post(f"/applications/{app}/complete", {}, OFFICER), "complete farm application")
    c.ok(
        c.api.post(
            f"/applications/{app}/conditions",
            {"condition": "lending_limit_checked", "note": "CB04 fictional review"},
            OFFICER,
        ),
        "record lending limit check",
    )
    c.ok(
        c.api.post(
            f"/applications/{app}/underwriting/standards",
            {
                "standards": [
                    {"standard": "debt_service_coverage", "measured": "1.42", "threshold": "1.25", "met": True},
                    {"standard": "working_capital_to_expenses", "measured": "0.31", "threshold": "0.20", "met": True},
                ]
            },
            UW1,
        ),
        "record underwriting standards",
    )
    c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {"decision": "approve", "risk_rating": 2, "approved_terms": {request: persona["terms"]}},
            APPR1,
        ),
        "approve farm loan",
    )
    c.ok(c.api.post(f"/applications/{app}/commitment/accept", {}, OFFICER), "accept commitment")
    c.ok(
        c.api.post(f"/credit-requests/{request}/executed-terms", {"terms": persona["terms"]}, CLOSER),
        "record executed terms",
    )
    notice = {"recipient_party_id": ids["primary"], "method": "in_person"}
    c.ok(c.api.post(f"/applications/{app}/notices/N-04/send", notice, OFFICER), "send EIR notice")
    clear_closing_gate(c, app, ids, notice)
    before = c.ok(c.api.get("/reports/classification", COMP), "read totals before booking")
    loan = fund_and_book(c, app, ids, persona)
    after = c.ok(c.api.get("/reports/classification", COMP), "read totals after booking")
    expected = Decimal("425000.00")
    c.expect(
        Decimal(after["classes"]["farm_operation"]) - Decimal(before["classes"]["farm_operation"]) == expected,
        "the actual booked farm adds exactly 425,000 to its class",
        {"before": before, "after": after},
    )
    c.expect(
        Decimal(after["total"]) - Decimal(before["total"]) == expected
        and after["unclassified"] == before["unclassified"],
        "total rises by 425,000 and unclassified stays fixed",
        {"before": before, "after": after},
    )
    c.expect(
        all(after["classes"][key] == value for key, value in before["classes"].items() if key != "farm_operation")
        and after["missing_principal"] == before["missing_principal"]
        and after["reconciled"] == before["reconciled"],
        "other classes and reconciliation status stay unchanged",
        {"before": before, "after": after},
    )
    snapshot = c.ok(c.api.get(f"/loans/{loan}/snapshot", OFFICER), "read booked snapshot")
    c.expect(
        snapshot["content"]["credit_requests"][0]["facts"]["business_activity_class"] == "farm_operation",
        "booked snapshot retains the original class",
        snapshot,
    )
    revised = {"code": "other_identified", "source": "CB04 fictional revised plan", "effective_date": "2027-03-01"}
    c.ok(
        c.api.post(
            f"/credit-requests/{request}/classifications",
            {"classifications": {"business_activity_class": revised}, "change_reason": "Revised documented activity"},
            OFFICER,
        ),
        "record a later classification correction",
    )
    current = _fact(c, "credit_request", request, "business_activity_class")
    c.expect(current["value"] == "other_identified", "the live classification really changed", current)
    later = c.ok(c.api.get("/reports/classification", COMP), "read booked totals after correction")
    c.expect(later == after, "later classification does not rewrite booked report", later)
    retained = c.ok(c.api.get(f"/loans/{loan}/snapshot", OFFICER), "read retained booked snapshot")
    c.expect(retained["content"] == snapshot["content"], "later correction does not rewrite snapshot", retained)


def _originator_q4_lock(c, involvement):
    """Create an actual withdrawn Q4 home application and verify its locked FIG field."""
    set_clock(c, "2027-10-04T09:00:00-05:00")
    persona = copy.deepcopy(d.HAUGEN)
    persona["borrowers"][0]["party"].update(legal_name="CB03 Filing Example", tax_id="900-00-0743")
    ids = build_consumer_home(c, persona)
    app, request = ids["app"], ids["request"]
    path = f"/applications/{app}/credit-requests/{request}/originator-involvements"
    evidence = copy.deepcopy(involvement)
    evidence["reporting_basis"]["assessed_on"] = "2027-10-04"
    evidence["reporting_basis"]["source"] = "CB03 fictional Q4 transaction record"
    c.ok(c.api.post(path, evidence, OFFICER), "record this Q4 transaction's originator")
    c.ok(c.api.post(f"/applications/{app}/withdraw", {}, OFFICER), "record actual Q4 withdrawal")
    c.need(outcomes(c, app).get("AR-08") == "reportable", "Q4 application is actually HMDA reportable")
    for party in ids["parties"]:
        c.ok(
            c.api.post(
                f"/applications/{app}/monitoring",
                {
                    "party_id": party,
                    "values": {
                        "sex": "female",
                        "collection_context": json.dumps({"channel": "in_person", "present": True}),
                    },
                },
                OFFICER,
            ),
            "record fictional monitoring response",
        )
    denial_profile = copy.deepcopy(d.VOSS)
    denial_profile["borrowers"][0]["party"].update(legal_name="Fictional FIG Reasons", tax_id="960-19-0540")
    denied = rc05(c, when="2027-10-04T09:00:00-05:00", persona=denial_profile)
    c.ok(
        c.api.post(
            f"/applications/{denied['app']}/monitoring",
            {
                "party_id": denied["primary"],
                "values": {
                    "sex": "female",
                    "collection_context": json.dumps({"channel": "in_person", "present": True}),
                },
            },
            OFFICER,
        ),
        "record the denied applicant's fictional monitoring response",
    )
    c.ok(c.api.post("/reports/hmda/2027Q4/build", {}, COMP), "build the fresh Q4 register")
    preview = c.ok(c.api.get("/reports/hmda/2027Q4", COMP), "read the Q4 register")
    c.need(not preview["problems"], "Q4 register has no readiness problems", preview["problems"])
    row = next(item for item in preview["rows"] if item["credit_request_id"] == request)
    c.expect(row["fig_values"]["95"] == ["123456", ""], "Q4 row selects the actual documented originator", row)
    slots = row["applicant_slots"]
    c.expect(
        slots["applicant_id"] == ids["primary"] and slots["co_applicant_state"] == "none",
        "the register retains the applicant role",
        slots,
    )
    denied_row = next(item for item in preview["rows"] if item["credit_request_id"] == denied["request"])
    c.ok(c.api.post("/reports/hmda/2027Q4/lock", {}, COMP), "lock the Q4 register")
    locked = c.ok(c.api.get("/reports/hmda/2027Q4", COMP), "read locked Q4")
    saved = next(item for item in locked["rows"] if item["credit_request_id"] == request)
    c.expect(
        locked["locked"] and saved["fig_values"]["95"] == ["123456", ""], "Q4 retains originator in locked row", saved
    )
    file = c.ok(c.api.get("/reports/hmda-file/2027?draft=true", COMP), "read the draft annual file")
    cells = [line.split("|") for line in file["content"].splitlines()]
    c.expect(
        len(cells[0]) == 15
        and cells[0][:4] == ["1", "Demonstration Farm Credit, ACA", "2027", "4"]
        and cells[0][4] == "",
        "the annual transmittal uses the fictional reporting profile and leaves unrecorded contact data blank",
        cells[0],
    )
    denied_line = next(line for line in cells if len(line) == 110 and line[2] == denied_row["uli"])
    c.expect(
        denied_line[67:72] == ["3", "", "", "", ""],
        "the four adopted score factors map to one credit-history code without duplicate codes or other text",
        denied_line[67:72],
    )
    matches = [line for line in cells if len(line) == 110 and line[2] == saved["uli"]]
    c.need(len(matches) == 1 and matches[0][94] == "123456", "serialized FIG position 95 names the originator", matches)
    c.expect(file["draft"] is True, "annual file retains its draft status", file)
    c.expect(
        matches[0][79] == "NA" and matches[0][108] == "2",
        "the withdrawn closed-end record has no reportable DTI and serializes as closed-end",
        matches[0],
    )
    revised_profile = {
        "nmlsr_identifier": "234567",
        "assignment_evidence": {
            "source": "CB03 fictional later assignment record",
            "effective_from": "2027-10-04",
            "effective_to": None,
            "attested_on": "2027-10-04",
        },
    }
    c.ok(c.api.post("/officers/u-officer/originator-profile", revised_profile, COMP), "record a later profile")
    c.ok(
        c.api.post(
            f"/applications/{app}/assignment",
            {"assigned_officer_user_id": "u-officer2", "change_reason": "Fictional later reassignment"},
            OFFICER,
        ),
        "record a later assigned officer",
    )
    retained = c.ok(c.api.get("/reports/hmda/2027Q4", COMP), "read locked Q4 again")
    c.expect(
        next(item for item in retained["rows"] if item["credit_request_id"] == request) == saved,
        "later officer and profile changes do not rewrite the locked row",
        retained,
    )
    after_file = c.ok(c.api.get("/reports/hmda-file/2027?draft=true", COMP), "read the annual file again")
    after_lines = [line.split("|") for line in after_file["content"].splitlines()]
    target = [line for line in after_lines if len(line) == 110 and line[2] == saved["uli"]]
    c.expect(target == matches, "the serialized locked record remains unchanged", target)
