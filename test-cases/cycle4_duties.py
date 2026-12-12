"""Draft cycle 4 duty cases; HTTP-only independently stated oracles."""

import json

from cases import case, deny, record_ybs_scope, to_underwriting
from flows import (
    add_party,
    assign_originating_office,
    build_consumer_home,
    child,
    determinations,
    record,
    record_atr_review,
    set_clock,
)
from harness import OFFICER

import data as d


def legal(c, app, rule):
    data = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read legal deadlines")
    return [row for row in data["legal"] if row["deadline_rule_id"] == rule]


def check_ended_conditions(c, app, context):
    data = c.ok(c.api.get(f"/applications/{app}/deadlines", OFFICER), "read condition summaries")
    rows = {row["deadline_rule_id"]: row for row in data["conditions"]}
    for rule in ("DL-17", "DL-24", "DL-25", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34"):
        c.expect(
            rule in rows and rows[rule]["state"] == "not_applicable",
            f"{rule} future preclosing condition is not applicable after {context}",
            rows.get(rule),
        )


@case("DC-R13", "A second user can refuse an override without changing the determination")
def refusal_history(c):
    set_clock(c, "2027-03-01")
    app = build_consumer_home(c, d.SORENSEN)["app"]
    original = determinations(c, app)["AR-03"]
    determination_id = original["determination_id"]
    request = c.ok(
        c.api.post(
            f"/determinations/{determination_id}/override",
            {"outcome": "indeterminate", "reason": "Review the evidence."},
            OFFICER,
        ),
        "request an override",
    )["override_id"]
    refused_self = c.api.post(f"/overrides/{request}/refuse", {"reason": "Review."}, OFFICER)
    c.expect(refused_self.status == 403, "the requester cannot refuse the request", refused_self.body)
    refusal = c.ok(
        c.api.post(f"/overrides/{request}/refuse", {"reason": "Evidence is insufficient."}, "u-appr1"),
        "a second authorized user refuses the request",
    )
    c.expect(refusal["status"] == "refused", "the request is refused", refusal)
    approval = c.api.post(f"/overrides/{request}/approve", {}, "u-appr1")
    c.expect(approval.status == 403, "a refused request cannot be approved", approval.body)
    detail = c.ok(c.api.get(f"/determinations/{determination_id}", "u-exam"), "read the determination history")
    row = next(item for item in detail["overrides"] if item["override_id"] == request)
    c.expect(
        row["refusal_reason"] == "Evidence is insufficient."
        and row["refused_by"] == "u-appr1"
        and bool(row["refused_at"])
        and detail["effective_outcome"] == original["outcome"],
        "the reason, reviewer and time remain visible and the original outcome stays effective",
        detail,
    )


@case("DC-D03", "Joint application requires timely evidence before an offer")
def joint_intent(c):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.LINDQVIST)
    app = ids["app"]
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03?decision=approve", OFFICER), "check offer")
    c.expect(any("JOINT_INTENT" in b["code"] for b in gate["blockers"]), "missing joint intent blocks the offer", gate)
    set_clock(c, "2027-03-02")
    evidence = {
        "method": "signed_joint_application_form",
        "date": "2027-03-02",
        "applicant_party_ids": ids["parties"],
        "reference": "Documented later joint statement",
    }
    record(c, "application", app, {"joint_intent_evidence": json.dumps(evidence)}, source="document")
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03?decision=approve", OFFICER), "check later evidence")
    c.expect(
        any(b["code"] == "G03_JOINT_INTENT_LATE" for b in gate["blockers"]),
        "a later statement does not prove intent at application",
        gate,
    )
    evidence["date"] = "2027-03-01"
    evidence["reference"] = "Original application-day joint statement"
    record(
        c,
        "application",
        app,
        {"joint_intent_evidence": json.dumps(evidence)},
        source="document",
        reason="Record original application proof.",
    )
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-03?decision=approve", OFFICER), "check original evidence")
    c.expect(
        not any("JOINT_INTENT" in b["code"] for b in gate["blockers"]),
        "original evidence for both removes the joint blocker",
        gate,
    )
    joint_demo_exception(c)


