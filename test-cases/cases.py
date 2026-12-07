"""The test cases of the system test. Each case has an ID from test-cases/README.md.

Run me when: I add or change a system test case.
"""

from __future__ import annotations

import json

from flows import (
    build_business,
    build_consumer_home,
    child,
    clear_closing_gate,
    determinations,
    fund_and_book,
    outcomes,
    record,
    set_clock,
)
from harness import ADMIN, APPR1, APPR2, CLOSER, COMP, OFFICER, UW1, UW2, Case

import data as d

CASES: list[tuple[str, str, object]] = []
SHARED: dict = {}  # IDs that a later case reads from an earlier one (HP-05 reads HP-01)


def case(case_id: str, title: str):
    def register(fn):
        CASES.append((case_id, title, fn))
        return fn

    return register


@case("HP-01", "Consumer rural home purchase, two applicants, from application to booked loan")
def hp01(c: Case):
    p = d.LINDQVIST
    set_clock(c, "2027-03-01")  # a Monday
    ids = build_consumer_home(c, p)
    app, request = ids["app"], ids["request"]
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
    c.expect(found.get("AR-05") not in ("hpml",), "AR-05 says not HPML (APR under APOR 6.550)", found.get("AR-05"))
    c.expect(
        found.get("AR-12") not in ("out_of_territory",),
        "AR-12 says Story County is in the territory",
        found.get("AR-12"),
    )

    deadlines = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read the deadlines")
    le = [row for row in deadlines["legal"] if row["deadline_rule_id"] == "DL-01"]
    c.expect(bool(le) and le[0]["due_at"] == "2027-03-04", "DL-01 (Loan Estimate) is due Thu 2027-03-04", le)

    notice = {"recipient_party_id": ids["primary"], "method": "in_person"}
    c.ok(c.api.post(f"/valuations/{ids['valuation']}/rely-on", {}, OFFICER), "rely on the appraisal")
    c.ok(
        c.api.post(f"/applications/{app}/notices/N-03/send", {**notice, "valuation_id": ids["valuation"]}, OFFICER),
        "send the appraisal copy N-03",
    )
    le_sent = c.ok(c.api.post(f"/applications/{app}/notices/N-08-LE/send", notice, OFFICER), "send the Loan Estimate")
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
            f"/applications/{app}/intent-to-proceed", {"method": "in_person", "who": "Marcus J. Lindqvist"}, OFFICER
        ),
        "record the intent to proceed",
    )
    c.ok(c.api.post(f"/applications/{app}/complete", {}, OFFICER), "mark the application complete")
    c.ok(
        c.api.post(
            f"/applications/{app}/conditions",
            {"condition": "lending_limit_checked", "note": "Total exposure 285,000; limit not near."},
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
                    {"standard": "ltv", "measured": "80.06", "threshold": "85", "met": True},
                    {"standard": "dti", "measured": "31.4", "threshold": "43", "met": True},
                ]
            },
            UW1,
        ),
        "record the underwriting standards",
    )
    decided = c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {"decision": "approve", "risk_rating": 3, "approved_terms": {request: p["terms"]}},
            APPR1,
        ),
        "approve the credit",
    )
    c.expect(decided["status"] == "approved", "the status is approved", decided)
    n01 = c.api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "in_person"}, APPR1)
    if n01.status != 200:
        c.note(f"The notice of action N-01 for an approval was refused: HTTP {n01.status} {n01.error}")
    c.ok(c.api.post(f"/applications/{app}/commitment/accept", {}, OFFICER), "the applicants accept the commitment")
    c.ok(
        c.api.post(f"/credit-requests/{request}/executed-terms", {"terms": p["terms"]}, CLOSER),
        "record the executed terms",
    )
    cd = c.ok(c.api.post(f"/applications/{app}/notices/N-08-CD/send", notice, OFFICER), "send the Closing Disclosure")
    c.ok(
        c.api.post(
            f"/communications/{cd['communication_ids'][0]}/receipt",
            {"received_on": "2027-03-01", "receipt_note": "Hand-delivered."},
            OFFICER,
        ),
        "record the receipt of the Closing Disclosure",
    )
    ids["override"] = {"AR-14": "not_ybs"}
    seen = clear_closing_gate(c, app, ids, notice)
    c.note(f"G-05 blockers cleared, in order: {seen}")
    loan = fund_and_book(c, app, ids, p)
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
def hp02(c: Case):
    p = d.HARTWIG
    set_clock(c, "2027-03-01")
    ids = build_business(c, p)
    app, request = ids["app"], ids["request"]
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


