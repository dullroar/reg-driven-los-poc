"""Cycle 9 score and FCRA cases. Oracles are specification sections 5, 7.2 and 8."""

from cases import case, to_underwriting
from flows import assign_originating_office, build_consumer_home, determinations, record, record_atr_review, set_clock
from harness import OFFICER, UW1, UW2

import data as d


def pull(c, app, party):
    return c.ok(
        c.api.post(
            f"/parties/{party}/credit-reports/pull",
            {"permissible_purpose": "credit_transaction", "application_id": app},
            OFFICER,
        ),
        "pull the consumer report",
    )


def score_rows(c, app, rule):
    return [
        row
        for row in c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read deadlines")["legal"]
        if row["deadline_rule_id"] == rule
    ]


@case("C9-FCRA-10", "A named report and another consumer's flagged report both support adverse action")
def named_and_flagged(c):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.LINDQVIST)
    app = ids["app"]
    first, second = ids["parties"]
    one, two = pull(c, app, first), pull(c, app, second)
    c.need((one["score"], two["score"]) == (581, 716), "the fictional scores are 581 and 716", [one, two])
    record(
        c,
        "credit_report",
        two["credit_report_id"],
        {"used_in_decision": "true"},
        source="staff_observed",
        reason="The analyst used this report.",
    )
    to_underwriting(c, app)
    decision = c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {
                "decision": "deny",
                "risk_rating": 7,
                "reasons": ["credit_history"],
                "credit_report_ids": [one["credit_report_id"]],
                "credit_score_ids_by_report": {
                    one["credit_report_id"]: [one["credit_score_id"]],
                    two["credit_report_id"]: [two["credit_score_id"]],
                },
            },
            UW1,
        ),
        "deny using the named and flagged reports",
    )
    c.ok(c.api.post(f"/decisions/{decision['decision_id']}/confirm-reasons", {}, UW2), "confirm denial reasons")
    result = determinations(c, app)["AR-17"]
    c.expect(result["outcome"] == "content_required", "AR-17 requires adverse-action content", result)
    detail = c.ok(c.api.get(f"/determinations/{result['determination_id']}", OFFICER), "read AR-17 evidence")
    c.expect(
        set(detail["details"]["credit_report_ids"]) == {one["credit_report_id"], two["credit_report_id"]},
        "AR-17 includes both the named report and the other consumer's flagged report",
        detail,
    )
    for recipient, own, other in ((first, "581", "716"), (second, "716", "581")):
        preview = c.ok(
            c.api.get(f"/applications/{app}/notices/N-01/preview?recipient_party_id={recipient}", OFFICER),
            "preview the recipient's notice",
        )
        content = preview["text"]
        c.expect(
            f"Credit score: {own}" in content and f"Credit score: {other}" not in content,
            "the notice contains only this consumer's used score",
            content,
        )
        c.expect("60 days" in content and "dispute" in content.lower(), "the notice gives the FCRA rights", content)
    sent = c.ok(
        c.api.post(f"/decisions/{decision['decision_id']}/notice", {"method": "in_person"}, OFFICER),
        "send the adverse-action notice",
    )
    notices = [
        c.ok(c.api.get(f"/communications/{identifier}", OFFICER), "read a sent adverse-action notice")
        for identifier in sent["communication_ids"]
    ]
    by_recipient = {item["recipient_party_id"]: item["content"] for item in notices}
    c.expect(
        "Credit score: 581" in by_recipient.get(first, "")
        and "Credit score: 716" not in by_recipient.get(first, "")
        and "Credit score: 716" in by_recipient.get(second, "")
        and "Credit score: 581" not in by_recipient.get(second, ""),
        "the sent notices preserve each consumer's score privacy",
        notices,
    )