@case("DC-D07", "Denial and withdrawal end future duties without erasing completed evidence")
def ended_duty(c):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.SORENSEN)
    app = ids["app"]
    before = legal(c, app, "DL-26")
    c.need(len(before) == 1 and before[0]["status"] == "open", "one unfulfilled building duty is open", before)
    withdrawn = c.ok(c.api.post(f"/applications/{app}/withdraw", {}, OFFICER), "withdraw the request")
    c.expect(withdrawn["status"] == "withdrawn", "application is withdrawn", withdrawn)
    after = legal(c, app, "DL-26")
    current = next((row for row in after if row["deadline_id"] == before[0]["deadline_id"]), None)
    c.expect(
        current is not None and current["status"] == "not_applicable",
        "future duty ends without deleting its row",
        after,
    )
    check_ended_conditions(c, app, "withdrawal")
    denied_flood_duties(c)


@case("DC-D10", "Shared costs and a second building preserve separate loan duties")
def recurrent_building(c):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.SORENSEN)
    app, collateral = ids["app"], ids["collateral"]
    initial = legal(c, app, "DL-26")
    c.need(len(initial) == 1 and initial[0]["status"] == "open", "one initial duty is open", initial)
    first = initial[0]
    body = {
        "deadline_id": first["deadline_id"],
        "flood_determination_id": ids["flood_form"],
        "evidence_document_id": ids["flood_document"],
    }
    event = c.ok(
        c.api.post(f"/applications/{app}/flood-determination-completions", body, OFFICER), "record first building form"
    )["event_id"]
    retained = legal(c, app, "DL-26")
    c.expect(
        retained[0]["status"] == "met" and retained[0]["satisfied_by_event_id"] == event,
        "the first occurrence is met by its evidence",
        retained,
    )
    building = child(
        c,
        "collateral",
        collateral,
        "structure",
        {
            "structure_kind": "building",
            "physical_building_id": "DC-D10-B",
            "residential_use": "Y",
            "detached_from_primary_residence": "N",
            "residential_units": "1",
            "insurable_value": "100000.00",
        },
        source="document",
    )
    c.ok(c.api.post(f"/applications/{app}/determinations/run", {}, OFFICER), "reassess buildings")
    after = legal(c, app, "DL-26")
    c.expect(
        next(row for row in after if row["deadline_id"] == first["deadline_id"])["satisfied_by_event_id"] == event,
        "first evidence remains unchanged",
        after,
    )
    fresh = [row for row in after if row["deadline_id"] != first["deadline_id"]]
    c.need(len(fresh) == 1 and fresh[0]["status"] == "open", "second building has its own open duty", fresh)
    for _ in range(10):
        c.ok(c.api.post(f"/applications/{app}/determinations/run", {}, OFFICER), "repeat determination")
    c.expect(
        {row["deadline_id"] for row in legal(c, app, "DL-26")} == {first["deadline_id"], fresh[0]["deadline_id"]},
        "ten runs leave occurrence identities unchanged",
    )
    wrong = c.api.post(
        f"/applications/{app}/flood-determination-completions",
        {**body, "deadline_id": fresh[0]["deadline_id"]},
        OFFICER,
    )
    c.expect(wrong.status != 200, "first building's form cannot complete the second duty", wrong.body)
    document = c.ok(
        c.api.post(
            "/documents", {"document_type": "flood_determination_form", "source": "Fictional flood provider"}, OFFICER
        ),
        "record second form document",
    )["document_id"]
    form = child(
        c,
        "collateral",
        collateral,
        "flood_determination",
        {"structure_id": building, "sfhdf_document_id": document, "in_sfha": "N", "determination_date": "2027-03-01"},
        source="document",
    )
    c.ok(c.api.post(f"/applications/{app}/determinations/run", {}, OFFICER), "assess second form")
    response = c.ok(
        c.api.post(
            f"/applications/{app}/flood-determination-completions",
            {"deadline_id": fresh[0]["deadline_id"], "flood_determination_id": form, "evidence_document_id": document},
            OFFICER,
        ),
        "complete the second duty",
    )
    final = legal(c, app, "DL-26")
    c.expect(
        next(row for row in final if row["deadline_id"] == fresh[0]["deadline_id"])["satisfied_by_event_id"]
        == response["event_id"],
        "second form meets only its duty",
        final,
    )
    from cycle4_shared_costs import assert_shared_costs

    assert_shared_costs(c)


