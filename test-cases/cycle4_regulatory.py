"""Disposable A16 cases. All interactions use the public HTTP harness."""

import json
from copy import deepcopy

from cases import case, ec02
from flows import add_party, build_business, build_consumer_home, child, determinations, outcomes, record, set_clock
from harness import APPRAISER, APPRAISER_PARTY, OFFICER, Case

import data as d

_persona_counter = 0


def _unique(persona):
    global _persona_counter
    _persona_counter += 1
    result = deepcopy(persona)
    parties = [item["party"] for item in result.get("borrowers", [])]
    if "entity" in result:
        parties.append(result["entity"]["party"])
    for index, party in enumerate(parties):
        party["legal_name"] = f"Cycle Four Applicant {_persona_counter} {index}"
        party["tax_id"] = f"950-{_persona_counter:02d}-{index + 1:04d}"
    return result


def rule_detail(c, app, rule_id, subject_id):
    summaries = c.ok(c.api.get(f"/applications/{app}/determinations", OFFICER), "list scoped determinations")["items"]
    summary = next(x for x in summaries if x["rule_id"] == rule_id and x["subject_id"] == subject_id)
    return c.ok(c.api.get(f"/determinations/{summary['determination_id']}", OFFICER), "read scoped determination")


@case("DC-F01", "HMDA agricultural property use is independent of personal credit purpose")
def finding_1(c: Case):
    set_clock(c, "2027-03-01")
    for use, expected in (("Y", "excluded"), ("Unknown", "indeterminate")):
        persona = _unique(d.LINDQVIST)
        persona["borrowers"] = persona["borrowers"][:1]
        persona["collateral"]["hmda_primary_agricultural_use"] = use
        ids = build_consumer_home(c, persona)
        determinations(c, ids["app"])
        hmda = rule_detail(c, ids["app"], "AR-08", ids["request"])
        c.expect(hmda["outcome"] == expected, f"HMDA use {use} gives {expected}", hmda)
        if use == "Y":
            c.expect(
                hmda["details"].get("exclusion_reason") == "agricultural_property",
                "property exclusion has correct basis",
                hmda,
            )
            reg_b = rule_detail(c, ids["app"], "AR-07", ids["request"])
            c.expect(
                reg_b["details"].get("appraisal_copies_required") is True,
                "Reg B appraisal copy remains required",
                reg_b,
            )
        else:
            c.expect(
                any("hmda_primary_agricultural_use" in x for x in hmda["missing_facts"]),
                "missing HMDA land use is identified",
                hmda,
            )


@case("DC-F06", "Empty intake cannot be marked complete")
def finding_6(c: Case):
    set_clock(c, "2027-03-01")
    app = c.ok(c.api.post("/applications", {"channel": "in_person"}, OFFICER), "create empty application")[
        "application_id"
    ]
    path = f"/applications/{app}/complete"
    no_both = c.api.post(path, {}, OFFICER)
    c.expect(
        no_both.status == 409 and no_both.error.get("code") == "workflow",
        "neither party nor credit request is refused",
        no_both.body,
    )
    person = _unique(d.LINDQVIST)["borrowers"][0]["party"]
    add_party(c, app, person, "applicant")
    one = c.api.post(path, {}, OFFICER)
    c.expect(
        one.status == 409 and one.error.get("code") == "workflow", "party without credit request is refused", one.body
    )
    body = {"facts": d.LINDQVIST["request"], "purposes": d.LINDQVIST["purposes"]}
    c.ok(c.api.post(f"/applications/{app}/credit-requests", body, OFFICER), "add credit request")
    events = c.ok(c.api.get(f"/applications/{app}/events", OFFICER), "read event history")["items"]
    c.expect(
        not any(e["event_type"] == "EV-03" for e in events),
        "separate TRID six-element receipt remains incomplete",
        events,
    )
    done = c.ok(c.api.post(path, {}, OFFICER), "mark application complete")
    c.expect(done["status"] == "underwriting", "one party plus one request permits underwriting", done)

    only_request = c.ok(c.api.post("/applications", {"channel": "in_person"}, OFFICER), "open a second application")[
        "application_id"
    ]
    c.ok(
        c.api.post(f"/applications/{only_request}/credit-requests", body, OFFICER),
        "record a request without an applicant",
    )
    refused = c.api.post(f"/applications/{only_request}/complete", {}, OFFICER)
    c.expect(
        refused.status == 409 and "party" in refused.error.get("message", ""),
        "completion identifies the missing party",
        refused.body,
    )


