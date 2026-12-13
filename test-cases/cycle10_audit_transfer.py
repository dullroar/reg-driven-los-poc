"""Cycle 10 synthetic cross-regime evidence checks through ordinary HTTP."""

from datetime import datetime

from cases import SHARED, case, hp01
from flows import build_consumer_home, determinations, set_clock
from harness import EXAM, OFFICER

import data


@case("C10-01", "A booked loan retains consistent request-scoped evidence")
def coherent_file(c):
    previous = SHARED.get("hp01_request")
    captured = {}

    def checkpoint(stage, case_context, ids, persona):
        if stage == "before_closing":
            set_clock(case_context, "2027-04-01T09:00:00-05:00")
        if stage == "after_closing":
            captured.update(ids)
        return False

    try:
        hp01(c, checkpoint=checkpoint)
    finally:
        if previous is None:
            SHARED.pop("hp01_request", None)
        else:
            SHARED["hp01_request"] = previous
    app, request = captured["app"], captured["request"]
    file = c.ok(c.api.get(f"/applications/{app}/compliance-file", EXAM), "read examiner evidence")
    audit = file["head"]["audit"]
    source = [
        item
        for item in audit["comparisons"]
        if item["check"] == "hpml_source_rate_spread" and item["credit_request_id"] == request
    ]
    c.need(
        len(source) == 1 and source[0]["status"] == "matched", "the request's pricing fact agrees with AR-05", source
    )
    c.expect(
        source[0]["fact_id"] == source[0]["source"]["fact_id"] and source[0]["source"]["recorded_at"],
        "comparison names the exact retained fact and its recording time",
        source,
    )
    lineage = c.ok(c.api.get(f"/lineage/{source[0]['hpml']['determination_id']}", EXAM), "read AR-05 lineage")
    facts = [fact for fact in lineage["facts"] if fact["fact_id"] == source[0]["source"]["fact_id"]]
    c.expect(
        len(facts) == 1
        and facts[0]["key"] == source[0]["source"]["fact_key"]
        and datetime.fromisoformat(facts[0]["collected_at"])
        == datetime.fromisoformat(source[0]["source"]["recorded_at"]),
        "independent lineage confirms the pricing fact identity and recorded time",
        facts,
    )
    rows = c.ok(c.api.get(f"/applications/{app}/determinations", OFFICER), "read scoped determinations")["items"]
    scoped = {row["rule_id"]: row["outcome"] for row in rows if row["subject_id"] == request}
    c.expect(
        scoped.get("AR-03") == "covered" and scoped.get("AR-05") in {"hpml", "not_hpml"},
        "Regulation Z coverage and HPML classification coexist for the same request",
        scoped,
    )
    ending = [
        item
        for item in audit["comparisons"]
        if item["check"] == "consummation_event_loan_time" and item["credit_request_id"] == request
    ]
    c.need(
        len(ending) == 1 and ending[0]["status"] == "matched",
        "actual consummation agrees with this loan's fact",
        ending,
    )
    match = ending[0]
    c.expect(
        bool(match["event"]["event_id"]) and bool(match["loan"]["fact_id"]) and bool(match["loan"]["loan_id"]),
        "both retained evidence identities are visible",
        ending,
    )
    c.expect(
        datetime.fromisoformat(match["event"]["value"]) == datetime.fromisoformat(match["loan"]["value"]),
        "both retained instants identify the same consummation",
        match,
    )
    c.expect(
        bool(match["event"]["recorded_at"]) and bool(match["loan"]["recorded_at"]),
        "event and fact retain their own recorded times",
        match,
    )
    c.expect(
        any(
            item["check"] == "hpml_hmda_rate_spread" and item["credit_request_id"] == request
            for item in audit["not_run"]
        ),
        "without a Q2 lock the cross-report comparison remains not run",
        audit["not_run"],
    )


@case("C10-02", "Missing evidence does not become a cross-regime conflict")
def incomplete_file(c):
    set_clock(c, "2027-03-01")
    ids = build_consumer_home(c, data.HALVORSON, include_repayment_source=False)
    app, request = ids["app"], ids["request"]
    determinations(c, app)
    file = c.ok(c.api.get(f"/applications/{app}/compliance-file", EXAM), "read the examiner file")
    audit = file["head"]["audit"]
    c.expect(
        any(
            item.get("check") == "consummation_event_loan_time" and item.get("credit_request_id") == request
            for item in audit["not_run"]
        ),
        "the unconsummated request has no consummation comparison",
        audit,
    )
    c.expect(
        any(
            item.get("check") == "hpml_hmda_rate_spread" and item.get("credit_request_id") == request
            for item in audit["not_run"]
        ),
        "no locked register row is not a conflict",
        audit,
    )
    c.expect(
        not any(item.get("status") == "conflict" for item in audit["comparisons"]),
        "the incomplete file is not called a comparison conflict",
        audit,
    )
    c.expect(
        any(
            item["rule_id"] == "AR-20"
            and item["subject_ref"] == f"credit_request:{request}"
            and f"credit_request:{request}:respa_transaction_basis" in item["missing_facts"]
            for item in audit["missing_evidence"]
        ),
        "the same request identifies its missing RESPA transaction basis",
        audit["missing_evidence"],
    )
