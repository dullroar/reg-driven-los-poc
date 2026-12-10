"""Cycle 5 HVCRE reclassification through the published API."""

from cases import case
from flows import determinations, set_clock
from harness import APPR1, OFFICER, Case


def exercise_booked_hvcre_reclassification(c: Case, *, app, request, loan, collateral):
    """Reclassify the already booked case through the public API and compare its original snapshot."""
    snapshot_path = f"/loans/{loan}/snapshot"
    original = c.ok(c.api.get(snapshot_path, OFFICER), "read the original booked snapshot")
    determinations_at_booking = [
        d for d in original["content"]["determinations"] if d["rule_id"] == "AR-19" and d["subject_id"] == request
    ]
    c.need(
        len(determinations_at_booking) == 1 and determinations_at_booking[0]["outcome"] == "hvcre",
        "the original booked determination is HVCRE",
        determinations_at_booking,
    )
    c.need(
        str(original["content"]["loan"].get("risk_weight")) in ("150", "150.00"),
        "the original booked weight is 150 percent",
        original["content"]["loan"],
    )
    set_clock(c, "2027-06-01T09:00:00-05:00")
    documents = [
        c.ok(
            c.api.post("/documents", {"document_type": "other", "source": source}, OFFICER),
            "record supporting document",
        )["document_id"]
        for source in ("completion inspection", "property cash-flow analysis", "current loan exposure")
    ]
    base = {"credit_request_id": request, "collateral_id": collateral, "observed_at": "2027-05-31T08:00:00-05:00"}
    payload = {
        "collateral_id": collateral,
        "completion_evidence": {**base, "document_id": documents[0], "substantially_complete": True},
        "cash_flow_evidence": {
            **base,
            "document_id": documents[1],
            "supports_debt_service": True,
            "supports_expenses": True,
            "basis": "observed_property_cash_flow",
            "period_start": "2027-05-01",
            "period_end": "2027-05-31",
            "criterion_reference": "UW-2027",
            "criterion_version": "1",
        },
        "underwriting_criterion": {"reference": "UW-2027", "version": "1"},
        "current_exposure": {
            "loan_id": loan,
            "credit_request_id": request,
            "as_of": "2027-06-01",
            "outstanding_principal": "2000000.00",
            "undisbursed": "0.00",
            "document_id": documents[2],
        },
        "weight_basis": {
            "exposure_class": "ordinary_corporate",
            "other_subpart_d_treatment": False,
            "source": "Fictional corporate capital assessment",
            "as_of": "2027-06-01",
        },
    }
    endpoint = f"/credit-requests/{request}/hvcre-reclassification"
    incomplete = {**payload, "cash_flow_evidence": {**payload["cash_flow_evidence"], "supports_expenses": False}}
    c.refused(c.api.post(endpoint, incomplete, APPR1), "one unsupported finding does not reclassify", 422)
    event_path = f"/applications/{app}/events"
    preview = c.ok(c.api.get(event_path, OFFICER), "read event history after refusal")
    c.expect(not any(event["event_type"] == "EV-20" for event in preview["items"]), "refusal wrote no EV-20", preview)
    recorded = c.ok(c.api.post(endpoint, payload, APPR1), "record the supported reclassification")
    after = c.ok(c.api.get(snapshot_path, OFFICER), "read the same immutable snapshot")
    c.expect(after == original, "booking snapshot and original 150 percent remain unchanged", after)
    history = c.ok(
        c.api.get(f"/credit-requests/{request}/hvcre-reclassifications", OFFICER), "read current classification"
    )
    c.expect(
        len(history["items"]) == 1
        and history["items"][0]["current_outcome"] == "not_hvcre"
        and history["items"][0]["current_risk_weight_pct"] == "100",
        "the authorized record gives supported non-HVCRE and 100 percent",
        history,
    )
    events = c.ok(c.api.get(event_path, OFFICER), "read the authorized event and evidence")
    matched = [event for event in events["items"] if event["event_type"] == "EV-20"]
    c.expect(
        len(matched) == 1
        and matched[0]["recorded_by"] == APPR1
        and matched[0]["payload"]["credit_request_id"] == request
        and matched[0]["payload"]["reclassification_id"] == recorded["reclassification_id"]
        and set(matched[0]["evidence_document_ids"]) == set(documents),
        "EV-20 retains the approving actor, exact facility and all three evidence references",
        matched,
    )