@case("DC-D02", "HPML status is independent of second-appraisal facts")
def decision_2(c: Case):
    original = d.CASTANEDA
    try:
        d.CASTANEDA = _unique(original)
        ec02(c)
    finally:
        d.CASTANEDA = original


@case("DC-D05", "Valuation classification and repayment-source uncertainty")
def decision_5(c: Case):
    set_clock(c, "2027-03-01")
    persona = _unique(d.LINDQVIST)
    persona["borrowers"] = persona["borrowers"][:1]
    consumer = build_consumer_home(c, persona, include_repayment_source=False)
    determinations(c, consumer["app"])
    appraisal = rule_detail(c, consumer["app"], "AR-13", consumer["link"])
    c.expect(
        appraisal["outcome"] == "appraisal_licensed_or_certified",
        "consumer 285,000 appraisal does not wait for source",
        appraisal,
    )
    c.expect(
        appraisal["details"].get("income_capacity_documentation_required") is None,
        "independent income duty remains unknown",
        appraisal,
    )
    business = build_business(c, {**_unique(d.ECKHOFF), "transaction_value": "285000.00"})
    record(
        c,
        "credit_request",
        business["request"],
        {
            "fca_business_loan_evidence": json.dumps(
                {"category": "farming_individual", "reference": "DC-D05 business loan record"}
            )
        },
        source="document",
    )
    record(
        c,
        "collateral_link",
        business["link"],
        {"appraisal_exemption_claimed": "business_loan_not_real_estate_dependent"},
        source="document",
    )
    # The rank-one repayment source exists but its real estate sale/rent dependence is unknown.
    record(
        c,
        "repayment_source",
        business["repayment_source"],
        {"depends_on_real_estate_sale": "Unknown", "depends_on_cash_rental_of_real_estate": "Unknown"},
        source="document",
    )
    determinations(c, business["app"])
    detail = rule_detail(c, business["app"], "AR-13", business["link"])
    c.expect(detail["outcome"] == "indeterminate", "claimed business exemption waits for repayment source", detail)


@case("DC-D06", "Purpose allocation change requires a named current analysis")
def decision_6(c: Case):
    set_clock(c, "2027-03-01")
    persona = _unique(d.OSTRANDER)
    persona["collateral"] = deepcopy(d.LINDQVIST["collateral"])
    ids = build_business(c, persona)
    app, req = ids["app"], ids["request"]
    record(c, "collateral", ids["collateral"], {"address": json.dumps(d.LINDQVIST["property_address"])})
    c.ok(
        c.api.post(
            f"/applications/{app}/parties",
            {"party_id": APPRAISER_PARTY, "role": "evaluator", "liability": "none", "signs_note": False},
            OFFICER,
        ),
        "link evaluator",
    )
    valuation = c.ok(
        c.api.post(f"/collateral/{ids['collateral']}/valuations", {"evaluator_party_id": APPRAISER_PARTY}, OFFICER),
        "order valuation",
    )["valuation_id"]
    c.ok(
        c.api.post(
            f"/valuations/{valuation}/complete",
            {
                "facts": {
                    "valuation_kind": "appraisal",
                    "value": "285000.00",
                    "value_basis": "as_is",
                    "effective_date": "2027-03-01",
                    "report_date": "2027-03-01",
                    "credential": "state_certified",
                    "independence_attestation": "true",
                    "no_target_value_certification": "true",
                }
            },
            APPRAISER,
        ),
        "complete valuation",
    )
    path = f"/credit-requests/{req}/purpose-analysis"
    c.ok(
        c.api.post(path, {"conclusion": "agricultural", "reasons": "The farm machinery is the primary use."}, OFFICER),
        "record original analysis",
    )
    initial_events = c.ok(c.api.get(f"/applications/{app}/events", OFFICER), "read original events")["items"]
    ev03_before = [(e["event_id"], e["occurred_at"]) for e in initial_events if e["event_type"] == "EV-03"]
    c.need(len(ev03_before) == 1, "the actual six-element application event exists", initial_events)
    purposes = ids["overview"]["credit_requests"][0]["purposes"]
    machine = next(x["purpose_allocation_id"] for x in purposes if x["use_of_proceeds"] == "machinery_equipment")
    family = next(x["purpose_allocation_id"] for x in purposes if x["use_of_proceeds"] == "family_living")
    record(c, "purpose_allocation", machine, {"amount": "30000.00"}, reason="Changed allocation")
    record(c, "purpose_allocation", family, {"amount": "90000.00"}, reason="Changed allocation")
    stale = outcomes(c, app)
    c.expect(
        stale.get("AR-01") == stale.get("AR-03") == "indeterminate",
        "both classifications await current analysis",
        stale,
    )
    tasks = c.ok(c.api.get(f"/applications/{app}/tasks", OFFICER), "read tasks")["items"]
    c.expect(
        any(x["kind"] == "review_purpose_analysis" and x["ref"] == f"AR-01:{req}" for x in tasks),
        "exact purpose task is open",
        tasks,
    )
    c.ok(
        c.api.post(path, {"conclusion": "consumer", "reasons": "Family living is the primary revised use."}, OFFICER),
        "record replacement analysis",
    )
    current = outcomes(c, app)
    c.expect(
        current.get("AR-01") == "consumer" and current.get("AR-03") == "covered",
        "revised analysis restores classifications",
        current,
    )
    tasks = c.ok(c.api.get(f"/applications/{app}/tasks", OFFICER), "read remaining tasks")["items"]
    c.expect(
        not any(x["kind"] == "review_purpose_analysis" and x["ref"] == f"AR-01:{req}" for x in tasks),
        "purpose review closes",
        tasks,
    )
    events = c.ok(c.api.get(f"/applications/{app}/events", OFFICER), "read final events")["items"]
    c.expect(
        [(e["event_id"], e["occurred_at"]) for e in events if e["event_type"] == "EV-03"] == ev03_before,
        "purpose edits do not reset EV-03",
        events,
    )