@case("C9-SCORE-17", "A score disclosure can satisfy its duty before approval communication")
def score_before_approval_notice(c):
    set_clock(c, "2027-03-01")
    reports = {}

    def price(c, ids):
        report = reports["first"] = pull(c, ids["app"], ids["primary"])
        return {"used_credit_report_id": report["credit_report_id"], "used_credit_score_id": report["credit_score_id"]}

    ids = build_consumer_home(c, d.SORENSEN, before_pricing=price)
    app, request, party = ids["app"], ids["request"], ids["primary"]
    report = reports["first"]
    assign_originating_office(c, app)
    record(c, "collateral", ids["collateral"], {"attached_to_real_property": "Y"}, source="staff_observed")
    c.ok(c.api.post(f"/valuations/{ids['valuation']}/rely-on", {}, UW1), "rely on appraisal")
    to_underwriting(c, app)
    record_atr_review(c, app, request, ids["parties"], d.SORENSEN["terms"], d.SORENSEN["request"]["term_months"])
    decision = c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {"decision": "approve", "risk_rating": 3, "approved_terms": {request: d.SORENSEN["terms"]}},
            "u-appr1",
        ),
        "record approval without communicating it",
    )
    basis = c.ok(
        c.api.post(
            f"/applications/{app}/score-notice-basis",
            {
                "credit_request_id": request,
                "party_id": party,
                "evidence": {
                    "route": "d",
                    "report_id": report["credit_report_id"],
                    "score_id": report["credit_score_id"],
                    "provider": "Dewey, Scorem & Howe Credit Bureau",
                },
            },
            OFFICER,
        ),
        "record the section 609(g) score basis",
    )
    c.need(basis["basis"]["route"] == "n13_d", "the score disclosure route applies", basis)
    events = c.ok(c.api.get(f"/applications/{app}/events", OFFICER), "read pre-send events")["items"]
    c.expect(not any(e["event_type"] == "EV-11" for e in events), "approval was not communicated", events)
    sent = c.ok(
        c.api.post(
            f"/applications/{app}/notices/N-13/send",
            {"credit_request_id": request, "recipient_party_id": party, "method": "in_person"},
            OFFICER,
        ),
        "send the score disclosure before communicating approval",
    )
    communication = c.ok(c.api.get(f"/communications/{sent['communication_ids'][0]}", OFFICER), "read disclosure")
    c.expect(communication["notice_id"] == "N-13", "the sent notice is N-13", communication)
    rows = score_rows(c, app, "DL-30 score")
    c.expect(sum(row["status"] == "met" for row in rows) == 1, "the score duty is met before approval notice", rows)
    first_duty = next(row["deadline_id"] for row in rows if row["status"] == "met")
    c.expect(bool(decision["decision_id"]), "the approval is recorded separately", decision)
    record(
        c,
        "collateral",
        ids["collateral"],
        {"attached_to_real_property": "N"},
        source="staff_observed",
        reason="Correct the collateral attachment evidence.",
    )
    c.ok(
        c.api.post(
            f"/credit-requests/{request}/pricing",
            {
                "terms": {
                    "note_rate": d.SORENSEN["note_rate"],
                    "rate_type": "fixed",
                    "rate_set_date": "2027-03-01",
                    "used_credit_report_id": report["credit_report_id"],
                    "materially_less_favorable_terms": "Y",
                },
                "change_reason": "Correct the pricing evidence.",
            },
            OFFICER,
        ),
        "record materially less favorable pricing",
    )
    result = determinations(c, app)["AR-18"]
    c.need(result["outcome"] == "notice_required", "AR-18 now requires risk-based pricing notice", result)
    evidence = {"route": "n12", "report_id": report["credit_report_id"], "score_used": False}
    basis = c.ok(
        c.api.post(
            f"/applications/{app}/score-notice-basis",
            {"credit_request_id": request, "party_id": party, "evidence": evidence},
            OFFICER,
        ),
        "record report use without score use",
    )
    c.need(basis["basis"]["route"] == "n12_no_score", "the score-free N-12 route applies", basis)
    rows = score_rows(c, app, "DL-30")
    c.expect(any(row["status"] == "open" for row in rows), "the earlier N-13 does not satisfy the new N-12 duty", rows)
    prior = score_rows(c, app, "DL-30 score")
    c.expect(
        any(row["deadline_id"] == first_duty and row["status"] == "met" for row in prior),
        "the prior met disclosure and its occurrence remain in history",
        prior,
    )
    send = {"credit_request_id": request, "recipient_party_id": party, "method": "in_person"}
    early = c.api.post(f"/applications/{app}/notices/N-12/send", send, OFFICER)
    c.expect(early.status == 403, "N-12 is refused before approval is communicated", early.body)
    c.ok(
        c.api.post(f"/decisions/{decision['decision_id']}/notice", {"method": "in_person"}, OFFICER),
        "communicate approval",
    )
    sent = c.ok(c.api.post(f"/applications/{app}/notices/N-12/send", send, OFFICER), "send N-12 after communication")
    communication = c.ok(c.api.get(f"/communications/{sent['communication_ids'][0]}", OFFICER), "read N-12")
    c.expect(communication["notice_id"] == "N-12", "the second notice is N-12", communication)
    rows = score_rows(c, app, "DL-30")
    c.expect(any(row["status"] == "met" for row in rows), "the new N-12 duty is met by its own send", rows)


