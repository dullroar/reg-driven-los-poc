"""The test cases of the system test. Each case has an ID from test-cases/README.md.

Run me when: I add or change a system test case.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from flows import (
    assign_originating_office,
    build_business,
    build_consumer_home,
    child,
    clear_closing_gate,
    determinations,
    fund_and_book,
    outcomes,
    purchase_disclosure_persona,
    record,
    record_atr_review,
    record_purchase_disclosure_evidence,
    record_respa_counseling_provision,
    record_respa_home_evidence,
    set_clock,
)
from harness import (
    ADMIN,
    APPR1,
    APPR2,
    APPRAISER,
    APPRAISER_PARTY,
    CLOSER,
    COMP,
    CSR,
    EXAM,
    OFFICER,
    OFFICER2,
    UW1,
    UW2,
    Case,
)

import data as d

CASES: list[tuple[str, str, object]] = []
SHARED: dict = {}  # IDs that a later case reads from an earlier one (HP-05 reads HP-01)


def case(case_id: str, title: str):
    def register(fn):
        CASES.append((case_id, title, fn))
        return fn

    return register


def record_ybs_scope(
    c: Case, request: str, authority: str, loan_type: str, treatment: str, document: str, *, year=2027
):
    basis = {
        "filing_year": year,
        "lending_title": "title_i",
        "loan_type": loan_type,
        "record_type": "loan",
        "filing_treatment": treatment,
        "supporting_document": document,
    }
    record(
        c,
        "credit_request",
        request,
        {"fca_lending_authority": authority, "ybs_reporting_basis": json.dumps(basis)},
        source="document",
    )


def record_activity_for_offer(c: Case, request: str, source: str, *, effective_date="2027-03-01"):
    """Record the dated fictional farm activity evidence for this offer."""
    return c.ok(
        c.api.post(
            f"/credit-requests/{request}/classifications",
            {
                "classifications": {
                    "business_activity_class": {
                        "code": "farm_operation",
                        "source": source,
                        "effective_date": effective_date,
                    }
                }
            },
            OFFICER,
        ),
        "record the supported farm activity",
    )


@case("HP-01", "Consumer rural home purchase, two applicants, from application to booked loan")
def hp01(
    c: Case,
    checkpoint=None,
    *,
    record_credit_action=None,
    send_estimate=None,
    configure_persona=None,
    appraisal_document=None,
    before_complete=None,
):
    p = purchase_disclosure_persona(d.LINDQVIST, sale_price="355000.00")
    if configure_persona is not None:
        configure_persona(p)
    set_clock(c, "2027-03-01")  # a Monday
    ids = build_consumer_home(c, p, include_repayment_source=False, appraisal_document=appraisal_document)
    if checkpoint:
        checkpoint("after_build", c, ids, p)
    app, request = ids["app"], ids["request"]
    assign_originating_office(c, app)
    record_ybs_scope(c, request, "rural_home_613_3030", "rural_home", "excluded", "HP-01 rural home record")
    evaluation = determinations(c, app).get("AR-13", {})
    c.expect(
        evaluation.get("outcome") == "appraisal_licensed_or_certified",
        "the 285,000 consumer loan has its evaluation type without a repayment source",
        evaluation,
    )
    evaluation_detail = c.ok(
        c.api.get(f"/determinations/{evaluation['determination_id']}", OFFICER), "read the evaluation details"
    )
    c.expect(
        evaluation_detail["details"]["income_capacity_documentation_required"] is None,
        "the separate property income documentation question remains undecided",
        evaluation_detail["details"],
    )
    child(
        c,
        "credit_request",
        request,
        "repayment_source",
        {
            "rank": "1",
            "description": "Wage income",
            "depends_on_collateral_sale": "N",
            "depends_on_real_estate_rental": "N",
            "depends_on_future_income_of_property": "N",
        },
        user=OFFICER,
    )
    overview = c.ok(c.api.get(f"/applications/{app}", OFFICER), "read the application date")
    application_day = datetime.fromisoformat(overview["received_at"]).astimezone(ZoneInfo("America/Chicago")).date()
    record(
        c,
        "application",
        app,
        {
            "joint_intent_evidence": json.dumps(
                {
                    "method": "signed_joint_application_form",
                    "date": application_day.isoformat(),
                    "applicant_party_ids": ids["parties"],
                    "reference": "HP-01 signed joint application",
                }
            )
        },
        source="document",
    )
    SHARED["hp01_request"] = request
    for party, values in zip(ids["parties"], p["monitoring"], strict=True):
        values = {k: (json.dumps(v) if isinstance(v, dict) else v) for k, v in values.items()}
        c.ok(
            c.api.post(f"/applications/{app}/monitoring", {"party_id": party, "values": values}, OFFICER),
            "record the monitoring information the applicant gave",
        )
    c.expect(ids["pricing"]["apr"] == "6.375", "the APR with no finance charge is the note rate", ids["pricing"])

    found = outcomes(c, app)
    c.note(f"Determinations after the six TRID elements: {found}")
    c.expect(found.get("AR-01") == "consumer", "AR-01 says consumer purpose", found.get("AR-01"))
    c.expect(found.get("AR-03") == "covered", "AR-03 says Regulation Z covers the loan", found.get("AR-03"))
    c.expect(found.get("AR-05") not in ("hpml",), "AR-05 records no HPML finding at pricing", found.get("AR-05"))
    c.expect(
        found.get("AR-12") not in ("out_of_territory",),
        "AR-12 says Story County is in the territory",
        found.get("AR-12"),
    )

    deadlines = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the deadlines")
    le = [row for row in deadlines["legal"] if row["deadline_rule_id"] == "DL-01"]
    c.expect(bool(le) and le[0]["due_at"] == "2027-03-04", "DL-01 (Loan Estimate) is due Thu 2027-03-04", le)

    notice = {"recipient_party_id": ids["primary"], "method": "in_person"}
    c.ok(c.api.post(f"/valuations/{ids['valuation']}/rely-on", {}, UW1), "rely on the appraisal")
    c.ok(
        c.api.post(f"/applications/{app}/notices/N-03/send", {**notice, "valuation_id": ids["valuation"]}, OFFICER),
        "send the appraisal copy N-03",
    )
    if checkpoint:
        checkpoint("before_estimate", c, ids, p)
    record_purchase_disclosure_evidence(c, ids, p)
    if send_estimate is None:
        le_sent = c.ok(
            c.api.post(f"/applications/{app}/notices/N-08-LE/send", notice, OFFICER), "send the Loan Estimate"
        )
    else:
        le_sent = send_estimate(c, ids)
    c.expect(len(le_sent["communication_ids"]) >= 1, "the Loan Estimate is stored as a communication", le_sent)
    c.ok(
        c.api.post(
            f"/communications/{le_sent['communication_ids'][0]}/receipt",
            {"received_on": "2027-03-01", "receipt_note": "Signed at the Ames office."},
            OFFICER,
        ),
        "record the receipt of the Loan Estimate",
    )
    c.ok(
        c.api.post(
            f"/applications/{app}/conditions",
            {
                "condition": "settlement_provider_list_sent",
                "provider_list": {
                    "credit_request_id": ids["request"],
                    "providers": [
                        {"service": "Title search", "name": "Example Settlement Services", "contact": "555-0100"}
                    ],
                    "consumer_may_choose_other": True,
                    "act": "delivered",
                    "delivered_on": "2027-03-01",
                    "received_on": "2027-03-01",
                    "receipt_evidence": "Signed at delivery.",
                },
            },
            OFFICER,
        ),
        "give the written list of settlement service providers",
    )
    provider_list = deadline(c, app, "DL-03")
    c.expect(
        provider_list is not None and provider_list["status"] == "met", "DL-03 (provider list) is met", provider_list
    )
    c.ok(
        c.api.post(
            f"/applications/{app}/intent-to-proceed", {"method": "in_person", "who": "Marcus J. Lindqvist"}, OFFICER
        ),
        "record the intent to proceed",
    )
    if before_complete:
        before_complete(c, ids, p)
    c.ok(c.api.post(f"/applications/{app}/complete", {}, OFFICER), "mark the application complete")
    c.ok(
        c.api.post(
            f"/applications/{app}/conditions",
            {"condition": "lending_limit_checked", "note": "Total exposure 285,000; limit not near."},
            OFFICER,
        ),
        "record the lending limit check",
    )
    record_atr_review(c, app, request, ids["parties"], p["terms"], p["request"]["term_months"])
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03", OFFICER), "check gate G-03")
    c.need(gate["passed"], "gate G-03 (decision) passes", gate)
    c.ok(
        c.api.post(
            f"/applications/{app}/underwriting/standards",
            {
                "standards": [
                    {"standard": "ltv", "measured": "80.06", "threshold": "85", "met": True},
                    {"standard": "dti", "measured": "31.4", "threshold": "43", "met": True},
                ]
            },
            UW1,
        ),
        "record the underwriting standards",
    )
    if record_credit_action is None:
        decided = c.ok(
            c.api.post(
                f"/applications/{app}/decision",
                {"decision": "approve", "risk_rating": 3, "approved_terms": {request: p["terms"]}},
                APPR1,
            ),
            "approve the credit",
        )
        c.expect(decided["status"] == "approved", "the status is approved", decided)
        n01 = c.api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "in_person"}, OFFICER)
        if n01.status != 200:
            c.note(f"The notice of action N-01 for an approval was refused: HTTP {n01.status} {n01.error}")
        c.ok(c.api.post(f"/applications/{app}/commitment/accept", {}, OFFICER), "the applicants accept the commitment")
    else:
        record_credit_action(c, ids, p)
    c.ok(
        c.api.post(f"/credit-requests/{request}/executed-terms", {"terms": p["terms"]}, CLOSER),
        "record the executed terms",
    )
    if checkpoint:
        checkpoint("before_cd", c, ids, p)
    cd = c.ok(c.api.post(f"/applications/{app}/notices/N-08-CD/send", notice, OFFICER), "send the Closing Disclosure")
    c.ok(
        c.api.post(
            f"/communications/{cd['communication_ids'][0]}/receipt",
            {"received_on": "2027-03-01", "receipt_note": "Hand-delivered."},
            OFFICER,
        ),
        "record the receipt of the Closing Disclosure",
    )
    if checkpoint and checkpoint("after_cd", c, ids, p):
        return
    record_respa_home_evidence(c, ids)
    record_respa_counseling_provision(c, ids)
    seen = clear_closing_gate(c, app, ids, notice)
    c.note(f"G-05 blockers cleared, in order: {seen}")
    if checkpoint:
        checkpoint("before_closing", c, ids, p)
    loan = fund_and_book(c, app, ids, p)
    if checkpoint:
        checkpoint("after_closing", c, ids, p)
    snap = c.ok(c.api.get(f"/loans/{loan}/snapshot", OFFICER), "read the origination snapshot")
    c.expect(
        snap["content"]["terms"][request]["booked"]["rate"] == "6.375",
        "the snapshot holds the booked rate",
        snap["content"]["terms"],
    )
    events = [
        e["event_type"]
        for e in reversed(c.ok(c.api.get(f"/applications/{app}/events", OFFICER), "read events")["items"])
    ]
    for wanted in ["EV-01", "EV-03", "EV-05", "EV-06", "EV-04", "EV-10", "EV-14", "EV-16", "EV-17", "EV-18"]:
        c.expect(wanted in events, f"the event log holds {wanted}", events)


@case("HP-02", "Agricultural operating loan to a family LLC, with owner guarantors, to booked loan")
def hp02(c: Case, checkpoint=None, *, fixture_day="2027-03-01"):
    p = {**d.HARTWIG, "expected_closing_date": fixture_day} if fixture_day != "2027-03-01" else d.HARTWIG
    set_clock(c, fixture_day)
    ids = build_business(c, p, tax_year=int(fixture_day[:4]) - 1)
    app, request = ids["app"], ids["request"]
    if checkpoint:
        checkpoint(c, ids, p)
    assign_originating_office(c, app)
    record_activity_for_offer(c, request, "HP02 fictional farm operating plan", effective_date=fixture_day)
    record_ybs_scope(
        c,
        request,
        "producer",
        "production_intermediate_term",
        "included",
        "HP-02 producer loan record",
        year=int(fixture_day[:4]),
    )
    for owner in ids["owners"]:
        record(c, "party", owner, {"produces_agricultural_products": "Y"}, source="applicant_stated")
    found = outcomes(c, app)
    c.note(f"Determinations: {found}")
    c.expect(found.get("AR-01") == "agricultural", "AR-01 says agricultural purpose", found.get("AR-01"))
    c.expect(
        found.get("AR-03") == "exempt_business_or_agricultural_purpose",
        "AR-03 says Regulation Z does not apply",
        found.get("AR-03"),
    )
    c.expect(found.get("AR-09") == "required", "AR-09 says the EIR disclosure is required", found.get("AR-09"))
    c.expect(found.get("AR-10") == "farmer_rancher_aquatic", "AR-10 says eligible as a farmer", found.get("AR-10"))
    c.expect(found.get("AR-15") == "within_limit", "AR-15 says within the lending limit", found.get("AR-15"))
    ybs_id = determinations(c, app)["AR-14"]["determination_id"]
    ybs = c.ok(c.api.get(f"/determinations/{ybs_id}", OFFICER), "read the AR-14 determination")
    c.expect(
        ybs["details"].get("qualifying_party_ids") == sorted(ids["owners"]),
        "AR-14 reads both owners of the LLC",
        ybs["details"],
    )
    deadlines = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the deadlines")
    rules = [r["deadline_rule_id"] for r in deadlines["legal"]]
    c.expect("DL-01" not in rules, "no Loan Estimate deadline (DL-01) exists", rules)
    tasks = c.ok(c.api.get(f"/applications/{app}/tasks", OFFICER), "list tasks")
    c.note(f"Tasks: {[t.get('title') or t for t in tasks.get('items', [])][:12]}")
    le = c.api.post(
        f"/applications/{app}/notices/N-08-LE/send",
        {"recipient_party_id": ids["primary"], "method": "us_mail"},
        OFFICER,
    )
    c.expect(le.status != 200, "a Loan Estimate can not be sent for an exempt loan", le.body)
    book_agricultural_offer(c, ids, p)


def book_agricultural_offer(c: Case, ids, p):
    """Complete the ordinary approval, closing and booking of an agricultural offer."""
    app, request = ids["app"], ids["request"]
    c.ok(c.api.post(f"/applications/{app}/complete", {}, OFFICER), "mark the application complete")
    c.ok(
        c.api.post(
            f"/applications/{app}/conditions",
            {"condition": "lending_limit_checked", "note": "Total 1,037,000 with this loan."},
            OFFICER,
        ),
        "record the lending limit check",
    )
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03", OFFICER), "check gate G-03")
    c.need(gate["passed"], "gate G-03 (decision) passes", gate)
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
        "record the underwriting standards",
    )
    c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {"decision": "approve", "risk_rating": 2, "approved_terms": {request: p["terms"]}},
            APPR1,
        ),
        "approve the credit",
    )
    c.ok(c.api.post(f"/applications/{app}/commitment/accept", {}, OFFICER), "the borrower accepts the commitment")
    c.ok(
        c.api.post(f"/credit-requests/{request}/executed-terms", {"terms": p["terms"]}, CLOSER),
        "record the executed terms",
    )
    closing = c.ok(c.api.get(f"/applications/{app}/closing", OFFICER), "read the closing gate")
    codes = [b["code"] for b in closing["blockers"]]
    c.note(f"G-05 blockers before the disclosures: {codes}")
    c.expect(
        any("DL-24" in code or "N-04" in code for code in codes), "G-05 needs the EIR disclosure N-04 (DL-24)", codes
    )
    notice = {"recipient_party_id": ids["primary"], "method": "in_person"}
    c.ok(c.api.post(f"/applications/{app}/notices/N-04/send", notice, OFFICER), "send the EIR disclosure N-04")
    seen = clear_closing_gate(c, app, ids, notice)
    c.note(f"G-05 blockers cleared after N-04: {seen}")
    fund_and_book(c, app, ids, p)


# =========================================================================================================
# Shared steps for the cases below
# =========================================================================================================


def deadline(c: Case, app, rule):
    rows = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the deadlines")["legal"]
    found = [r for r in rows if r["deadline_rule_id"] == rule]
    return found[0] if found else None


def to_underwriting(c: Case, app):
    c.ok(c.api.post(f"/applications/{app}/complete", {}, OFFICER), "mark the application complete")
    c.ok(
        c.api.post(
            f"/applications/{app}/conditions", {"condition": "lending_limit_checked", "note": "Checked."}, OFFICER
        ),
        "record the lending limit check",
    )


def deny(c: Case, app, reasons=("repayment_capacity", "collateral_value"), *, narrative=None):
    c.ok(
        c.api.post(
            f"/applications/{app}/underwriting/standards",
            {
                "standards": [
                    {"standard": "debt_service_coverage", "measured": "0.94", "threshold": "1.25", "met": False}
                ]
            },
            UW1,
        ),
        "record the standards (coverage not met)",
    )
    body = {"decision": "deny", "risk_rating": 5, "reasons": list(reasons)}
    if narrative is not None:
        body["credit_narrative"] = narrative
    first = c.api.post(f"/applications/{app}/decision", body, APPR1)
    c.need(
        first.status == 200,
        "a denial for an unmet standard needs no exception (spec 7.3, G-03 for a denial)",
        first.body,
    )
    return first.body


# =========================================================================================================
# More happy paths
# =========================================================================================================
@case("HP-03", "Farm real estate purchase with the farmhouse: appraisal copy rule, no monitoring request (AT-07)")
def hp03(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_business(c, d.VANDER_PLOEG)
    app = ids["app"]
    record(c, "credit_request", ids["request"], {"transaction_value": "250000.00"})
    found = outcomes(c, app)
    c.note(f"Determinations: {found}")
    c.expect(found.get("AR-02") == "dwelling", "AR-02: the farmhouse is a dwelling", found.get("AR-02"))
    c.expect(found.get("AR-07") == "applies", "AR-07: the appraisal-copy rule applies", found.get("AR-07"))
    c.expect(
        found.get("AR-03") == "exempt_business_or_agricultural_purpose",
        "AR-03: Regulation Z does not apply",
        found.get("AR-03"),
    )
    n03 = deadline(c, app, "DL-13")
    c.expect(
        n03 is not None and n03["due_at"] == "2027-03-04",
        "N-03 notice (DL-13) is due on the third business day, Thu 2027-03-04",
        n03,
    )
    mi = c.ok(
        c.api.get(f"/applications/{app}/monitoring/request", OFFICER), "ask whether to request monitoring information"
    )
    c.expect(
        mi.get("requested") is False, "monitoring information is not requested (not a principal-dwelling purchase)", mi
    )


@case("HP-04", "Denied operating loan: adverse action notice controls and a timely credit review (AT-16, AT-17)")
def hp04(c: Case):
    set_clock(c, "2027-03-22")
    ids = build_business(c, d.REINHOLT)
    app = ids["app"]
    outcomes(c, app)
    to_underwriting(c, app)
    set_clock(c, "2027-04-01")
    decided = deny(c, app)
    c.expect(decided.get("status") == "denied", "the status is denied", decided)
    got = c.ok(c.api.get(f"/applications/{app}/decision", OFFICER), "read the decision")
    c.expect(
        [r["code"] for r in got["reasons"]] == ["repayment_capacity", "collateral_value"],
        "the reasons are kept in rank order",
        got["reasons"],
    )
    blocked = c.api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "us_mail"}, OFFICER)
    c.expect(
        blocked.status in (403, 409), "N-01 is refused before a second user confirms the reasons (G-04)", blocked.body
    )
    self_confirm = c.api.post(f"/decisions/{decided['decision_id']}/confirm-reasons", {}, APPR1)
    c.refused(self_confirm, "the approver who denied can not confirm the reasons", 403, "control")
    c.ok(
        c.api.post(f"/decisions/{decided['decision_id']}/confirm-reasons", {}, UW2),
        "a second user confirms the reasons",
    )
    sent = c.api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "us_mail"}, OFFICER)
    c.note(f"N-01 after confirmation: HTTP {sent.status} {sent.error or ''}")
    c.ok(
        c.api.post(f"/applications/{app}/decision/notice-receipt", {"received_on": "2027-04-05"}, OFFICER),
        "record receipt of the notice on 2027-04-05",
    )
    set_clock(c, "2027-05-05")
    asked = c.ok(
        c.api.post(f"/applications/{app}/review", {"received_on": "2027-05-05"}, OFFICER),
        "the written review request arrives 2027-05-05",
    )
    c.expect(asked.get("timely") is True, "a request on day 30 is timely", asked)
    c.expect(asked.get("status") == "under_review", "the status is under_review", asked)
    early = c.api.post(f"/applications/{app}/review/committee", {"meeting_date": "2027-05-10"}, COMP)
    c.refused(early, "a meeting with less than the notice period is refused (DL-20)", 403, "control")
    c.ok(
        c.api.post(f"/applications/{app}/review/committee", {"meeting_date": "2027-06-01"}, COMP),
        "schedule the committee for 2027-06-01",
    )
    rows = {
        r["deadline_rule_id"]: r
        for r in c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read deadlines")["legal"]
    }
    c.note(f"Review deadlines: { {k: v['due_at'] for k, v in rows.items() if v['status'] == 'open'} }")
    dues = {v["due_at"] for v in rows.values()}
    c.expect("2027-05-17" in dues, "the meeting notice is due by 2027-05-17 (AT-17)", rows.keys())
    c.expect("2027-07-01" in dues, "the committee decision is due by 2027-07-01 (AT-17)", rows.keys())


@case("HP-05", "HMDA register: compliance builds and locks 2027Q1 and finds the booked HP-01 loan (AT-19)")
def hp05(c: Case):
    reg = c.api.get("/reports/hmda/2027Q1", OFFICER)
    c.refused(reg, "a loan officer can not read the register", 403, "role")
    built = c.ok(c.api.post("/reports/hmda/2027Q1/build", {}, COMP), "build the 2027Q1 register")
    rows = c.ok(c.api.get("/reports/hmda/2027Q1", COMP), "read the 2027Q1 register")
    text = str(rows)
    c.note(f"Build answer: {str(built)[:300]}")
    c.expect("285000" in text, "the register holds the Lindqvist loan of 285,000 (HP-01)", text[:600])
    c.expect("425000" not in text, "the register leaves out the agricultural LLC loan (HP-02)", text[:600])
    lock = c.api.post("/reports/hmda/2027Q1/lock", {}, COMP)
    own = SHARED.get("hp01_request", "?")
    c.expect(own not in str(lock.body), "the HP-01 row is valid: no lock blocker names it", lock.body)
    seed = c.ok(c.api.get("/applications/s09-app-1", OFFICER), "read the seeded application")
    seed_number = seed["application_number"] or "s09-app-1"
    blockers = lock.error.get("blockers", [])
    c.need(
        lock.status == 409
        and any(
            item["code"] == "AR-08_MISSING"
            and "s09-cr-1" in item["text"]
            and seed_number in item["text"]
            and "Run determinations for this application." in item["text"]
            for item in blockers
        ),
        "the seeded final action waits for its missing AR-08 determination",
        lock.body,
    )
    c.expect(outcomes(c, "s09-app-1").get("AR-08") == "reportable", "AR-08 finds the seeded loan reportable")
    c.note("The seed's applicant monitoring response below is simulated for this system test.")
    c.ok(
        c.api.post(
            "/applications/s09-app-1/monitoring",
            {
                "party_id": "s09-party-1",
                "values": {
                    "sex": "female",
                    "collection_context": json.dumps({"channel": "in_person", "present": True}),
                },
            },
            OFFICER,
        ),
        "record the simulated monitoring response",
    )
    c.ok(c.api.post("/reports/hmda/2027Q1/build", {}, COMP), "rebuild with the seeded final action")
    rebuilt = c.ok(c.api.get("/reports/hmda/2027Q1", COMP), "read the rebuilt quarter")
    request_ids = {row["credit_request_id"] for row in rebuilt["rows"]}
    c.expect({own, "s09-cr-1"} <= request_ids, "the booked loan and seeded denial are on the register", request_ids)
    c.expect(not rebuilt["problems"], "the rebuilt rows have no register problems", rebuilt["problems"])
    c.ok(c.api.post("/reports/hmda/2027Q1/lock", {}, COMP), "lock the completed quarter")
    again = c.api.post("/reports/hmda/2027Q1/build", {}, COMP)
    c.expect(again.status != 200, "a locked quarter can not be built again", again.body)


# =========================================================================================================
# Edge cases: boundaries
# =========================================================================================================
@case("EC-01", "Rural home eligibility at the population line: 2,500 eligible, 2,501 not (AR-10)")
def ec01(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.HALVORSON)
    app = ids["app"]
    for population, wanted in (("2500", "rural_home"), ("2501", "ineligible"), ("1639", "rural_home")):
        record(
            c,
            "collateral",
            ids["collateral"],
            {"population_of_place": population},
            source="third_party",
            reason="Census figure checked",
        )
        got = outcomes(c, app).get("AR-10")
        c.expect(got == wanted, f"population {population} gives AR-10 {wanted}", got)


@case("EC-02", "HPML at the line: APOR 6.550, APR 8.050 is HPML, 8.049 is not (AT-08)")
def ec02(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.CASTANEDA)
    app, request = ids["app"], ids["request"]
    c.expect(ids["pricing"].get("apor") == "6.550", "the APOR for 2027-03-01, 30-year fixed, is 6.550", ids["pricing"])
    pending = determinations(c, app).get("AR-05", {})
    detail = c.ok(c.api.get(f"/determinations/{pending['determination_id']}", OFFICER), "read HPML details")
    c.expect(pending.get("outcome") == "hpml", "APR 8.050 gives HPML before seller facts", pending)
    c.expect(
        detail["details"].get("second_appraisal_status") == "pending"
        and detail["details"].get("second_appraisal_required") is None,
        "the second appraisal is pending",
        detail["details"],
    )
    marks = c.ok(c.api.get(f"/applications/{app}/regimes", COMP), "read HPML compliance")
    hpml = next(item for item in marks["regimes"] if item["regime_id"] == "hpml")
    c.expect(
        hpml["mark"] == "attention"
        and any(
            reason["rule"] == "AR-05" and "second appraisal" in reason["text"].lower() for reason in hpml["reasons"]
        ),
        "HPML attention names the pending second appraisal",
        hpml,
    )
    record(
        c,
        "collateral",
        ids["collateral"],
        {
            "seller_acquisition_date": "2014-05-30",
            "seller_acquisition_price": "121500.00",
            "contract_date": "2027-02-12",
            "contract_price": "220000.00",
        },
        source="document",
    )
    unsupported = determinations(c, app).get("AR-05", {})
    detail = c.ok(
        c.api.get(f"/determinations/{unsupported['determination_id']}", OFFICER), "read unreviewed HPML details"
    )
    c.expect(
        detail["details"].get("second_appraisal_status") == "pending",
        "seller facts remain pending without written evidence and review",
        detail["details"],
    )
    documents = []
    for source in ("Fictional prior sale record", "Fictional purchase contract"):
        document = c.ok(
            c.api.post("/documents", {"document_type": "other", "source": source, "application_id": app}, OFFICER),
            f"record {source.lower()}",
        )
        documents.append(document["document_id"])
    c.ok(
        c.api.post(
            f"/credit-requests/{request}/hpml-prior-sale-review",
            {
                "evidence": {
                    "collateral_id": ids["collateral"],
                    "sale_document_id": documents[0],
                    "contract_document_id": documents[1],
                    "rationale": "Reviewed the fictional prior sale record and purchase contract.",
                    "written_sources_reviewed": True,
                    "conflicting_information": False,
                    "sale_price_is_actual": True,
                }
            },
            UW1,
        ),
        "review the prior sale and contract evidence",
    )
    resolved = determinations(c, app).get("AR-05", {})
    detail = c.ok(c.api.get(f"/determinations/{resolved['determination_id']}", OFFICER), "read resolved HPML details")
    c.expect(resolved.get("outcome") == "hpml", "APR 8.050 gives HPML", resolved)
    c.expect(
        detail["details"].get("second_appraisal_status") == "not_required",
        "seller facts resolve the second appraisal",
        detail["details"],
    )
    priced = c.ok(
        c.api.post(
            f"/credit-requests/{request}/pricing",
            {
                "terms": {
                    "note_rate": "8.049",
                    "rate_type": "fixed",
                    "accrual_basis": "actual_365",
                    "rate_set_date": "2027-03-01",
                },
                "change_reason": "Rate lowered by 0.001 after relock.",
            },
            OFFICER,
        ),
        "reprice at 8.049",
    )
    c.expect(priced.get("apr") == "8.049", "the APR is 8.049", priced)
    got = outcomes(c, app).get("AR-05")
    c.expect(got == "not_hpml", "APR 8.049 gives not HPML", got)
    float_rate = c.api.post(
        f"/credit-requests/{request}/pricing",
        {
            "terms": {
                "note_rate": 8.05,
                "rate_type": "fixed",
                "accrual_basis": "actual_365",
                "rate_set_date": "2027-03-01",
            }
        },
        OFFICER,
    )
    c.refused(float_rate, "a rate sent as a JSON number with a fraction is refused", 400, "bad_request")


@case("EC-03", "Young farmer on the 36th birthday: young the day before, not young on the day (AT-10)")
def ec03(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_business(c, {**d.BRANDT, "expected_closing_date": "2027-06-14"})
    app = ids["app"]
    record_ybs_scope(c, ids["request"], "producer", "production_intermediate_term", "included", "EC-03 producer loan")
    first = determinations(c, app).get("AR-14", {})
    c.expect(first.get("outcome") == "ybs", "closing 2027-06-14 (age 35): YBS", first.get("outcome"))
    record(c, "credit_request", ids["request"], {"expected_closing_date": "2027-06-15"}, reason="Closing moved one day")
    second = determinations(c, app).get("AR-14", {})
    c.expect(second.get("outcome") == "not_ybs", "closing 2027-06-15 (age 36): not YBS", second.get("outcome"))
    c.note(f"AR-14 details on 2027-06-15: {second.get('rationale')}")


@case("EC-04", "Lending limit: 27.5M exposure plus 3.0M is blocked, plus 2.5M passes (AT-12)")
def ec04(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_business(c, d.TWIN_RIVERS)
    app = ids["app"]
    assign_originating_office(c, app)
    record_activity_for_offer(c, ids["request"], "EC04 fictional farm operating plan")
    c.expect(
        outcomes(c, app).get("AR-15") == "over_limit",
        "3,000,000 more gives 30,500,000: over the 30,000,000 limit",
        None,
    )
    c.ok(c.api.post(f"/applications/{app}/complete", {}, OFFICER), "mark the application complete")
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03", OFFICER), "check gate G-03")
    c.expect(
        not gate["passed"]
        and any("AR-15" in (b.get("spec_id") or "") or "AR15" in b["code"] for b in gate["blockers"]),
        "G-03 blocks the decision on AR-15",
        gate,
    )
    record(
        c, "credit_request", ids["request"], {"requested_amount": "2500000.00"}, reason="Borrower reduced the request"
    )
    record(
        c,
        "purpose_allocation",
        ids["overview"]["credit_requests"][0]["purposes"][0]["purpose_allocation_id"],
        {"amount": "2500000.00"},
        reason="Borrower reduced the request",
    )
    c.expect(outcomes(c, app).get("AR-15") == "within_limit", "2,500,000 gives 30,000,000: at the limit, passes", None)
    big = c.api.post(
        f"/applications/{app}/decision",
        {
            "decision": "approve",
            "risk_rating": 2,
            "approved_terms": {ids["request"]: {**d.TWIN_RIVERS["terms"], "amount": "2500000.00"}},
        },
        UW1,
    )
    c.refused(big, "an underwriter (authority 1,000,000) can not approve 2,500,000", 403)


@case(
    "EC-05",
    "Valuation type for a cash-rented farm at 250,000.00 / .01 / 1,000,000.01, and the business-loan exemption (AT-14)",
)
def ec05(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_business(c, d.ECKHOFF)
    app, request = ids["app"], ids["request"]
    record(
        c,
        "credit_request",
        request,
        {
            "fca_business_loan_evidence": json.dumps(
                {"category": "farming_individual", "reference": "EC-05 farming loan record"}
            )
        },
        source="document",
    )
    record(
        c,
        "collateral_link",
        ids["link"],
        {"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent"},
        source="document",
    )
    record(
        c,
        "repayment_source",
        ids["repayment_source"],
        {"depends_on_real_estate_sale": "N", "depends_on_cash_rental_of_real_estate": "Y"},
        source="document",
    )
    for value, wanted in (
        ("250000.00", "valuation"),
        ("250000.01", "appraisal_licensed_or_certified"),
        ("1000000.00", "appraisal_licensed_or_certified"),
        ("1000000.01", "appraisal_certified"),
    ):
        record(c, "credit_request", request, {"transaction_value": value}, reason="Purchase agreement amended")
        got = outcomes(c, app).get("AR-13")
        c.expect(got == wanted, f"transaction value {value} gives {wanted}", got)
    other = build_business(c, {**d.VANDER_PLOEG, "transaction_value": "600000.00"})
    record(
        c,
        "credit_request",
        other["request"],
        {
            "fca_business_loan_evidence": json.dumps(
                {"category": "farming_individual", "reference": "EC-05 farm operation record"}
            )
        },
        source="document",
    )
    record(
        c,
        "collateral_link",
        other["link"],
        {"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent"},
        source="document",
    )
    record(
        c,
        "repayment_source",
        other["repayment_source"],
        {"depends_on_real_estate_sale": "N", "depends_on_cash_rental_of_real_estate": "N"},
        source="document",
    )
    got = determinations(c, other["app"]).get("AR-13", {})
    c.expect(
        got.get("outcome") == "valuation",
        "600,000 farm purchase repaid from crop income (not rent): exempt, a valuation is enough",
        got.get("rationale"),
    )


@case("EC-06", "Credit review request on day 31 is out of time: logged, no committee (AT-16)")
def ec06(c: Case):
    set_clock(c, "2027-03-22")
    ids = build_business(c, d.PETERSEN)
    app = ids["app"]
    outcomes(c, app)
    to_underwriting(c, app)
    set_clock(c, "2027-04-01")
    decided = deny(c, app, ("credit_history",))
    c.ok(
        c.api.post(f"/decisions/{decided['decision_id']}/confirm-reasons", {}, UW2),
        "a second user confirms the reasons",
    )
    c.ok(c.api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "us_mail"}, OFFICER), "send N-01 by mail")
    c.ok(
        c.api.post(f"/applications/{app}/decision/notice-receipt", {"received_on": "2027-04-05"}, OFFICER),
        "record receipt 2027-04-05",
    )
    set_clock(c, "2027-05-06")
    late = c.ok(
        c.api.post(f"/applications/{app}/review", {"received_on": "2027-05-06"}, OFFICER),
        "a request arrives 2027-05-06",
    )
    c.expect(late.get("timely") is False, "the request is not timely", late)
    c.expect(late.get("status") == "denied", "the status stays denied", late)
    tasks = c.ok(c.api.get(f"/applications/{app}/tasks", OFFICER), "list tasks").get("items", [])
    c.expect(not any("committee" in str(t).lower() for t in tasks), "no committee task exists", tasks)
    events = [e["event_type"] for e in c.ok(c.api.get(f"/applications/{app}/events", OFFICER), "events")["items"]]
    c.note(f"Events after the late request: {events[:6]}")


@case("EC-14", "Deadlines around Independence Day 2027 (Sun 07-04, observed Mon 07-05) on both calendars")
def ec14(c: Case):
    set_clock(c, "2027-07-01")  # a Thursday
    p = purchase_disclosure_persona(d.KIM_DELGADO, sale_price="244000.00", first_payment="2027-09-01")
    ids = build_consumer_home(c, p)
    app = ids["app"]
    le = deadline(c, app, "DL-01")
    c.expect(
        le is not None and le["due_at"] == "2027-07-07",
        "DL-01 counts BD-G and skips the observed holiday: due Wed 2027-07-07",
        le,
    )
    notice = {"recipient_party_id": ids["primary"], "method": "us_mail"}
    record_purchase_disclosure_evidence(c, ids, p)
    c.ok(
        c.api.post(f"/applications/{app}/notices/N-08-LE/send", notice, OFFICER), "mail the Loan Estimate on 2027-07-01"
    )
    dl = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the deadlines")
    c.note(f"Earliest consummation after mailing: {dl['earliest_consummation']}")
    c.expect(
        dl["earliest_consummation"]["date"] == "2027-07-09",
        "DL-02 counts BD-P (Saturday and observed Monday count): earliest Fri 2027-07-09",
        dl["earliest_consummation"],
    )
    text = str(dl)
    c.expect("2027-07-05" in text, "presumed receipt of the mailed LE is Mon 2027-07-05 (3 BD-P)", text[:900])


# =========================================================================================================
# Edge cases: gates, roles and controls
# =========================================================================================================
@case("EC-07", "Fees before the Loan Estimate: appraisal fee blocked by G-01, credit report fee allowed (AT-21)")
def ec07(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.HALVORSON)
    app = ids["app"]
    outcomes(c, app)
    fee = {"credit_request_id": ids["request"], "fee_type": "appraisal", "amount": "525.00"}
    blocked = c.api.post(f"/applications/{app}/fees", fee, OFFICER)
    c.refused(blocked, "the appraisal fee is blocked", 409, "gate_blocked")
    c.expect(
        any("EV-05" in str(b) or "EV-06" in str(b) for b in blocked.error.get("blockers", [])),
        "the blockers name the Loan Estimate receipt or intent to proceed",
        blocked.error,
    )
    ok = c.api.post(f"/applications/{app}/fees", {**fee, "fee_type": "credit_report", "amount": "64.50"}, OFFICER)
    c.expect(ok.status == 200, "a credit report fee is allowed", ok.body)


@case("EC-08", "Monitoring information: hidden from the underwriter, the attempt is logged (AT-22)")
def ec08(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.HALVORSON)
    app, party = ids["app"], ids["primary"]
    c.ok(
        c.api.post(
            f"/applications/{app}/monitoring",
            {"party_id": party, "values": {"sex": "female", "marital_status": "unmarried"}},
            OFFICER,
        ),
        "record monitoring information",
    )
    seen = c.api.get(f"/applications/{app}/monitoring?party_id={party}", UW1)
    c.refused(seen, "the underwriter is refused", 403, "restricted")
    c.expect("unmarried" not in str(seen.body), "the refusal does not leak the values", seen.body)
    overview = c.api.get(f"/applications/{app}", UW1)
    c.expect(
        "unmarried" not in str(overview.body),
        "the application overview does not show the values to the underwriter",
        "",
    )
    log = c.ok(c.api.get(f"/applications/{app}/monitoring/access-log", COMP), "compliance reads the access log")
    rows = log.get("items", log) if isinstance(log, dict) else log
    c.expect(
        any(r.get("user_id") == UW1 and not r.get("allowed") for r in rows),
        "the log holds the refused attempt of the underwriter",
        rows,
    )
    c.refused(c.api.get(f"/applications/{app}/monitoring/access-log", UW1), "the underwriter can not read the log", 403)


@case("EC-09", "Bad input is refused with the documented error, and nothing is half-written")
def ec09(c: Case):
    a = c.api
    c.refused(a.post("/applications", {"channel": "in_person"}), "no X-LOS-User header", 401, "no_user")
    c.refused(a.post("/applications", {"channel": "in_person"}, "u-nobody"), "an unknown user", 401, "no_user")
    c.refused(
        a.post("/applications", {"channel": "in_person"}, UW1),
        "an underwriter can not take an application",
        403,
        "role",
    )
    c.refused(
        a.post("/applications", {"channel": "carrier_pigeon"}, OFFICER), "an unknown channel code", 422, "invalid_fact"
    )
    c.refused(
        a.post("/applications", {"channel": "in_person", "priority": "high"}, OFFICER),
        "an unknown body field",
        400,
        "bad_request",
    )
    c.refused(
        a.request("POST", "/applications", OFFICER, raw=b"{not json"), "a body that is not JSON", 400, "bad_request"
    )
    c.refused(
        a.get("/applications/APP-DOES-NOT-EXIST", OFFICER), "an application that does not exist", 404, "not_found"
    )
    app = c.ok(a.post("/applications", {"channel": "telephone"}, OFFICER), "take a telephone application")[
        "application_id"
    ]
    c.refused(
        a.post(
            f"/applications/{app}/credit-requests", {"facts": {"requested_amount": 150000.5}, "purposes": []}, OFFICER
        ),
        "a money amount as a JSON fraction",
        400,
        "bad_request",
    )
    c.refused(
        a.post(
            f"/applications/{app}/credit-requests",
            {
                "facts": {"requested_amount": "-5000.00", "credit_form": "closed_end", "product_id": "rural_home"},
                "purposes": [],
            },
            OFFICER,
        ),
        "a negative requested amount",
        422,
        "invalid_fact",
    )
    bad_date = a.post(
        f"/applications/{app}/parties",
        {"party": person_with_dob("2027-02-30"), "role": "applicant", "liability": "primary", "signs_note": True},
        OFFICER,
    )
    c.refused(bad_date, "a date of birth of 2027-02-30", 422, "invalid_fact")
    future = a.post(
        f"/applications/{app}/parties",
        {"party": person_with_dob("2031-01-01"), "role": "applicant", "liability": "primary", "signs_note": True},
        OFFICER,
    )
    c.expect(future.status == 422, "a date of birth in the future is refused", future.body)
    overview = c.ok(a.get(f"/applications/{app}", OFFICER), "read the application")
    c.expect(
        len(overview["parties"]) == (1 if future.status == 200 else 0),
        "a refused party is not stored",
        overview["parties"],
    )
    party = c.ok(
        a.post(
            f"/applications/{app}/parties",
            {"party": person_with_dob("1980-05-05"), "role": "applicant", "liability": "primary", "signs_note": True},
            OFFICER,
        ),
        "add a valid party",
    )["party_id"]
    record(c, "party", party, {"owns_agricultural_land": "Unknown"})
    facts = c.ok(a.get(f"/entities/party/{party}/facts", OFFICER), "read the facts")
    c.expect("Unknown" in str(facts), "a Tri value of Unknown is kept as Unknown", facts)


def person_with_dob(dob):
    return d.person("Wesley J. Amundson", "909-12-4471", dob)


@case("EC-10", "Acts out of order are refused by the workflow")
def ec10(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_business(c, d.SCHROEDER)
    app, request = ids["app"], ids["request"]
    c.refused(
        c.api.post(
            f"/applications/{app}/decision",
            {"decision": "approve", "risk_rating": 3, "approved_terms": {request: d.SCHROEDER["terms"]}},
            APPR1,
        ),
        "a decision before the application is complete",
        409,
    )
    c.refused(
        c.api.post(f"/applications/{app}/consummate", {"consummation_date": "2027-03-01"}, CLOSER),
        "consummation before approval",
        409,
    )
    c.refused(
        c.api.post(f"/applications/{app}/commitment/accept", {}, OFFICER),
        "acceptance of a commitment that does not exist",
        409,
        "workflow",
    )
    c.refused(
        c.api.post(f"/applications/{app}/review", {"received_on": "2027-03-01"}, OFFICER),
        "a credit review of an application that is not denied",
        409,
        "workflow",
    )
    w = c.ok(c.api.post(f"/applications/{app}/withdraw", {}, OFFICER), "the applicant withdraws (EC-18)")
    c.expect(w.get("status") == "withdrawn", "the status is withdrawn", w)
    c.refused(
        c.api.post(f"/applications/{app}/complete", {}, OFFICER),
        "a withdrawn application can not be completed",
        409,
        "workflow",
    )
    c.refused(
        c.api.post(f"/applications/{app}/withdraw", {}, OFFICER), "a second withdrawal is refused", 409, "workflow"
    )


@case("EC-11", "Separation of duties: self-approval of overrides and parameters is refused")
def ec11(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.HALVORSON)
    app = ids["app"]
    found = determinations(c, app)
    asked = c.ok(
        c.api.post(
            f"/determinations/{found['AR-14']['determination_id']}/override",
            {"outcome": "not_ybs", "reason": "Non-farmer consumer."},
            APPR1,
        ),
        "an approver asks for an override",
    )
    c.refused(
        c.api.post(f"/overrides/{asked['override_id']}/approve", {}, APPR1),
        "the same approver can not approve it",
        403,
        "control",
    )
    c.refused(
        c.api.post(f"/overrides/{asked['override_id']}/approve", {}, OFFICER), "a loan officer can not approve it", 403
    )
    c.ok(c.api.post(f"/overrides/{asked['override_id']}/approve", {}, APPR2), "a second approver approves it")
    change = c.ok(
        c.api.post(
            "/parameters/institution_name/changes",
            {
                "new_value": "Demonstration Farm Credit, ACA",
                "effective_from": "2027-04-01",
                "source": "System test case EC-11 (fictional)",
            },
            ADMIN,
        ),
        "the administrator proposes a change of institution_name",
    )
    c.refused(
        c.api.post(f"/parameter-changes/{change['change_id']}/approve", {}, ADMIN),
        "the proposer can not approve the change (IC-7)",
        403,
        "control",
    )
    users = c.ok(c.api.get("/users"), "list users")
    admins = [u for u in users.get("items", users) if "administrator" in str(u.get("roles"))]
    c.expect(len(admins) >= 2, "the demonstration data has a second administrator to approve parameter changes", admins)


@case("EC-12", "Territory: an applicant wholly outside the chartered territory (Johnson County)")
def ec12(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_business(c, d.PRAIRIE_HOLLOW)
    app = ids["app"]
    got = outcomes(c, app).get("AR-12")
    c.expect(got == "board_policy_required", "AR-12 says board_policy_required", got)
    c.ok(c.api.post(f"/applications/{app}/complete", {}, OFFICER), "mark the application complete")
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03", OFFICER), "check gate G-03")
    c.expect(
        not gate["passed"] and "AR-12" in str(gate["blockers"]) or "DL-33" in str(gate["blockers"]),
        "G-03 blocks until the board-policy basis is on file",
        gate,
    )
    record(
        c,
        "application",
        app,
        {"territory_board_policy_basis": "Board policy 2026-14, section 3: orchards near the territory line."},
        source="staff_observed",
    )
    got = outcomes(c, app)
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03", OFFICER), "check gate G-03 again")
    c.expect(
        "AR-12" not in str(gate["blockers"]), "with the record on file AR-12 no longer blocks G-03", gate["blockers"]
    )


@case("EC-13", "Flood: home in zone AE, 400,000 loan, designated; G-05 blocked until the policy and N-06 (AT-15)")
def ec13(c: Case):
    p = purchase_disclosure_persona(d.OYEN, sale_price="460000.00")
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, p)
    app, request = ids["app"], ids["request"]
    assign_originating_office(c, app)
    found = determinations(c, app)
    c.expect(
        found.get("AR-16", {}).get("outcome") == "designated_loan",
        "AR-16 says designated loan",
        found.get("AR-16", {}).get("outcome"),
    )
    c.note(f"AR-16 rationale: {found.get('AR-16', {}).get('rationale')}")
    notice = {"recipient_party_id": ids["primary"], "method": "in_person"}
    c.ok(c.api.post(f"/valuations/{ids['valuation']}/rely-on", {}, UW1), "rely on the appraisal")
    record_purchase_disclosure_evidence(c, ids, p, flood_escrow=True)
    le = c.ok(c.api.post(f"/applications/{app}/notices/N-08-LE/send", notice, OFFICER), "send the LE")
    c.ok(
        c.api.post(
            f"/communications/{le['communication_ids'][0]}/receipt",
            {"received_on": "2027-03-01", "receipt_note": "Signed at the Webster City office."},
            OFFICER,
        ),
        "LE received",
    )
    c.ok(
        c.api.post(f"/applications/{app}/intent-to-proceed", {"method": "in_person", "who": "Brian T. Oyen"}, OFFICER),
        "intent to proceed",
    )
    to_underwriting(c, app)
    record_atr_review(c, app, request, ids["parties"], p["terms"], p["request"]["term_months"])
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03", OFFICER), "check gate G-03")
    if not gate["passed"]:
        c.note(f"G-03 blockers: {[b['code'] for b in gate['blockers']]}")
    c.ok(
        c.api.post(
            f"/applications/{app}/underwriting/standards",
            {"standards": [{"standard": "ltv", "measured": "86.58", "threshold": "90", "met": True}]},
            UW1,
        ),
        "standards",
    )
    terms = p["terms"]
    c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {"decision": "approve", "risk_rating": 3, "approved_terms": {request: terms}},
            APPR1,
        ),
        "approve",
    )
    c.ok(c.api.post(f"/applications/{app}/commitment/accept", {}, OFFICER), "accept")
    c.ok(c.api.post(f"/credit-requests/{request}/executed-terms", {"terms": terms}, CLOSER), "executed terms")
    codes = [b["code"] for b in c.ok(c.api.get(f"/applications/{app}/closing", OFFICER), "closing gate")["blockers"]]
    c.note(f"G-05 blockers for the flood loan: {codes}")
    c.expect(
        any("FLOOD" in x or "N-06" in x or "DL-27" in x or "DL-28" in x for x in codes),
        "G-05 names the missing flood insurance or N-06",
        codes,
    )
    n06 = c.ok(c.api.post(f"/applications/{app}/notices/N-06/send", notice, OFFICER), "send the flood notice N-06")
    c.ok(
        c.api.post(
            f"/communications/{n06['communication_ids'][0]}/receipt",
            {"received_on": "2027-03-01", "receipt_note": "Signed acknowledgment."},
            OFFICER,
        ),
        "N-06 received",
    )
    n07 = c.api.post(f"/applications/{app}/notices/N-07/send", notice, OFFICER)
    c.expect(
        n07.status == 200, "the flood escrow notice N-07 goes out (AR-16 already says escrow is required)", n07.body
    )
    if n07.status != 200:
        c.note(f"N-07 refused: {n07.error.get('message')}")
    policy = {
        "policy_kind": "nfip",
        "carrier": "NFIP Direct",
        "policy_number": "FLD-4471902-27",
        "effective_date": "2027-03-01",
        "expiry_date": "2028-03-01",
        "mortgagee_clause": "Demonstration Farm Credit, ACA, its successors and assigns",
    }
    policy_id = child(
        c,
        "collateral",
        ids["collateral"],
        "insurance_policy",
        {**policy, "building_coverage": "150000.00"},
        source="document",
    )
    deadlines = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the flood insurance duty")
    (insurance_duty,) = [
        row
        for row in deadlines["legal"]
        if row["deadline_rule_id"] == "DL-28" and row.get("flood_scope") and row["status"] == "open"
    ]
    under = c.api.post(
        f"/applications/{app}/conditions",
        {
            "condition": "flood_insurance_in_force",
            "deadline_id": insurance_duty["deadline_id"],
            "note": "Policy FLD-4471902-27 bound.",
        },
        OFFICER,
    )
    codes = [b["code"] for b in c.ok(c.api.get(f"/applications/{app}/closing", OFFICER), "closing gate")["blockers"]]
    c.note(f"With a 150,000 policy and the condition recorded (HTTP {under.status}): G-05 blockers {codes}")
    c.expect(
        under.status != 200 or "DL-28_NOT_MET" in codes or any("COVERAGE" in x for x in codes),
        "a 150,000 policy does not meet the 250,000 required coverage (AT-15)",
        codes,
    )
    record(
        c,
        "insurance_policy",
        policy_id,
        {"building_coverage": "250000.00"},
        source="document",
        reason="Policy endorsed to the required coverage.",
    )
    deadlines = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the current insurance duty")
    (adequate,) = [row for row in deadlines["insurance_options"] if row["credit_request_id"] == request]
    c.ok(
        c.api.post(
            f"/applications/{app}/conditions",
            {
                "condition": "flood_insurance_in_force",
                "deadline_id": adequate["deadline_id"],
                "note": "Endorsed to 250,000.",
            },
            OFFICER,
        ),
        "record that the 250,000 policy is in force",
    )
    after = [b["code"] for b in c.ok(c.api.get(f"/applications/{app}/closing", OFFICER), "closing gate")["blockers"]]
    c.note(f"G-05 blockers after N-06, N-07 and the 250,000 policy: {after}")
    c.expect(
        not any(x in after for x in ("DL-27_NOT_MET", "DL-28_NOT_MET")),
        "the flood conditions DL-27 and DL-28 are met",
        after,
    )
    c.expect("DL-29_NOT_MET" not in after, "the flood escrow condition DL-29 can be met", after)


@case("EC-15", "A purpose edit that makes consumer use primary makes Regulation Z apply (AT-20)")
def ec15(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_business(c, d.OSTRANDER)
    app, request = ids["app"], ids["request"]
    first = outcomes(c, app)
    c.expect(
        first.get("AR-01") == "indeterminate",
        "mixed purposes with no analysis: AR-01 asks for the analysis (OI-07)",
        first.get("AR-01"),
    )
    c.ok(
        c.api.post(
            f"/credit-requests/{request}/purpose-analysis",
            {
                "conclusion": "agricultural",
                "reasons": "Machinery supports the applicant's farm work; family living is secondary.",
            },
            OFFICER,
        ),
        "record the named purpose analysis",
    )
    second = outcomes(c, app)
    c.expect(
        second.get("AR-03") == "exempt_business_or_agricultural_purpose",
        "with the analysis: agricultural, Reg Z exempt",
        second.get("AR-03"),
    )
    purposes = ids["overview"]["credit_requests"][0]["purposes"]
    machine = [x for x in purposes if x["use_of_proceeds"] == "machinery_equipment"][0]["purpose_allocation_id"]
    family = [x for x in purposes if x["use_of_proceeds"] == "family_living"][0]["purpose_allocation_id"]
    history_url = f"/entities/purpose_allocation/{machine}/facts/amount/history"
    before = c.ok(c.api.get(history_url, OFFICER), "read the allocation history")["items"]
    record(c, "purpose_allocation", machine, {"amount": "70000.00"})
    after = c.ok(c.api.get(history_url, OFFICER), "read unchanged allocation history")["items"]
    c.expect(
        [x["fact_id"] for x in before] == [x["fact_id"] for x in after],
        "recording the same allocation creates no new fact version",
        after,
    )
    open_tasks = c.ok(c.api.get(f"/applications/{app}/tasks", OFFICER), "read current tasks")["items"]
    c.expect(
        not any(t["kind"] == "review_purpose_analysis" for t in open_tasks),
        "the same allocation creates no purpose review task",
        open_tasks,
    )
    record(c, "purpose_allocation", machine, {"amount": "30000.00"}, reason="Applicant changed the use of funds")
    record(c, "purpose_allocation", family, {"amount": "90000.00"}, reason="Applicant changed the use of funds")
    third = outcomes(c, app)
    c.note(f"After the edit to 25 percent farm: AR-01 {third.get('AR-01')}, AR-03 {third.get('AR-03')}")
    c.expect(
        third.get("AR-01") == "indeterminate" and third.get("AR-03") == "indeterminate",
        "both purpose and Regulation Z wait for a new analysis",
        third,
    )
    tasks = c.ok(c.api.get(f"/applications/{app}/tasks", OFFICER), "read the purpose review task")["items"]
    c.expect(
        any(t["kind"] == "review_purpose_analysis" and t["ref"] == f"AR-01:{request}" for t in tasks),
        "a named purpose review task is open",
        tasks,
    )
    c.ok(
        c.api.post(
            f"/credit-requests/{request}/purpose-analysis",
            {
                "conclusion": "consumer",
                "reasons": "The applicant says the larger request is for family living; machinery is secondary.",
            },
            OFFICER,
        ),
        "record a new named purpose analysis",
    )
    fourth = outcomes(c, app)
    c.expect(fourth.get("AR-01") == "consumer", "with a new analysis AR-01 is consumer", fourth.get("AR-01"))
    c.expect(fourth.get("AR-03") == "covered", "AR-03 re-evaluates to covered", fourth.get("AR-03"))
    tasks = c.ok(c.api.get(f"/applications/{app}/tasks", OFFICER), "tasks").get("items", [])
    c.note(f"Tasks after the change: {[t.get('title') for t in tasks]}")
    history = c.ok(
        c.api.get(f"/entities/credit_request/{request}/facts/primary_purpose_analysis/history", OFFICER),
        "read the analysis history",
    )["items"]
    c.expect(
        len(history) == 2 and all(item["value"]["analyst_user_id"] == OFFICER for item in history),
        "both named analyses remain in history",
        history,
    )


@case("EC-16", "Incomplete application: notice of incompleteness and the daily job")
def ec16(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_business(c, d.DAHL)
    app = ids["app"]
    inc = c.ok(
        c.api.post(
            f"/applications/{app}/incomplete", {"missing_items": ["2026 Schedule F", "Current balance sheet"]}, OFFICER
        ),
        "mark incomplete",
    )
    c.expect(inc.get("status") == "incomplete", "the status is incomplete", inc)
    c.refused(
        c.api.post(f"/applications/{app}/incomplete", {"missing_items": []}, OFFICER),
        "an empty list of missing items is refused",
        422,
    )
    n02 = c.api.post(
        f"/applications/{app}/notices/N-02/send", {"recipient_party_id": ids["primary"], "method": "us_mail"}, OFFICER
    )
    c.expect(n02.status == 200, "the notice of incompleteness N-02 goes out", n02.body)
    preview = c.api.get(f"/applications/{app}/notices/N-02/preview", OFFICER)
    c.expect("Schedule F" in str(preview.body), "N-02 lists the missing items", str(preview.body)[:400])
    set_clock(c, "2027-04-20")
    job = c.ok(c.api.post("/jobs/daily", {"today": "2027-04-20"}, ADMIN), "run the daily job 50 days later")
    c.note(f"Daily job: {job}")
    status = c.ok(c.api.get(f"/applications/{app}", OFFICER), "read the application")["status"]
    c.note(f"Status after the daily job: {status}")
    c.expect(
        status in ("closed_incomplete", "incomplete"),
        "the application is closed for incompleteness or still waits",
        status,
    )


@case("EC-17", "Counteroffer not accepted by the expiry date is closed by the daily job")
def ec17(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_business(c, d.JEPSEN)
    app, request = ids["app"], ids["request"]
    assign_originating_office(c, app)
    record_activity_for_offer(c, request, "EC17 fictional farm operating plan")
    outcomes(c, app)
    to_underwriting(c, app)
    c.ok(
        c.api.post(
            f"/applications/{app}/underwriting/standards",
            {
                "standards": [
                    {"standard": "debt_service_coverage", "measured": "1.12", "threshold": "1.25", "met": False}
                ]
            },
            UW1,
        ),
        "standards",
    )
    c.ok(
        c.api.post(
            f"/applications/{app}/underwriting/exceptions",
            {
                "standard": "debt_service_coverage",
                "compensating_factors": "At 450,000 the coverage is 1.31; 1,900 acres owned free of debt.",
            },
            UW1,
        ),
        "record the exception for the reduced amount",
    )
    counter = {**d.JEPSEN["terms"], "amount": "450000.00"}
    got = c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {
                "decision": "counteroffer",
                "risk_rating": 3,
                "reasons": ["repayment_capacity"],
                "counteroffer_terms": {request: counter},
                "counteroffer_expires_at": "2027-03-31",
            },
            APPR1,
        ),
        "counteroffer 450,000",
    )
    c.expect(got.get("status") == "counter_offered", "the status is counter_offered", got)
    set_clock(c, "2027-04-01")
    c.ok(c.api.post("/jobs/daily", {"today": "2027-04-01"}, ADMIN), "run the daily job")
    status = c.ok(c.api.get(f"/applications/{app}", OFFICER), "read")["status"]
    c.expect(
        status in ("denied", "withdrawn", "approved_not_accepted"),
        "an expired counteroffer leaves counter_offered",
        status,
    )
    c.note(f"Status after expiry: {status}")
    c.refused(
        c.api.post(f"/applications/{app}/counteroffer/accept", {}, OFFICER),
        "the expired counteroffer can not be accepted",
        409,
    )


@case("EC-19", "Names with diacritics, an apostrophe and a hyphen survive storage and search")
def ec19(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.NGUYEN)
    app = ids["app"]
    co = c.ok(
        c.api.post(
            f"/applications/{app}/parties",
            {"party": d.OBRIEN, "role": "co_applicant", "liability": "primary", "signs_note": True},
            OFFICER,
        ),
        "add the co-applicant",
    )["party_id"]
    names = [p.get("legal_name") for p in c.ok(c.api.get(f"/applications/{app}", OFFICER), "read")["parties"]]
    c.expect("Nguyễn Thị Hương" in names and "Seán P. O'Brien-Müller" in names, "both names come back unchanged", names)
    for part in ("Nguyễn", "O'Brien", "Müller"):
        found = c.ok(c.api.get(f"/parties?q={urlquote(part)}", OFFICER), f"search {part}")
        c.expect(part in str(found), f"a search for {part} finds the party", str(found)[:300])
    c.note(f"co-applicant {co}")


def urlquote(text):
    from urllib.parse import quote

    return quote(text)


# =========================================================================================================
# Role cases: job roles, the credit bureau, the scored decision and the compliance marks.
# Oracle: the specification, institution decisions P-13 to P-16 and the role matrix of plan role-pilot.
# =========================================================================================================
def pricing_with_report(c: Case, ids) -> dict:
    """Get the credit report of the applicant from the fictional bureau. Return the pricing terms that name it."""
    pulled = c.ok(
        c.api.post(
            f"/parties/{ids['primary']}/credit-reports/pull",
            {"permissible_purpose": "credit_transaction", "application_id": ids["app"]},
            OFFICER,
        ),
        "get the credit report from the bureau",
    )
    ids["report"], ids["score"] = pulled["credit_report_id"], str(pulled["score"])
    fresh = last_report(c, ids["primary"])
    c.expect(fresh["source"] == "third_party", "right after the pull, the report has the source third_party", fresh)
    return {"used_credit_report_id": pulled["credit_report_id"], "used_credit_score_id": pulled["credit_score_id"]}


def scorecard(c: Case, ids) -> dict:
    return c.ok(c.api.get(f"/credit-requests/{ids['request']}/scorecard", UW1), "read the scorecard")


def last_report(c: Case, party) -> dict:
    return c.ok(c.api.get(f"/parties/{party}/credit-reports", OFFICER), "read the credit reports")["items"][-1]


def mark_is(c: Case, app, regime_id, mark, text) -> dict:
    found = c.ok(c.api.get(f"/applications/{app}/regimes", COMP), "read the compliance marks")["regimes"]
    got = next(r for r in found if r["regime_id"] == regime_id)
    c.expect(got["mark"] == mark, text, {"mark": got["mark"], "reasons": got["reasons"]})
    return got


def send_and_receive(c: Case, app, notice_id, notice):
    sent = c.ok(c.api.post(f"/applications/{app}/notices/{notice_id}/send", notice, OFFICER), f"send {notice_id}")
    c.ok(
        c.api.post(
            f"/communications/{sent['communication_ids'][0]}/receipt",
            {"received_on": "2027-03-01", "receipt_note": "Hand-delivered."},
            OFFICER,
        ),
        f"record the receipt of {notice_id}",
    )


@case("RC-01", "Customer service representative enters an application; only the loan officer prices and completes it")
def rc01(c: Case):
    set_clock(c, "2027-03-01")
    tried: list = []

    def csr_tries_to_price(c: Case, ids) -> dict:
        terms = {
            "note_rate": "6.375",
            "rate_type": "fixed",
            "accrual_basis": "actual_365",
            "rate_set_date": "2027-03-01",
        }
        tried.append(
            c.refused(
                c.api.post(f"/credit-requests/{ids['request']}/pricing", {"terms": terms}, CSR),
                "the representative can not price the credit request",
                403,
                "role",
            )
        )
        return {}

    # The representative does the data entry. The flow then prices as the loan officer.
    ids = build_consumer_home(c, d.THORSEN, user=CSR, before_pricing=csr_tries_to_price)
    app = ids["app"]
    c.expect(len(tried) == 1, "the representative tried to price before the loan officer did", tried)
    c.expect(bool(ids["pricing"].get("pricing_terms_id")), "the loan officer prices the credit request", ids["pricing"])
    c.refused(
        c.api.post(f"/applications/{app}/complete", {}, CSR),
        "the representative can not mark the application complete",
        403,
        "role",
    )
    c.refused(
        c.api.post(f"/applications/{app}/conditions", {"condition": "lending_limit_checked", "note": "x"}, CSR),
        "the representative can not record a condition event",
        403,
        "role",
    )
    c.ok(c.api.post(f"/applications/{app}/complete", {}, OFFICER), "the loan officer marks the application complete")


@case("RC-02", "Appraiser completes the appraisal of the order, and does not read the loan amount or the decision")
def rc02(c: Case):
    set_clock(c, "2027-03-01")
    p = d.MEIER
    ids = build_consumer_home(c, p)
    app, collateral = ids["app"], ids["collateral"]

    def order(evaluator, text) -> str:
        body = {"evaluator_party_id": evaluator}
        return c.ok(c.api.post(f"/collateral/{collateral}/valuations", body, OFFICER), text)["valuation_id"]

    own = order(ids["evaluator"], "order a second appraisal from the same evaluator")
    facts = {
        "valuation_kind": "appraisal",
        "value": p["appraisal"]["value"],
        "value_basis": "as_is",
        "effective_date": "2027-03-01",
        "report_date": "2027-03-01",
        "credential": "state_certified",
        "independence_attestation": "true",
        "no_target_value_certification": "true",
    }
    desk = c.ok(c.api.get(f"/valuations/{own}/desk", APPRAISER), "the appraiser reads the order")
    c.expect("512 Linn St" in str(desk), "the order shows the property address", desk)
    c.expect("198500" not in str(desk), "the order does not show the loan amount", desk)
    for user, who in ((OFFICER, "the loan officer"), (CSR, "the representative"), (UW1, "the credit analyst")):
        c.refused(
            c.api.post(f"/valuations/{own}/complete", {"facts": facts}, user),
            f"{who}, with no link to the evaluator, can not complete the appraisal",
            403,
        )
    c.ok(c.api.post(f"/valuations/{own}/complete", {"facts": facts}, APPRAISER), "the appraiser completes it")

    firm = {"party_kind": "legal_entity", "legal_name": "Loess Hills Valuation Co"}
    other = c.ok(
        c.api.post(
            f"/applications/{app}/parties",
            {"party": firm, "role": "evaluator", "liability": "none", "signs_note": False},
            OFFICER,
        ),
        "add a second evaluator",
    )["party_id"]
    c.expect(other != APPRAISER_PARTY, "the second evaluator is not the party of the appraiser", other)
    foreign = order(other, "order an appraisal from the second evaluator")
    c.refused(
        c.api.post(f"/valuations/{foreign}/complete", {"facts": facts}, APPRAISER),
        "the appraiser can not complete the order of another evaluator",
        403,
    )

    for path, what in (
        (f"/applications/{app}", "the application with its credit request"),
        (f"/applications/{app}/decision", "the decision"),
        (f"/credit-requests/{ids['request']}/scorecard", "the scorecard"),
    ):
        c.refused(c.api.get(path, APPRAISER), f"the appraiser can not read {what}", 403)
    body = {"facts": p["request"], "purposes": p["purposes"]}
    c.refused(
        c.api.post(f"/applications/{app}/credit-requests", body, APPRAISER),
        "the appraiser can not add a credit request",
        403,
        "role",
    )
    c.refused(
        c.api.post(f"/applications/{app}/decision", {"decision": "approve", "risk_rating": 3}, APPRAISER),
        "the appraiser can not record a decision",
        403,
        "role",
    )


# The reads that the examiner does not have, each with the decision that says so.
EXAMINER_NO_READ = {
    "monitoring.get": "the values of the monitoring information (P-13, MI-2)",
    "valuations.mine": "the desk of the appraiser only",
    "valuations.desk_item": "the desk of the appraiser only",
    "feedback.list": "the feedback of testers: administrator and compliance only (step h02-feedback)",
}


@case("RC-03", "Examiner reads, changes nothing, and does not see the monitoring values")
def rc03(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.MEIER)
    app, party = ids["app"], ids["primary"]
    values = {"sex": "male", "marital_status": "unmarried"}
    c.ok(
        c.api.post(f"/applications/{app}/monitoring", {"party_id": party, "values": values}, OFFICER),
        "record monitoring information",
    )
    operations = c.ok(c.api.get("/operations", EXAM), "read the list of operations")["items"]
    known = {
        "application_id": app,
        "party_id": party,
        "credit_request_id": ids["request"],
        "collateral_id": ids["collateral"],
        "valuation_id": ids["valuation"],
        "user_id": EXAM,
    }

    def path_of(op) -> str:
        return re.sub(r"\{(\w+)\}", lambda m: known.get(m.group(1), "x"), op["path"])

    posts = [op for op in operations if op["method"] == "POST" and op["name"] != "feedback.record"]
    c.need(len(posts) > 30, "the list holds the POST operations", len(posts))
    accepted = []
    for op in posts:
        got = c.api.post(path_of(op), {}, EXAM)
        if got.status != 403:
            accepted.append(f"{op['name']}: HTTP {got.status}")
    c.expect(not accepted, f"each of the {len(posts)} POST operations refuses the examiner (HTTP 403)", accepted)

    refused, faults = [], []
    for op in operations:
        # The preview of an open HMDA quarter reads the monitoring store, so these reads are not in the loop.
        if op["method"] != "GET" or op["name"] in EXAMINER_NO_READ or op["name"].startswith("hmda."):
            continue
        got = c.api.get(path_of(op), EXAM)
        if got.status in (401, 403):
            refused.append(f"{op['name']}: HTTP {got.status} {got.error.get('code')}")
        elif got.status >= 500:
            faults.append(f"{op['name']}: HTTP {got.status}")
    c.expect(not refused, "no read of a staff role refuses the examiner", refused)
    c.expect(not faults, "no read fails with a server error", faults)
    for path in ("", "/determinations", "/deadlines", "/events", "/regimes", "/underwriting"):
        c.ok(c.api.get(f"/applications/{app}{path}", EXAM), f"the examiner reads /applications/{{id}}{path}")

    seen = c.api.get(f"/applications/{app}/monitoring?party_id={party}", EXAM)
    c.refused(seen, "the monitoring values are refused", 403)
    c.expect("unmarried" not in str(seen.body), "the refusal does not leak the values", seen.body)
    log = c.ok(c.api.get(f"/applications/{app}/monitoring/access-log", EXAM), "the examiner reads the access log")
    rows = log.get("items", log) if isinstance(log, dict) else log
    c.expect(
        any(r.get("user_id") == EXAM and not r.get("allowed") for r in rows),
        "the access log holds the refused attempt of the examiner",
        rows,
    )


@case("RC-04", "Scored approval: bureau report, recommendation, decision, score disclosure and DL-30 at closing")
def rc04(c: Case):
    set_clock(c, "2027-03-01")
    p = purchase_disclosure_persona(d.SORENSEN, sale_price="230000.00")
    ids = build_consumer_home(c, p, before_pricing=pricing_with_report)
    app, request = ids["app"], ids["request"]
    assign_originating_office(c, app)
    record_ybs_scope(c, request, "rural_home_613_3030", "rural_home", "excluded", "RC-04 rural home record")
    c.expect(ids["score"] == "765", "the tax ID gives the score 765 (P-14)", ids["score"])
    report = last_report(c, ids["primary"])
    c.expect(report["cra_name"].startswith("Dewey, Scorem & Howe"), "the report is of the fictional bureau", report)
    c.expect(report["source"] == "third_party", "after the pricing names it, the report still has the source", report)
    score = report["scores"][0]
    c.expect((str(score["range_low"]), str(score["range_high"])) == ("300", "850"), "the range is 300 to 850", score)
    c.expect(len(score["key_factors"]) == 2, "a score of 740 or more has two key factors", score)
    record(c, "collateral", ids["collateral"], {"attached_to_real_property": "Y"}, source="staff_observed")
    found = scorecard(c, ids)
    c.expect(found["recommendation"] == "approve", "the scorecard recommends approve", found)

    notice = {"recipient_party_id": ids["primary"], "method": "in_person"}
    c.ok(c.api.post(f"/valuations/{ids['valuation']}/rely-on", {}, UW1), "rely on the appraisal")
    c.ok(
        c.api.post(f"/applications/{app}/notices/N-03/send", {**notice, "valuation_id": ids["valuation"]}, OFFICER),
        "send the appraisal copy N-03",
    )
    record_purchase_disclosure_evidence(c, ids, p)
    send_and_receive(c, app, "N-08-LE", notice)
    c.ok(
        c.api.post(
            f"/applications/{app}/conditions",
            {
                "condition": "settlement_provider_list_sent",
                "provider_list": {
                    "credit_request_id": ids["request"],
                    "providers": [
                        {"service": "Title search", "name": "Example Settlement Services", "contact": "555-0100"}
                    ],
                    "consumer_may_choose_other": True,
                    "act": "delivered",
                    "delivered_on": "2027-03-01",
                    "received_on": "2027-03-01",
                    "receipt_evidence": "Signed at delivery.",
                },
            },
            OFFICER,
        ),
        "give the list of settlement service providers",
    )
    intent = {"method": "in_person", "who": "Anna K. Sorensen"}
    c.ok(c.api.post(f"/applications/{app}/intent-to-proceed", intent, OFFICER), "record the intent to proceed")
    to_underwriting(c, app)
    record_atr_review(c, app, request, ids["parties"], p["terms"], p["request"]["term_months"])
    standards = [{"standard": "ltv", "measured": "85.00", "threshold": "86", "met": True}]
    c.ok(
        c.api.post(f"/applications/{app}/underwriting/standards", {"standards": standards}, UW1),
        "record the underwriting standards",
    )
    decided = c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {
                "decision": "approve",
                "decision_basis": "scored",
                "risk_rating": 3,
                "approved_terms": {request: p["terms"]},
            },
            APPR1,
        ),
        "a user with authority records the scored approval",
    )
    c.expect(decided["status"] == "approved", "the status is approved", decided)
    got = c.ok(c.api.get(f"/applications/{app}/decision", OFFICER), "read the decision")
    c.expect(got.get("decision_basis") == "scored", "the basis of the decision is scored", got)
    c.expect(
        ids["report"] in [r["credit_report_id"] for r in got.get("credit_reports_used") or []],
        "the decision names the credit report as used",
        got,
    )
    result = outcomes(c, app)
    c.expect(
        result.get("AR-18") == "score_disclosure_exception",
        "AR-18: the credit score disclosure (1 to 4 unit residential real property)",
        result.get("AR-18"),
    )
    c.ok(
        c.api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "in_person"}, OFFICER),
        "communicate the approval",
    )
    c.ok(c.api.post(f"/applications/{app}/commitment/accept", {}, OFFICER), "the applicant accepts")
    c.ok(c.api.post(f"/credit-requests/{request}/executed-terms", {"terms": p["terms"]}, CLOSER), "executed terms")

    record_respa_home_evidence(c, ids)

    def dl30_blocks() -> tuple[bool, object]:
        gate = c.ok(c.api.get(f"/applications/{app}/closing", OFFICER), "read the closing gate G-05")
        return any("DL-30" in f"{b['code']} {b.get('spec_id')}" for b in gate["blockers"]), gate["blockers"]

    blocks, detail = dl30_blocks()
    c.expect(blocks, "the closing gate blocks for DL-30 before the score disclosure", detail)
    c.ok(
        c.api.post(
            f"/applications/{app}/score-notice-basis",
            {
                "credit_request_id": request,
                "party_id": ids["primary"],
                "evidence": {
                    "route": "d",
                    "report_id": ids["report"],
                    "score_id": score["credit_score_id"],
                    "provider": report["cra_name"],
                },
            },
            OFFICER,
        ),
        "record the consumer's score disclosure evidence",
    )
    sent = c.ok(
        c.api.post(f"/applications/{app}/notices/N-13/send", notice, OFFICER), "send the credit score disclosure"
    )
    text = c.ok(c.api.get(f"/communications/{sent['communication_ids'][0]}", OFFICER), "read the disclosure")["content"]
    for part in ("765", "300", "850", "Dewey, Scorem & Howe", "(fictional)"):
        c.expect(part in text, f"the credit score disclosure holds '{part}'", text)
    blocks, detail = dl30_blocks()
    c.expect(not blocks, "the closing gate does not block for DL-30 after the disclosure", detail)
    send_and_receive(c, app, "N-08-CD", notice)
    c.note(f"G-05 blockers cleared: {clear_closing_gate(c, app, ids, notice)}")
    fund_and_book(c, app, ids, p)


@case("RC-05", "Scored denial: specific reasons, and the notice of action holds the score facts")
def rc05(c: Case, *, when="2027-03-01", persona=d.VOSS):
    set_clock(c, when)
    ids = build_consumer_home(c, persona, before_pricing=pricing_with_report)
    app = ids["app"]
    c.expect(ids["score"] == "540", "the tax ID gives the score 540 (P-14)", ids["score"])
    factors = [f["text"] for f in last_report(c, ids["primary"])["scores"][0]["key_factors"]]
    c.expect(len(factors) == 4, "a score below 740 has four key factors", factors)
    found = scorecard(c, ids)
    c.expect(found["recommendation"] == "decline", "the scorecard recommends decline", found)
    to_underwriting(c, app)
    body = {"decision": "deny", "decision_basis": "scored", "risk_rating": 7}
    decided = c.ok(
        c.api.post(f"/applications/{app}/decision", body, APPR1), "a user with authority records the scored denial"
    )
    got = c.ok(c.api.get(f"/applications/{app}/decision", OFFICER), "read the decision")
    reasons = [r["code"] for r in got["reasons"]]
    c.expect(got.get("decision_basis") == "scored", "the basis is scored", got)
    c.expect(bool(reasons) and reasons == found["denial_reasons"], "the reasons are those of the score", got)
    c.expect(
        reasons == ["delinquency", "collection_or_public_record", "high_revolving_use", "recent_delinquency"],
        "the 540 score's four specific factors were adopted in rank order",
        reasons,
    )
    c.expect(
        not any("score" in r or "internal" in r or r == "other" for r in reasons),
        "no reason is 'failed to score' or 'internal standards' (specification 3.11)",
        reasons,
    )
    result = outcomes(c, app)
    c.expect(result.get("AR-17") == "content_required", "AR-17 gives content_required", result.get("AR-17"))
    c.ok(c.api.post(f"/decisions/{decided['decision_id']}/confirm-reasons", {}, UW2), "a second user confirms")
    c.ok(c.api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "us_mail"}, OFFICER), "send N-01")
    notice = c.ok(c.api.get(f"/applications/{app}/decision", OFFICER), "read the notice state")["notice"]
    text = c.ok(c.api.get(f"/communications/{notice['communication_ids'][0]}", OFFICER), "read N-01 as sent")["content"]
    flat = " ".join(text.split()).lower()
    parts = ["540", "300", "850", "Dewey, Scorem & Howe", "(fictional)", "1 Algorithm Way", "515-555-0100", *factors]
    for part in parts:
        c.expect(part.lower() in flat, f"the notice of action holds '{part}'", text)
    for part, what in (("not make", "the agency did not decide"), ("60 days", "a free report"), ("dispute", "dispute")):
        c.expect(part in flat, f"the notice states: {what} (AR-17)", text)
    for words in (
        "One or more accounts have payments that are past due",
        "The report shows a collection account or a public record",
        "The balances on revolving accounts are high in relation to the limits",
        "A payment was late in the last twelve months",
    ):
        c.expect(words.lower() in flat, f"the sent notice uses the adopted wording for '{words}'", text)
    return ids


@case("RC-06", "Compliance marks: missed Loan Estimate, attention until a fact arrives, and 'does not apply'")
def rc06(c: Case):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, {**d.HAUGEN, "population_of_place": None})
    app = ids["app"]
    result = outcomes(c, app)
    c.expect(result.get("AR-10") == "indeterminate", "AR-10 is indeterminate with no population", result.get("AR-10"))
    mark_is(c, app, "fca_eligibility", "attention", "an indeterminate rule gives 'attention'")
    record(c, "collateral", ids["collateral"], {"population_of_place": "1639"}, source="third_party")
    outcomes(c, app)
    mark_is(c, app, "fca_eligibility", "in_compliance", "after the fact arrives the mark is 'in compliance'")

    farm = build_business(c, d.VANDER_PLOEG)["app"]
    outcomes(c, farm)
    mark_is(c, farm, "reg_z_trid", "not_applicable", "an agricultural loan: Truth in Lending does not apply")

    set_clock(c, "2027-03-09")  # DL-01 was due Thu 2027-03-04, and no Loan Estimate went out
    c.ok(c.api.post("/jobs/daily", {"today": "2027-03-09"}, ADMIN), "run the daily job")
    estimate = deadline(c, app, "DL-01")
    c.expect(estimate is not None and estimate["status"] == "missed", "DL-01 is missed", estimate)
    got = mark_is(c, app, "reg_z_trid", "out_of_compliance", "a missed Loan Estimate gives 'out of compliance'")
    c.expect(
        any(r["rule"] == "DL-01" and r["citation"] for r in got["reasons"]),
        "the mark names DL-01 with its citation",
        got["reasons"],
    )
    board = str(c.ok(c.api.get("/regimes/dashboard", COMP), "read the dashboard"))
    c.expect(app in board and farm in board, "the dashboard has a row for each of the two applications", board[:300])


@case("RC-07", "Work lists of two loan officers, and unique application numbers")
def rc07(c: Case):
    set_clock(c, "2027-03-01")
    first = build_consumer_home(c, d.BAKKE)["app"]
    taken = c.ok(c.api.post("/applications", {"channel": "telephone"}, OFFICER2), "the second officer takes one")
    second = taken["application_id"]

    def mine(user) -> set:
        sections = c.ok(c.api.get("/worklists/mine", user), f"read the work lists of {user}")["sections"]
        return {row["application_id"] for s in sections if s["section_id"] == "officer" for row in s["rows"]}

    one, two = mine(OFFICER), mine(OFFICER2)
    c.expect(first in one and first not in two, "only the first officer sees the first application", [first, two])
    c.expect(second in two and second not in one, "only the second officer sees the second application", second)
    c.expect(not (one & two), "no application is in the two lists", sorted(one & two))
    items = c.ok(c.api.get("/applications", OFFICER), "list the applications")["items"]
    numbers = [item["application_number"] for item in items]
    c.expect(len(set(numbers)) == len(numbers), "each application number is unique", numbers)
    bad = [n for n in numbers if not re.fullmatch(r"A-\d{4}-\d{4}", n or "")]
    c.expect(not bad, "each number has the form A-<year>-<four digits>", bad)
    new = [i["application_number"] for i in items if i["application_id"] in (first, second)]
    c.expect(len(new) == 2 and all(n.startswith("A-2027-") for n in new), "a new number has the year of the clock", new)