def deny(c: Case, app, reasons=("repayment_capacity", "collateral_value")):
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
    first = c.api.post(f"/applications/{app}/decision", body, APPR1)
    c.expect(
        first.status == 200,
        "a denial for an unmet standard needs no exception (spec 7.3, G-03 for a denial)",
        first.body,
    )
    if first.status == 200:
        return first.body
    # Work around SYS-D02 so that the rest of the denial path can be tested.
    c.ok(
        c.api.post(
            f"/applications/{app}/underwriting/exceptions",
            {"standard": "debt_service_coverage", "compensating_factors": "None. Recorded only to get past SYS-D02."},
            UW1,
        ),
        "workaround: record an exception",
    )
    return c.ok(c.api.post(f"/applications/{app}/decision", body, APPR1), "record the denial after the workaround")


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
    blocked = c.api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "us_mail"}, APPR1)
    c.expect(
        blocked.status in (403, 409), "N-01 is refused before a second user confirms the reasons (G-04)", blocked.body
    )
    self_confirm = c.api.post(f"/decisions/{decided['decision_id']}/confirm-reasons", {}, APPR1)
    c.refused(self_confirm, "the approver who denied can not confirm the reasons", 403, "control")
    c.ok(
        c.api.post(f"/decisions/{decided['decision_id']}/confirm-reasons", {}, UW2),
        "a second user confirms the reasons",
    )
    sent = c.api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "us_mail"}, APPR1)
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
    early = c.api.post(f"/applications/{app}/review/committee", {"meeting_date": "2027-05-10"}, OFFICER)
    c.refused(early, "a meeting with less than the notice period is refused (DL-20)", 403, "control")
    c.ok(
        c.api.post(f"/applications/{app}/review/committee", {"meeting_date": "2027-06-01"}, OFFICER),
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
    if lock.status != 200:
        c.note(f"Lock refused: {lock.error.get('blockers')}")
        return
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
    c.expect(ids["pricing"].get("apor") == "6.550", "the APOR for 2027-03-01, 30-year fixed, is 6.550", ids["pricing"])
    got = outcomes(c, app).get("AR-05")
    c.expect(got == "hpml", "APR 8.050 gives HPML", got)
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
    c.ok(c.api.post(f"/decisions/{decided['decision_id']}/notice", {"method": "us_mail"}, APPR1), "send N-01 by mail")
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
    ids = build_consumer_home(c, d.KIM_DELGADO)
    app = ids["app"]
    le = deadline(c, app, "DL-01")
    c.expect(
        le is not None and le["due_at"] == "2027-07-07",
        "DL-01 counts BD-G and skips the observed holiday: due Wed 2027-07-07",
        le,
    )
    notice = {"recipient_party_id": ids["primary"], "method": "us_mail"}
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
            {"new_value": "Demonstration Farm Credit, ACA", "effective_from": "2027-04-01"},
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
    admins = [
        u
        for u in users.get("items", users)
        if "administrator" in str(u.get("roles")) and u.get("user_id") != "u-test-admin2"
    ]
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
    p = d.OYEN
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, p)
    app, request = ids["app"], ids["request"]
    found = determinations(c, app)
    c.expect(
        found.get("AR-16", {}).get("outcome") == "designated_loan",
        "AR-16 says designated loan",
        found.get("AR-16", {}).get("outcome"),
    )
    c.note(f"AR-16 rationale: {found.get('AR-16', {}).get('rationale')}")
    notice = {"recipient_party_id": ids["primary"], "method": "in_person"}
    c.ok(c.api.post(f"/valuations/{ids['valuation']}/rely-on", {}, OFFICER), "rely on the appraisal")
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
    child(
        c,
        "collateral",
        ids["collateral"],
        "insurance_policy",
        {**policy, "building_coverage": "150000.00"},
        source="document",
    )
    under = c.api.post(
        f"/applications/{app}/conditions",
        {"condition": "flood_insurance_in_force", "note": "Policy FLD-4471902-27 bound."},
        OFFICER,
    )
    codes = [b["code"] for b in c.ok(c.api.get(f"/applications/{app}/closing", OFFICER), "closing gate")["blockers"]]
    c.note(f"With a 150,000 policy and the condition recorded (HTTP {under.status}): G-05 blockers {codes}")
    c.expect(
        under.status != 200 or "DL-28_NOT_MET" in codes or any("COVERAGE" in x for x in codes),
        "a 150,000 policy does not meet the 250,000 required coverage (AT-15)",
        codes,
    )
    child(
        c,
        "collateral",
        ids["collateral"],
        "insurance_policy",
        {**policy, "policy_number": "FLD-4471902-27A", "building_coverage": "250000.00"},
        source="document",
    )
    c.ok(
        c.api.post(
            f"/applications/{app}/conditions",
            {"condition": "flood_insurance_in_force", "note": "Endorsed to 250,000."},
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
    analysis = {
        "conclusion": "agricultural",
        "reasons": "58 percent machinery for the farm; family living is secondary.",
        "analyst_user_id": OFFICER,
    }
    record(c, "credit_request", request, {"primary_purpose_analysis": json.dumps(analysis)})
    second = outcomes(c, app)
    c.expect(
        second.get("AR-03") == "exempt_business_or_agricultural_purpose",
        "with the analysis: agricultural, Reg Z exempt",
        second.get("AR-03"),
    )
    purposes = ids["overview"]["credit_requests"][0]["purposes"]
    machine = [x for x in purposes if x["use_of_proceeds"] == "machinery_equipment"][0]["purpose_allocation_id"]
    family = [x for x in purposes if x["use_of_proceeds"] == "family_living"][0]["purpose_allocation_id"]
    record(c, "purpose_allocation", machine, {"amount": "30000.00"}, reason="Applicant changed the use of funds")
    record(c, "purpose_allocation", family, {"amount": "90000.00"}, reason="Applicant changed the use of funds")
    third = outcomes(c, app)
    c.note(
        f"After the edit to 25 percent farm: AR-01 {third.get('AR-01')}, AR-03 {third.get('AR-03')}"
    )
    c.expect(
        third.get("AR-01") != "agricultural",
        "the old analysis (made at 58 percent farm use) does not still decide after the edit",
        third.get("AR-01"),
    )
    new = {
        "conclusion": "personal_family_household",
        "reasons": "75 percent of the proceeds now pay family living costs.",
        "analyst_user_id": OFFICER,
    }
    record(c, "credit_request", request, {"primary_purpose_analysis": json.dumps(new)}, reason="Purposes changed")
    fourth = outcomes(c, app)
    c.expect(fourth.get("AR-01") == "consumer", "with a new analysis AR-01 is consumer", fourth.get("AR-01"))
    c.expect(fourth.get("AR-03") == "covered", "AR-03 re-evaluates to covered", fourth.get("AR-03"))
    tasks = c.ok(c.api.get(f"/applications/{app}/tasks", OFFICER), "tasks").get("items", [])
    c.note(f"Tasks after the change: {[t.get('title') for t in tasks]}")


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