def two_consumer_approval(c, *, attached, both_reports):
    """Create an actual grant without communicating it, using only public operations."""
    import json

    reports = {}

    def price(c, ids):
        people = ids["parties"] if both_reports else ids["parties"][:1]
        for person in people:
            reports[person] = pull(c, ids["app"], person)
        first = reports[ids["primary"]]
        return {"used_credit_report_id": first["credit_report_id"], "used_credit_score_id": first["credit_score_id"]}

    ids = build_consumer_home(c, d.LINDQVIST, before_pricing=price)
    app, request = ids["app"], ids["request"]
    assign_originating_office(c, app)
    record(c, "collateral", ids["collateral"], {"attached_to_real_property": attached}, source="staff_observed")
    if attached == "N":
        c.ok(
            c.api.post(
                f"/credit-requests/{request}/pricing",
                {
                    "terms": {
                        "note_rate": d.LINDQVIST["note_rate"],
                        "rate_type": "fixed",
                        "rate_set_date": "2027-03-01",
                        "used_credit_report_id": reports[ids["primary"]]["credit_report_id"],
                        "materially_less_favorable_terms": "Y",
                    },
                    "change_reason": "Document materially less favorable terms.",
                },
                OFFICER,
            ),
            "record materially less favorable terms",
        )
    record(
        c,
        "application",
        app,
        {
            "joint_intent_evidence": json.dumps(
                {
                    "method": "signed_joint_application_form",
                    "date": "2027-03-01",
                    "applicant_party_ids": ids["parties"],
                    "reference": "Application-day joint statement",
                }
            )
        },
        source="document",
    )
    c.ok(c.api.post(f"/valuations/{ids['valuation']}/rely-on", {}, UW1), "rely on appraisal")
    to_underwriting(c, app)
    record_atr_review(c, app, request, ids["parties"], d.LINDQVIST["terms"], d.LINDQVIST["request"]["term_months"])
    decision = c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {"decision": "approve", "risk_rating": 3, "approved_terms": {request: d.LINDQVIST["terms"]}},
            "u-appr1",
        ),
        "record approval",
    )
    return ids, reports, decision


@case("C9-SCORE-04", "A no-score disclosure needs documented qualification")
def no_score_disclosure(c):
    set_clock(c, "2027-03-01")
    ids, reports, _ = two_consumer_approval(c, attached="Y", both_reports=False)
    app, request, party = ids["app"], ids["request"], ids["parties"][1]
    evidence = {
        "route": "f",
        "regular_scores": True,
        "regular_disclosures": True,
        "regular_agency": "Fictional Regular Agency",
        "regular_agency_no_score": True,
        "other_agency_score_obtained": False,
        "score_requested_at": "2027-03-01T08:00:00-06:00",
        "agency_responded_at": "2027-03-01T08:01:00-06:00",
    }
    url = f"/applications/{app}/score-notice-basis"

    def submit(values):
        return c.ok(
            c.api.post(url, {"credit_request_id": request, "party_id": party, "evidence": values}, OFFICER),
            "record no-score basis",
        )

    missing = dict(evidence)
    del missing["other_agency_score_obtained"]
    c.expect(submit(missing)["basis"]["route"] == "review", "missing other-agency evidence requires review")
    c.expect(
        submit({**evidence, "other_agency_score_obtained": True})["basis"]["route"] == "review",
        "another agency's score prevents this route",
    )
    resolved = submit(evidence)
    c.need(resolved["basis"]["route"] == "n13_f", "documented no-score evidence permits N-13(f)", resolved)
    body = {"credit_request_id": request, "recipient_party_id": party, "method": "in_person"}
    refused = c.api.post(f"/applications/{app}/notices/N-13/send", body, OFFICER)
    c.expect(refused.status == 403, "delivery after the agency response needs a promptness review", refused.body)
    submit({**evidence, "promptness_reviewed": True, "promptness_reviewed_for": "2027-03-01T09:00:00-06:00"})
    sent = c.ok(
        c.api.post(
            f"/applications/{app}/notices/N-13/send",
            body,
            OFFICER,
        ),
        "send the no-score disclosure",
    )
    item = c.ok(c.api.get(f"/communications/{sent['communication_ids'][0]}", OFFICER), "read the no-score disclosure")
    c.expect(
        item["notice_id"] == "N-13" and item["recipient_party_id"] == party,
        "N-13 belongs to the consumer without a score",
        item,
    )
    c.expect(
        "A credit score about you was not available from Fictional Regular Agency (fictional)." in item["content"]
        and "right to dispute" in item["content"],
        "the no-score notice names the agency and the dispute right",
        item["content"],
    )
    rows = score_rows(c, app, "DL-30 score")
    c.expect(
        sorted(row["status"] for row in rows if row["status"] in ("open", "met")) == ["met", "open"],
        "the other consumer's duty remains open",
        rows,
    )
    c.expect(len(reports) == 1, "only the first consumer has a pulled score", reports)