@case("DC-F04", "FCA rights remain applicable to a consumer producer without EIR")
def rights_without_eir(c):
    from cases import mark_is
    from harness import UW2

    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.SORENSEN)
    app, request, party = ids["app"], ids["request"], ids["primary"]
    record(
        c,
        "party",
        party,
        {"owns_agricultural_land": "Y"},
        source="document",
        reason="Document the agricultural property.",
    )
    record(c, "credit_request", request, {"fca_lending_authority": "producer"}, source="document")
    decisions = determinations(c, app)
    c.expect(
        decisions.get("AR-01", {}).get("outcome") == "consumer", "purpose remains consumer", decisions.get("AR-01")
    )
    c.expect(
        decisions.get("AR-09", {}).get("outcome") == "not_required", "FCA EIR is not required", decisions.get("AR-09")
    )
    c.expect(
        decisions.get("AR-10", {}).get("outcome") == "farmer_rancher_aquatic",
        "applicant qualifies as a producer",
        decisions.get("AR-10"),
    )
    to_underwriting(c, app)
    set_clock(c, "2027-04-01")
    decision = deny(c, app)
    row = legal(c, app, "DL-18")
    c.need(len(row) == 1 and row[0]["status"] == "open", "written decision notice is due", row)
    c.expect(row[0]["due_at"] == "2027-03-31", "application-date notice cap is March 31", row)
    set_clock(c, "2027-05-02")
    c.ok(c.api.post("/jobs/daily", {}, "u-admin"), "run daily deadline checks")
    row = legal(c, app, "DL-18")
    c.expect(row[0]["status"] == "missed", "unsent written decision notice is missed", row)
    mark_is(c, app, "fca_borrower_rights", "out_of_compliance", "missed covered notice is not marked inapplicable")
    c.ok(c.api.post(f"/decisions/{decision['decision_id']}/confirm-reasons", {}, UW2), "confirm the denial reasons")
    c.ok(
        c.api.post(f"/decisions/{decision['decision_id']}/notice", {"method": "us_mail"}, OFFICER),
        "send the written decision notice",
    )
    c.expect(not legal(c, app, "DL-19"), "sending alone does not start the applicant review clock")
    c.ok(
        c.api.post(f"/applications/{app}/decision/notice-receipt", {"received_on": "2027-05-02"}, OFFICER),
        "record actual receipt",
    )
    review = legal(c, app, "DL-19")
    c.expect(
        len(review) == 1 and review[0]["due_at"] == "2027-06-01",
        "actual May 2 receipt starts 30-day review window",
        review,
    )