def _three_flood_buildings(c, order):
    persona = _unique(d.OYEN)
    persona["request"]["requested_amount"] = "150000.00"
    persona["terms"]["amount"] = "150000.00"
    persona["purposes"][0]["amount"] = "150000.00"
    persona["insurable_value"] = "100000.00"
    ids = build_consumer_home(c, persona)
    app, request = ids["app"], ids["request"]
    prefix = f"FLOOD-{request}-"
    record(
        c,
        "structure",
        ids["flood_structure"],
        {"residential_units": "1", "physical_building_id": prefix + order[0]},
        source="document",
    )
    buildings = [(prefix + order[0], ids["collateral"], ids["link"])]
    for label in order[1:]:
        added = c.ok(
            c.api.post(
                f"/credit-requests/{request}/collateral",
                {"collateral": deepcopy(persona["collateral"]), "link": {"lien_position": "1"}},
                OFFICER,
            ),
            "add flood collateral",
        )
        collateral, link = added["collateral_id"], added["collateral_link_id"]
        structure = child(
            c,
            "collateral",
            collateral,
            "structure",
            {
                "structure_kind": "building",
                "residential_use": "Y",
                "residential_units": "1",
                "insurable_value": "100000.00",
                "physical_building_id": prefix + label,
            },
            source="document",
        )
        document = c.ok(
            c.api.post(
                "/documents",
                {"document_type": "flood_determination_form", "source": "Fictional flood provider"},
                OFFICER,
            ),
            "record SFHDF",
        )["document_id"]
        child(
            c,
            "collateral",
            collateral,
            "flood_determination",
            {
                "structure_id": structure,
                "sfhdf_document_id": document,
                "determination_date": "2027-03-01",
                "vendor": "Fictional flood provider",
                "flood_zone": "ae",
                "in_sfha": "Y",
                "community_participates": "Y",
            },
            source="document",
        )
        buildings.append((prefix + label, collateral, link))
    determinations(c, app)
    details = [rule_detail(c, app, "AR-16", link) for _, _, link in buildings]
    return ids, buildings, details