@case("C9-SCORE-03", "Same-address consumers can receive one score-free pricing notice")
def joint_score_free(c):
    set_clock(c, "2027-03-01")
    ids, reports, decision = two_consumer_approval(c, attached="N", both_reports=True)
    app, request = ids["app"], ids["request"]
    first, second = ids["parties"]
    c.need(determinations(c, app)["AR-18"]["outcome"] == "notice_required", "risk-based pricing notice is required")
    for party in (first, second):
        basis = c.ok(
            c.api.post(
                f"/applications/{app}/score-notice-basis",
                {
                    "credit_request_id": request,
                    "party_id": party,
                    "evidence": {"route": "n12", "report_id": reports[party]["credit_report_id"], "score_used": False},
                },
                OFFICER,
            ),
            "record report-only basis",
        )
        c.need(basis["basis"]["route"] == "n12_no_score", "the recipient has a score-free basis", basis)
    c.ok(
        c.api.post(f"/decisions/{decision['decision_id']}/notice", {"method": "in_person"}, OFFICER),
        "communicate approval",
    )
    scored = {
        "route": "n12",
        "report_id": reports[second]["credit_report_id"],
        "score_id": reports[second]["credit_score_id"],
        "score_used": True,
        "provider": "Dewey, Scorem & Howe Credit Bureau",
    }
    basis_url = f"/applications/{app}/score-notice-basis"
    c.ok(
        c.api.post(basis_url, {"credit_request_id": request, "party_id": second, "evidence": scored}, OFFICER),
        "record the second consumer's score use",
    )
    joint = {
        "credit_request_id": request,
        "recipient_party_id": first,
        "joint_recipient_party_id": second,
        "method": "in_person",
    }
    refusal = c.api.post(f"/applications/{app}/notices/N-12/send", joint, OFFICER)
    c.expect(refusal.status == 403, "a score-bearing notice cannot use the joint route", refusal.body)
    c.ok(
        c.api.post(
            basis_url,
            {
                "credit_request_id": request,
                "party_id": second,
                "evidence": {"route": "n12", "report_id": reports[second]["credit_report_id"], "score_used": False},
            },
            OFFICER,
        ),
        "restore the score-free basis",
    )
    sent = c.ok(
        c.api.post(
            f"/applications/{app}/notices/N-12/send",
            {
                "credit_request_id": request,
                "recipient_party_id": first,
                "joint_recipient_party_id": second,
                "method": "in_person",
            },
            OFFICER,
        ),
        "send the joint score-free N-12",
    )
    c.need(len(sent["communication_ids"]) == 2, "the act records a communication for each consumer", sent)
    items = [
        c.ok(c.api.get(f"/communications/{item}", OFFICER), "read each consumer's notice")
        for item in sent["communication_ids"]
    ]
    c.expect(
        {item["recipient_party_id"] for item in items} == {first, second}, "both consumers receive evidence", items
    )
    c.expect(items[0]["content"] == items[1]["content"], "the joint notices have identical content", items)
    c.expect(
        "RISK-BASED PRICING NOTICE" in items[0]["content"] and "right to dispute" in items[0]["content"],
        "the joint notice identifies the pricing notice and dispute right",
        items[0]["content"],
    )
    c.expect(
        "Credit score: 581" not in items[0]["content"] and "Credit score: 716" not in items[0]["content"],
        "neither score appears in the joint notice",
        items[0]["content"],
    )
    rows = score_rows(c, app, "DL-30")
    c.expect(sum(row["status"] == "met" for row in rows) == 2, "the joint act meets both consumer duties", rows)