@case("DC-F03", "Individual score notices remain scoped to consumer and credit request")
def score_notice_scope(c):
    set_clock(c, "2027-03-01")
    reports = {}

    def pull_before_pricing(c, ids):
        for person in ids["parties"]:
            reports[person] = c.ok(
                c.api.post(
                    f"/parties/{person}/credit-reports/pull",
                    {"permissible_purpose": "credit_transaction", "application_id": ids["app"]},
                    OFFICER,
                ),
                "pull this consumer's report",
            )
        first = reports[ids["primary"]]
        return {"used_credit_report_id": first["credit_report_id"], "used_credit_score_id": first["credit_score_id"]}

    ids = build_consumer_home(c, d.LINDQVIST, before_pricing=pull_before_pricing)
    app, request = ids["app"], ids["request"]
    assign_originating_office(c, app)
    record(c, "collateral", ids["collateral"], {"attached_to_real_property": "Y"}, source="staff_observed")
    first, second = ids["parties"]
    c.need(reports[first]["score"] != reports[second]["score"], "consumers have different scores", reports)
    second_request = c.ok(
        c.api.post(
            f"/applications/{app}/credit-requests",
            {"facts": d.LINDQVIST["request"], "purposes": d.LINDQVIST["purposes"]},
            OFFICER,
        ),
        "add a second consumer credit request",
    )["credit_request_id"]
    second_collateral = c.ok(
        c.api.post(
            f"/credit-requests/{second_request}/collateral",
            {
                "collateral": {**d.LINDQVIST["collateral"], "attached_to_real_property": "Y"},
                "link": {"lien_position": "1"},
            },
            OFFICER,
        ),
        "add the second secured property",
    )["collateral_id"]
    c.ok(
        c.api.post(
            f"/credit-requests/{second_request}/pricing",
            {
                "terms": {
                    "note_rate": d.LINDQVIST["note_rate"],
                    "rate_type": "fixed",
                    "rate_set_date": "2027-03-01",
                    "used_credit_report_id": reports[first]["credit_report_id"],
                    "used_credit_score_id": reports[first]["credit_score_id"],
                }
            },
            OFFICER,
        ),
        "price the second request",
    )
    second_valuation = c.ok(
        c.api.post(f"/collateral/{second_collateral}/valuations", {"evaluator_party_id": ids["evaluator"]}, OFFICER),
        "order the second appraisal",
    )["valuation_id"]
    c.ok(
        c.api.post(
            f"/valuations/{second_valuation}/complete",
            {
                "facts": {
                    "valuation_kind": "appraisal",
                    "value": d.LINDQVIST["appraisal"]["value"],
                    "value_basis": "as_is",
                    "effective_date": "2027-03-01",
                    "report_date": "2027-03-01",
                    "credential": d.LINDQVIST["appraisal"]["credential"],
                    "independence_attestation": "true",
                    "no_target_value_certification": "true",
                }
            },
            "u-appraiser",
        ),
        "complete the second appraisal",
    )
    c.ok(c.api.post(f"/valuations/{second_valuation}/rely-on", {}, "u-uw1"), "rely on second appraisal")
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
    c.ok(c.api.post(f"/valuations/{ids['valuation']}/rely-on", {}, "u-uw1"), "rely on appraisal")
    to_underwriting(c, app)
    for reviewed_request in (request, second_request):
        record_atr_review(
            c, app, reviewed_request, ids["parties"], d.LINDQVIST["terms"], d.LINDQVIST["request"]["term_months"]
        )
    approved = c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {
                "decision": "approve",
                "risk_rating": 3,
                "approved_terms": {request: d.LINDQVIST["terms"], second_request: d.LINDQVIST["terms"]},
            },
            "u-appr1",
        ),
        "record the approval",
    )
    c.ok(
        c.api.post(f"/decisions/{approved['decision_id']}/notice", {"method": "in_person"}, OFFICER),
        "communicate the approval",
    )
    for party in (first, second):
        report = reports[party]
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
            "record the consumer-specific score evidence",
        )
        c.expect(basis["basis"]["route"] == "n13_d", "known score has combined disclosure route", basis)
    for party in (first, second):
        report = reports[party]
        basis = c.ok(
            c.api.post(
                f"/applications/{app}/score-notice-basis",
                {
                    "credit_request_id": second_request,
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
            "record the second request's consumer-specific score evidence",
        )
        c.expect(basis["basis"]["route"] == "n13_d", "second request has supported individual route", basis)
    wrong = c.api.post(
        f"/applications/{app}/score-notice-basis",
        {
            "credit_request_id": request,
            "party_id": second,
            "evidence": {
                "route": "d",
                "report_id": reports[first]["credit_report_id"],
                "score_id": reports[first]["credit_score_id"],
                "provider": "Dewey, Scorem & Howe Credit Bureau",
            },
        },
        OFFICER,
    )
    c.expect(wrong.status == 422, "a consumer cannot claim another consumer's report", wrong.body)
    sent = c.ok(
        c.api.post(
            f"/applications/{app}/notices/N-13/send",
            {"credit_request_id": request, "recipient_party_id": first, "method": "in_person"},
            OFFICER,
        ),
        "send the first consumer's notice",
    )
    item = c.ok(c.api.get(f"/communications/{sent['communication_ids'][0]}", OFFICER), "read first disclosure")
    c.expect(
        str(reports[first]["score"]) in item["content"] and str(reports[second]["score"]) not in item["content"],
        "first disclosure has only the first score",
        item["content"],
    )
    outstanding = legal(c, app, "DL-30 score")
    current = [row for row in outstanding if row["status"] in ("open", "met")]
    c.expect(
        sorted(row["status"] for row in current) == ["met", "open", "open", "open"],
        "one duty is met and three other consumer/request duties remain open",
        outstanding,
    )
    c.expect(
        sorted(row["status"] for row in current if row["subject_id"] == request) == ["met", "open"]
        and sorted(row["status"] for row in current if row["subject_id"] == second_request) == ["open", "open"],
        "the second credit request remains entirely open",
        current,
    )
    sent2 = c.ok(
        c.api.post(
            f"/applications/{app}/notices/N-13/send",
            {"credit_request_id": request, "recipient_party_id": second, "method": "in_person"},
            OFFICER,
        ),
        "send the second consumer's notice",
    )
    second_text = c.ok(
        c.api.get(f"/communications/{sent2['communication_ids'][0]}", OFFICER), "read second disclosure"
    )["content"]
    c.expect(
        str(reports[second]["score"]) in second_text and str(reports[first]["score"]) not in second_text,
        "second disclosure has only the second score",
        second_text,
    )
    after_first_request = [row for row in legal(c, app, "DL-30 score") if row["status"] in ("open", "met")]
    c.expect(
        sorted(row["status"] for row in after_first_request) == ["met", "met", "open", "open"],
        "both second-request duties remain open after first-request sends",
        after_first_request,
    )
    for party in (first, second):
        c.ok(
            c.api.post(
                f"/applications/{app}/notices/N-13/send",
                {"credit_request_id": second_request, "recipient_party_id": party, "method": "in_person"},
                OFFICER,
            ),
            "send the second request's individual notice",
        )
    final = [row for row in legal(c, app, "DL-30 score") if row["status"] in ("open", "met")]
    c.expect(
        len(final) == 4 and all(row["status"] == "met" for row in final),
        "four individual request/consumer duties are met by their own sends",
        final,
    )


@case("DC-D09", "Consumer-producer YBS, report receipt and scoped reasons completion")
def ybs_consumer_producer(c):
    from copy import deepcopy

    set_clock(c, "2027-03-01")
    persona = deepcopy(d.SORENSEN)
    persona["borrowers"][0]["party"]["date_of_birth"] = "1995-01-01"
    ids = build_consumer_home(c, persona)
    app, request, party = ids["app"], ids["request"], ids["primary"]
    record(
        c,
        "party",
        party,
        {"owns_agricultural_land": "Y", "year_began_farming": "2020"},
        source="document",
        reason="Document the applicant's agricultural land.",
    )
    statement = child(
        c,
        "party",
        party,
        "financial_statement",
        {"statement_type": "tax_return", "period_start": "2027-01-01", "period_end": "2027-02-28", "basis": "cash"},
        source="document",
    )
    child(
        c,
        "financial_statement",
        statement,
        "income_line",
        {
            "source_category": "farm_income",
            "amount": "120000.00",
            "agricultural": "true",
            "recurring": "true",
            "ownership_share_pct": "1.0",
        },
        source="document",
    )
    record_ybs_scope(
        c,
        request,
        "producer",
        "production_intermediate_term",
        "included",
        "Fictional producer authority and 2027 filing basis",
    )
    found = determinations(c, app)
    c.expect(
        found.get("AR-01", {}).get("outcome") == "consumer", "consumer purpose remains consumer", found.get("AR-01")
    )
    ybs = found.get("AR-14", {})
    detail = c.ok(c.api.get(f"/determinations/{ybs['determination_id']}", OFFICER), "read YBS scope and flags")
    c.expect(
        ybs.get("outcome") == "ybs"
        and detail["details"].get("scope_status") == "included"
        and detail["details"].get("young") is True,
        "documented young producer is included despite consumer purpose",
        detail,
    )
    report = c.ok(
        c.api.post(
            f"/parties/{party}/credit-reports/pull",
            {"application_id": app, "permissible_purpose": "credit_transaction"},
            OFFICER,
        ),
        "receive a fictional credit report",
    )
    events = c.ok(c.api.get(f"/applications/{app}/events", OFFICER), "read receipt events")["items"]
    received = [
        e
        for e in events
        if e["event_type"] == "credit_report_received"
        and e["payload"].get("credit_report_id") == report["credit_report_id"]
    ]
    c.expect(
        len(received) == 1
        and received[0]["payload"].get("party_id") == party
        and received[0]["payload"].get("source") == "third_party"
        and received[0]["recorded_by"] == OFFICER,
        "report receipt belongs to this application and consumer",
        received,
    )
    c.expect(
        received and "score" not in received[0]["payload"] and "tax_id" not in received[0]["payload"],
        "receipt event contains no score or tax ID",
        received,
    )
    record(
        c,
        "credit_report",
        report["credit_report_id"],
        {"used_in_decision": "false"},
        source="staff_observed",
        reason="This report was not used for the decision.",
    )
    to_underwriting(c, app)
    c.ok(
        c.api.post(
            f"/applications/{app}/underwriting/narrative",
            {"credit_narrative": "The documented cash flow supports this review."},
            "u-uw1",
        ),
        "record the analyst's narrative",
    )
    history = c.ok(
        c.api.get(f"/entities/application/{app}/facts/credit_narrative/history", "u-uw1"),
        "read the narrative history",
    )["items"]
    c.expect(
        history[-1]["source"] == "staff_observed" and history[-1]["collected_by"] == "u-uw1",
        "the narrative records the analyst as its staff source",
        history,
    )
    decision = deny(c, app)
    copied = c.ok(
        c.api.get(f"/entities/credit_decision/{decision['decision_id']}/facts/credit_narrative/history", "u-uw1"),
        "read the decision narrative history",
    )["items"]
    c.expect(
        copied[-1]["value"] == "The documented cash flow supports this review."
        and copied[-1]["collected_by"] == "u-uw1",
        "the decision retains the draft and its analyst",
        copied,
    )
    replacement_person = d.SORENSEN["borrowers"][0]["party"].copy()
    replacement_person.update(legal_name="Fictional Narrative Review", tax_id="960-19-0001")
    replacement_app = c.ok(c.api.post("/applications", {"channel": "in_person"}, OFFICER), "create second intake")[
        "application_id"
    ]
    add_party(c, replacement_app, replacement_person, "applicant")
    c.ok(
        c.api.post(
            f"/applications/{replacement_app}/credit-requests",
            {"facts": d.SORENSEN["request"], "purposes": d.SORENSEN["purposes"]},
            OFFICER,
        ),
        "record the second credit request",
    )
    to_underwriting(c, replacement_app)
    c.ok(
        c.api.post(
            f"/applications/{replacement_app}/underwriting/narrative",
            {"credit_narrative": "Original analyst narrative."},
            "u-uw1",
        ),
        "record the second draft",
    )
    replacement = deny(c, replacement_app, narrative="Replacement written by the approver.")
    updated = c.ok(
        c.api.get(f"/entities/credit_decision/{replacement['decision_id']}/facts/credit_narrative/history", "u-uw1"),
        "read the replacement narrative history",
    )["items"]
    c.expect(
        updated[-1]["value"] == "Replacement written by the approver."
        and updated[-1]["source"] == "staff_observed"
        and updated[-1]["collected_by"] == "u-appr1",
        "the replacement records the decider as its staff source",
        updated,
    )
    c.ok(
        c.api.post(f"/decisions/{decision['decision_id']}/confirm-reasons", {}, "u-uw2"),
        "an independent reviewer confirms the denial reasons",
    )
    c.ok(
        c.api.post(f"/decisions/{decision['decision_id']}/notice", {"method": "in_person"}, OFFICER),
        "communicate the denial",
    )
    events = c.ok(c.api.get(f"/applications/{app}/events", OFFICER), "read decision notice event")["items"]
    notice = next(event for event in events if event["event_type"] == "EV-11")
    set_clock(c, "2027-03-02")
    requested = c.ok(
        c.api.post(
            f"/applications/{app}/review/reasons-requested",
            {
                "notice_event_id": notice["event_id"],
                "party_id": party,
                "requested_on": "2027-03-02",
                "evidence_reference": "Fictional written request",
            },
            OFFICER,
        ),
        "record the applicant's reasons request",
    )
    matches = [row for row in legal(c, app, "DL-11") if row["trigger_event_id"] == requested["event_id"]]
    c.need(
        len(matches) == 1 and matches[0]["due_at"] == "2027-04-01",
        "request opens the exact 30-day reasons deadline",
        matches,
    )
    set_clock(c, "2027-03-03")
    delivered = c.ok(
        c.api.post(
            f"/applications/{app}/review/reasons-delivered",
            {
                "deadline_id": matches[0]["deadline_id"],
                "delivered_on": "2027-03-03",
                "evidence_reference": "Fictional written delivery proof",
            },
            OFFICER,
        ),
        "record delivery of the reasons",
    )
    final = next(row for row in legal(c, app, "DL-11") if row["deadline_id"] == matches[0]["deadline_id"])
    c.expect(
        final["status"] == "met" and final["satisfied_by_event_id"] == delivered["event_id"],
        "actual reasons delivery completes its own deadline",
        final,
    )


def joint_demo_exception(c):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.LINDQVIST)
    app, request = ids["app"], ids["request"]
    assign_originating_office(c, app)
    set_clock(c, "2027-03-02")
    evidence = {
        "method": "signed_joint_application_form",
        "date": "2027-03-02",
        "applicant_party_ids": ids["parties"],
        "reference": "A later signed statement",
    }
    record(c, "application", app, {"joint_intent_evidence": json.dumps(evidence)}, source="document")
    found = determinations(c, app)
    item = found.get("G-03", {})
    c.need(item.get("outcome") == "late_joint_intent", "actual intent remains late", item)
    proposed = c.ok(
        c.api.post(
            f"/determinations/{item['determination_id']}/override",
            {"outcome": "late_demo_exception", "reason": "Demonstration exception for later evidence."},
            OFFICER,
        ),
        "request the bounded exception",
    )
    c.ok(
        c.api.post(f"/overrides/{proposed['override_id']}/approve", {}, "u-appr1"),
        "independent reviewer approves exception",
    )
    detail = c.ok(
        c.api.get(f"/determinations/{item['determination_id']}", OFFICER), "read actual and effective outcomes"
    )
    c.expect(
        detail["outcome"] == "late_joint_intent" and detail["effective_outcome"] == "late_demo_exception",
        "exception preserves the actual late outcome",
        detail,
    )
    c.ok(c.api.post(f"/valuations/{ids['valuation']}/rely-on", {}, "u-uw1"), "rely on appraisal")
    to_underwriting(c, app)
    record_atr_review(c, app, request, ids["parties"], d.LINDQVIST["terms"], d.LINDQVIST["request"]["term_months"])
    result = c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {"decision": "approve", "risk_rating": 3, "approved_terms": {request: d.LINDQVIST["terms"]}},
            "u-appr1",
        ),
        "record the demonstration offer",
    )
    c.expect(result["status"] == "approved", "the bounded decision exception permits the offer", result)
    gate = c.ok(c.api.get(f"/applications/{app}/gates/G-05", OFFICER), "check closing")
    c.expect(
        any(b["code"] == "G05_JOINT_INTENT_EVIDENCE_MISSING" for b in gate["blockers"]),
        "the exception does not supply required closing evidence",
        gate,
    )