@case("CB-05", "Eligible farm company commercial project through booking and reclassification")
def hvcre_project(c: Case):
    import copy

    from cases import record_ybs_scope
    from flows import assign_originating_office, build_business, clear_closing_gate, fund_and_book, record
    from harness import APPRAISER, APPRAISER_PARTY, CLOSER, UW1

    import data as d

    set_clock(c, "2027-03-01T09:00:00-06:00")
    persona = copy.deepcopy(d.HARTWIG)
    persona["entity"]["party"].update(legal_name="B07 Fictional Farm Storage LLC", tax_id="00-0007921")
    for i, owner in enumerate(persona["owners"]):
        owner["party"].update(legal_name=f"B07 Storage Owner {i + 1}", tax_id=f"000-00-79{i + 10:02d}")
    persona["request"].update(
        requested_amount="2000000.00",
        product_id="term_real_estate",
        term_months="24",
        adc_for_income_producing_property="Y",
        as_completed_value="4000000.00",
        borrower_contributed_capital="500000.00",
        ltv_within_supervisory_limit="Y",
        contribution_before_first_advance="Y",
        capital_retention_required_by_contract="Y",
    )
    persona["purposes"] = [
        {"use_of_proceeds": "construct_farm_improvements", "amount": "2000000.00", "purpose_class": "agricultural"}
    ]
    persona["collateral"] = {
        "collateral_type": "commercial_real_estate",
        "state": "IA",
        "county_fips": "19147",
        "has_structure": "N",
        "residential_units": "0",
        "income_producing": "N",
        "agricultural_land": "N",
    }
    persona["repayment"] = "Lease income generated by the completed cold storage project"
    persona["rental_dependent"] = "Y"
    persona["terms"]["amount"] = "2000000.00"
    persona["terms"]["payment_amount"] = "2200000.00"
    ids = build_business(c, persona)
    app, request = ids["app"], ids["request"]
    evaluator = c.ok(
        c.api.post(
            f"/applications/{app}/parties",
            {"party_id": APPRAISER_PARTY, "role": "evaluator", "liability": "none", "signs_note": False},
            OFFICER,
        ),
        "add independent evaluator",
    )["party_id"]
    valuation = c.ok(
        c.api.post(f"/collateral/{ids['collateral']}/valuations", {"evaluator_party_id": evaluator}, OFFICER),
        "order appraisal",
    )["valuation_id"]
    c.ok(
        c.api.post(
            f"/valuations/{valuation}/complete",
            {
                "facts": {
                    "valuation_kind": "appraisal",
                    "value": "4000000",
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
        "complete appraisal",
    )
    c.ok(c.api.post(f"/valuations/{valuation}/rely-on", {}, UW1), "rely on appraisal")
    assign_originating_office(c, app)
    c.ok(
        c.api.post(
            f"/credit-requests/{request}/classifications",
            {
                "classifications": {
                    "business_activity_class": {
                        "code": "farm_operation",
                        "source": "B07 fictional farm project plan",
                        "effective_date": "2027-03-01",
                    }
                }
            },
            OFFICER,
        ),
        "classify project",
    )
    record_ybs_scope(c, request, "producer", "production_intermediate_term", "included", "B07 farm producer project")
    for owner in ids["owners"]:
        record(c, "party", owner, {"produces_agricultural_products": "Y"})
    found = determinations(c, app)
    c.need(found.get("AR-19", {}).get("outcome") == "hvcre", "project has original HVCRE class", found.get("AR-19"))
    c.ok(c.api.post(f"/applications/{app}/complete", {}, OFFICER), "complete project application")
    c.ok(
        c.api.post(
            f"/applications/{app}/conditions",
            {"condition": "lending_limit_checked", "note": "B07 credit review"},
            OFFICER,
        ),
        "record lending limit review",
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
        "record underwriting",
    )
    c.ok(
        c.api.post(
            f"/applications/{app}/decision",
            {"decision": "approve", "risk_rating": 2, "approved_terms": {request: persona["terms"]}},
            APPR1,
        ),
        "approve",
    )
    c.ok(c.api.post(f"/applications/{app}/commitment/accept", {}, OFFICER), "accept commitment")
    c.ok(
        c.api.post(f"/credit-requests/{request}/executed-terms", {"terms": persona["terms"]}, CLOSER),
        "record executed terms",
    )
    notice = {"recipient_party_id": ids["primary"], "method": "in_person"}
    c.ok(c.api.post(f"/applications/{app}/notices/N-04/send", notice, OFFICER), "send EIR notice")
    clear_closing_gate(c, app, ids, notice)
    loan = fund_and_book(c, app, ids, persona)
    exercise_booked_hvcre_reclassification(c, app=app, request=request, loan=loan, collateral=ids["collateral"])