@case("C9-SCORE-15", "A qualifying adverse notice ends its pricing duty and reversal reopens it")
def adverse_and_reversal(c):
    set_clock(c, "2027-03-01")
    reports = {}

    def price(c, ids):
        report = reports["first"] = pull(c, ids["app"], ids["primary"])
        return {"used_credit_report_id": report["credit_report_id"], "used_credit_score_id": report["credit_score_id"]}

    ids = build_consumer_home(c, d.SORENSEN, before_pricing=price)
    app = ids["app"]
    report = reports["first"]
    record(c, "collateral", ids["collateral"], {"attached_to_real_property": "Y"}, source="staff_observed")
    to_underwriting(c, app)
    result = c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {
                "decision": "deny",
                "risk_rating": 7,
                "reasons": ["credit_history"],
                "credit_report_ids": [report["credit_report_id"]],
                "credit_score_ids_by_report": {report["credit_report_id"]: [report["credit_score_id"]]},
            },
            UW1,
        ),
        "record a report-based denial",
    )
    before = score_rows(c, app, "DL-30 score")
    c.need(any(row["status"] == "open" for row in before), "denial alone leaves the score duty open", before)
    conditions = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read closing conditions")["conditions"]
    c.expect(
        any(row["deadline_rule_id"] == "DL-25" and row["state"] == "not_applicable" for row in conditions),
        "DL-25 ends after denial",
        conditions,
    )
    c.ok(c.api.post(f"/decisions/{result['decision_id']}/confirm-reasons", {}, UW2), "confirm denial reasons")
    c.ok(
        c.api.post(f"/decisions/{result['decision_id']}/notice", {"method": "in_person"}, OFFICER),
        "send the qualifying adverse notice",
    )
    closed = score_rows(c, app, "DL-30 score")
    c.expect(not any(row["status"] == "open" for row in closed), "the qualifying notice ends the score duty", closed)
    c.expect(
        any(row["status"] == "not_applicable" for row in closed), "the ended occurrence remains in history", closed
    )
    c.ok(
        c.api.post(f"/applications/{app}/decision/notice-receipt", {"received_on": "2027-03-01"}, OFFICER),
        "record receipt",
    )
    review = c.ok(
        c.api.post(f"/applications/{app}/review", {"received_on": "2027-03-01"}, OFFICER), "request credit review"
    )
    c.need(review["timely"] is True, "the request is timely", review)
    reversed_decision = c.ok(
        c.api.post(f"/applications/{app}/review/decision", {"upheld": False}, "u-appr1"), "reverse the denial"
    )
    reopened = score_rows(c, app, "DL-30 score")
    c.expect(any(row["status"] == "open" for row in reopened), "reversal opens a new score duty", reopened)
    c.expect(
        any(row["status"] == "not_applicable" for row in reopened), "reversal preserves the ended occurrence", reopened
    )
    c.expect(bool(reversed_decision), "the review decision was recorded", reversed_decision)


@case("C9-SCORE-TASK", "A qualifying notice ends an unresolved AR-18 task and reversal reopens it")
def adverse_task(c):
    set_clock(c, "2027-03-01")
    reports = {}

    def price(c, ids):
        report = reports["first"] = pull(c, ids["app"], ids["primary"])
        return {"used_credit_report_id": report["credit_report_id"], "used_credit_score_id": report["credit_score_id"]}

    ids = build_consumer_home(c, d.SORENSEN, before_pricing=price)
    app, request = ids["app"], ids["request"]
    report = reports["first"]
    record(c, "collateral", ids["collateral"], {"attached_to_real_property": "N"}, source="staff_observed")
    result = determinations(c, app)["AR-18"]
    c.need(result["outcome"] == "indeterminate", "unknown pricing terms leave AR-18 indeterminate", result)

    def active_tasks():
        items = c.ok(c.api.get(f"/applications/{app}/tasks", OFFICER), "read open tasks")["items"]
        return [item for item in items if item.get("ref") == f"AR-18:{request}" and item.get("status") == "open"]

    c.need(len(active_tasks()) == 1, "one AR-18 task is open")
    to_underwriting(c, app)
    decision = c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {
                "decision": "deny",
                "risk_rating": 7,
                "reasons": ["credit_history"],
                "credit_report_ids": [report["credit_report_id"]],
                "credit_score_ids_by_report": {report["credit_report_id"]: [report["credit_score_id"]]},
            },
            UW1,
        ),
        "record a report-based denial",
    )
    c.expect(len(active_tasks()) == 1, "denial alone leaves the AR-18 task open")
    c.ok(c.api.post(f"/decisions/{decision['decision_id']}/confirm-reasons", {}, UW2), "confirm denial reasons")
    c.ok(
        c.api.post(f"/decisions/{decision['decision_id']}/notice", {"method": "in_person"}, OFFICER),
        "send the qualifying adverse notice",
    )
    c.expect(not active_tasks(), "the qualifying notice closes the AR-18 task")
    c.ok(
        c.api.post(f"/applications/{app}/decision/notice-receipt", {"received_on": "2027-03-01"}, OFFICER),
        "record receipt",
    )
    c.ok(c.api.post(f"/applications/{app}/review", {"received_on": "2027-03-01"}, OFFICER), "request review")
    c.ok(c.api.post(f"/applications/{app}/review/decision", {"upheld": False}, "u-appr1"), "reverse denial")
    c.expect(len(active_tasks()) == 1, "reversal opens an unresolved AR-18 task")