def denied_flood_duties(c):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, d.OYEN)
    app = ids["app"]
    before26 = legal(c, app, "DL-26")
    before28 = legal(c, app, "DL-28")
    c.need(len(before26) == 1 and before26[0]["status"] == "open", "flood determination duty begins open", before26)
    c.need(
        len(before28) == 1 and before28[0]["status"] == "open",
        "designated-building coverage duty begins open",
        before28,
    )
    event = c.ok(
        c.api.post(
            f"/applications/{app}/flood-determination-completions",
            {
                "deadline_id": before26[0]["deadline_id"],
                "flood_determination_id": ids["flood_form"],
                "evidence_document_id": ids["flood_document"],
            },
            OFFICER,
        ),
        "complete determination on its form",
    )["event_id"]
    to_underwriting(c, app)
    decided = deny(c, app)
    c.expect(decided["status"] == "denied", "decision is denied", decided)
    after26 = legal(c, app, "DL-26")
    saved = next((row for row in after26 if row["deadline_id"] == before26[0]["deadline_id"]), {})
    c.expect(
        saved.get("status") == "met" and saved.get("satisfied_by_event_id") == event,
        "prior completed determination is preserved",
        after26,
    )
    after28 = legal(c, app, "DL-28")
    saved28 = next((row for row in after28 if row["deadline_id"] == before28[0]["deadline_id"]), {})
    c.expect(saved28.get("status") == "not_applicable", "unfulfilled future coverage duty ends after denial", after28)
    check_ended_conditions(c, app, "denial")