@case("DC-F05", "Three flood buildings share one loan-level coverage total")
def finding_5(c: Case):
    set_clock(c, "2027-03-01")
    totals = []
    for order in (("A", "B", "C"), ("C", "B", "A")):
        ids, buildings, details = _three_flood_buildings(c, order)
        totals.append([x["details"].get("required_coverage") for x in details])
        c.expect(
            all(str(x["details"].get("required_coverage")) in ("150000.00", "150000") for x in details),
            "three 100,000 structures need 150,000 total",
            details,
        )
        before = c.ok(c.api.get(f"/applications/{ids['app']}/gates/G-05", OFFICER), "read gate without flood coverage")
        c.expect(
            "G05_FLOOD_COVERAGE_SHORT" in [item["code"] for item in before.get("blockers", [])],
            "uncovered structures produce a flood coverage blocker",
            before,
        )
        schedule = {key: "50000.00" for key, _, _ in buildings}
        child(
            c,
            "collateral",
            buildings[0][1],
            "insurance_policy",
            {
                "policy_kind": "nfip",
                "building_coverage": "150000.00",
                "building_allocations": json.dumps(schedule),
                "effective_date": "2027-01-01",
                "expiry_date": "2028-01-01",
            },
            source="document",
        )
        determinations(c, ids["app"])
        c.note(
            "Coverage assessment uses the explicit 50,000 per-building schedule; "
            "G-05 checks the current policy allocation."
        )
        gate = c.ok(c.api.get(f"/applications/{ids['app']}/gates/G-05", OFFICER), "read closing gate")
        blockers = [item["code"] for item in gate.get("blockers", [])]
        c.expect(
            "G05_FLOOD_COVERAGE_SHORT" not in blockers, "150,000 is distributed across all three buildings", blockers
        )
    c.expect(totals[0] == totals[1], "coverage total does not depend on link order", totals)


@case("DC-D08", "Flood escrow exceptions remain scoped to the eligible policy")
def decision_8(c: Case):
    set_clock(c, "2027-03-01")
    ids, buildings, _ = _three_flood_buildings(c, ("A", "B", "C"))
    group = child(
        c,
        "collateral",
        buildings[0][1],
        "insurance_policy",
        {
            "policy_kind": "nfip",
            "building_coverage": "50000.00",
            "building_allocations": json.dumps({buildings[0][0]: "50000.00"}),
            "flood_escrow_association_provider": "Y",
            "flood_escrow_common_expense": "Y",
            "effective_date": "2027-01-01",
            "expiry_date": "2028-01-01",
        },
        source="document",
    )
    borrower = child(
        c,
        "collateral",
        buildings[1][1],
        "insurance_policy",
        {
            "policy_kind": "nfip",
            "building_coverage": "100000.00",
            "building_allocations": json.dumps({buildings[1][0]: "50000.00", buildings[2][0]: "50000.00"}),
            "effective_date": "2027-01-01",
            "expiry_date": "2028-01-01",
        },
        source="document",
    )
    determinations(c, ids["app"])
    details = [rule_detail(c, ids["app"], "AR-16", link) for _, _, link in buildings]
    entries = [entry for item in details for entry in item["details"].get("escrow_policies", [])]
    group_entries = [entry for entry in entries if entry.get("policy_id") == group]
    borrower_entries = [entry for entry in entries if entry.get("policy_id") == borrower]
    c.expect(
        bool(group_entries)
        and all("association_policy" in entry.get("exception_bases", []) for entry in group_entries),
        "association-provided policy has its documented exception",
        entries,
    )
    c.expect(
        bool(borrower_entries) and all(entry.get("escrow_required") is True for entry in borrower_entries),
        "separate borrower policy remains subject to escrow",
        entries,
    )
    c.expect(
        any(item["details"].get("escrow_required") is True for item in details),
        "loan still has a required escrow",
        details,
    )
    record(
        c,
        "insurance_policy",
        group,
        {"flood_escrow_common_expense": "Unknown"},
        source="document",
        reason="Common expense not verified",
    )
    determinations(c, ids["app"])
    unknown = [rule_detail(c, ids["app"], "AR-16", link) for _, _, link in buildings]
    c.expect(
        any(item["details"].get("escrow_required") == "Unknown" for item in unknown),
        "unknown group evidence remains unknown",
        unknown,
    )


def _version(c, ids):
    events = c.ok(c.api.get(f"/applications/{ids['app']}/events", OFFICER), "read valuation versions")["items"]
    matches = [e for e in events if e["event_type"] == "EV-08" and e["payload"].get("valuation_id") == ids["valuation"]]
    return max(matches, key=lambda event: event["event_id"])["event_id"]


def _copy(c, ids, version, when, **additional):
    body = {
        "valuation_id": ids["valuation"],
        "version_event_id": version,
        "recipient_party_id": ids["primary"],
        "method": "in_person",
        "delivered_at": when,
        **additional,
    }
    return c.ok(c.api.post(f"/applications/{ids['app']}/valuation-copies", body, OFFICER), "record valuation copy")


def _gate_codes(c, ids):
    result = c.ok(
        c.api.get(f"/applications/{ids['app']}/gates/G-05?consummation_date=2027-03-10", OFFICER),
        "check scheduled closing",
    )
    return {item["code"] for item in result["blockers"]}


def _prompt_copy_target(c, ids, status):
    found = c.ok(c.api.get(f"/applications/{ids['app']}/deadlines", OFFICER), "read prompt-copy targets")
    rows = [row for row in found["internal_warnings"] if row["deadline_rule_id"] == "DL-14"]
    c.expect(
        len(rows) == 1
        and rows[0]["status"] == status
        and rows[0]["due_at"] == "2027-03-01"
        and "institution prompt-copy target" in rows[0]["note"],
        f"the same-day institutional copy target is {status}",
        rows,
    )


@case("DC-F02", "Valuation copy waivers and HPML timing remain independent")
def finding_2(c: Case):
    set_clock(c, "2027-03-01")
    late_person = _unique(d.LINDQVIST)
    late_person["borrowers"] = late_person["borrowers"][:1]
    late = build_consumer_home(c, late_person)
    late_version = _version(c, late)
    set_clock(c, "2027-03-09")
    c.ok(
        c.api.post(
            f"/applications/{late['app']}/valuation-waivers",
            {
                "applicant_party_id": late["primary"],
                "waived_at": "2027-03-09T09:00:00-06:00",
                "form": "written",
                "evidence": "Signed waiver",
                "affirmative": True,
                "version_event_id": late_version,
            },
            OFFICER,
        ),
        "record untimely waiver",
    )
    _copy(c, late, late_version, "2027-03-09T09:00:00-06:00")
    _prompt_copy_target(c, late, "missed")
    late_gate = c.ok(
        c.api.get(f"/applications/{late['app']}/gates/G-05?consummation_date=2027-03-10", OFFICER),
        "check late-waiver closing",
    )
    c.expect(
        any(
            item["code"] == "G05_BEFORE_EARLIEST_CONSUMMATION_DATE" and "2027-03-12" in item["text"]
            for item in late_gate["blockers"]
        ),
        "March 9 copy waits through March 12 despite March 9 waiver",
        late_gate,
    )
    set_clock(c, "2027-03-01")
    ordinary_person = _unique(d.LINDQVIST)
    ordinary_person["borrowers"] = ordinary_person["borrowers"][:1]
    ordinary = build_consumer_home(c, ordinary_person)
    old = _version(c, ordinary)
    _copy(c, ordinary, old, "2027-03-01T09:00:00-06:00")
    _prompt_copy_target(c, ordinary, "met")
    set_clock(c, "2027-03-08")
    # A separately recorded revision with no change to value or method.
    revision = c.api.post(
        f"/valuations/{ordinary['valuation']}/complete",
        {
            "facts": {
                "valuation_kind": "appraisal",
                "value": ordinary_person["appraisal"]["value"],
                "value_basis": "as_is",
                "effective_date": "2027-03-01",
                "report_date": "2027-03-01",
                "credential": "state_certified",
                "independence_attestation": "true",
                "no_target_value_certification": "true",
            }
        },
        APPRAISER,
    )
    c.expect(
        revision.status == 422
        and revision.error.get("code") == "invalid_fact"
        and "requires a revision" in revision.error.get("message", "")
        and "reason for the change" in revision.error.get("message", ""),
        "later appraisal completion exposes its missing change-reason contract",
        revision.body,
    )
    c.expect(_version(c, ordinary) == old, "refused revision creates no new EV-08")
    c.note(
        "A positive genuine later clerical revision is covered by controlled workflow tests; "
        "the public authoring operation cannot currently construct that evidence."
    )

    set_clock(c, "2027-03-01")
    hpml_person = _unique(d.CASTANEDA)
    hpml_person["borrowers"] = hpml_person["borrowers"][:1]
    hpml = build_consumer_home(c, hpml_person)
    first = _version(c, hpml)
    set_clock(c, "2027-03-02")
    c.ok(
        c.api.post(
            f"/applications/{hpml['app']}/valuation-waivers",
            {
                "applicant_party_id": hpml["primary"],
                "waived_at": "2027-03-02T09:00:00-06:00",
                "form": "written",
                "evidence": "Signed waiver",
                "affirmative": True,
            },
            OFFICER,
        ),
        "record timely waiver",
    )
    set_clock(c, "2027-03-09")
    _copy(c, hpml, first, "2027-03-09T09:00:00-06:00")
    codes = _gate_codes(c, hpml)
    c.expect("DL-14_NOT_MET" not in codes, "valid Reg B waiver is recognized", sorted(codes))
    c.expect("DL-16_NOT_MET" in codes, "HPML copy wait remains independently required", sorted(codes))
