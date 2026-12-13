"""The valuation operations over HTTP, with no screen."""

import pytest

import los.services.valuation  # noqa: F401 - registers the loaders before the fixture loads the data

OFFICER = "u-officer"

COLLATERAL = "/collateral/s01-col-1/valuations"


def order(api, evaluator: str = "inst-party-appraiser") -> str:
    response = api.post(COLLATERAL, {"evaluator_party_id": evaluator}, OFFICER)
    assert response.status_code == 200, response.text
    return response.json()["valuation_id"]


@pytest.mark.operation("valuations.order", "valuations.complete", "valuations.rely_on")
def test_order_complete_and_rely_on(api):
    first = order(api)
    second = order(api)
    facts = {
        "value": "275000.00",
        "valuation_kind": "appraisal",
        "report_date": "2027-03-01",
        "credential": "state_certified",
        "independence_attestation": "true",
        "no_target_value_certification": "true",
    }
    done = api.post(f"/valuations/{first}/complete", {"facts": facts}, "u-appraiser")
    assert done.status_code == 200, done.text
    facts = api.get(f"/entities/valuation/{first}/facts", OFFICER).json()["facts"]
    assert facts["value"]["value"] == "275000.00"
    assert facts["completed_at"]["value"]

    assert api.post(f"/valuations/{first}/rely-on", {}, "u-uw1").status_code == 200
    assert api.post(f"/valuations/{second}/rely-on", {}, "u-uw1").status_code == 200
    relied = api.get(f"/entities/valuation/{first}/facts", OFFICER).json()["facts"]["relied_on_for_decision"]
    assert relied["value"] is False
    latest = api.get(f"/entities/valuation/{second}/facts", OFFICER).json()["facts"]["relied_on_for_decision"]
    assert latest["value"] is True


@pytest.mark.operation("valuations.order")
def test_order_refusals(api):
    assert api.post("/collateral/nothing/valuations", {"evaluator_party_id": "x"}, OFFICER).status_code == 404
    assert api.post(COLLATERAL, {}, OFFICER).status_code == 400
    assert api.post(COLLATERAL, {"evaluator_party_id": "s01-party-1"}).status_code == 401


@pytest.mark.operation("valuations.complete")
def test_complete_refusals(api):
    assert api.post("/valuations/nothing/complete", {"facts": {}}, OFFICER).status_code == 404
    valuation_id = order(api)
    bad = api.post(f"/valuations/{valuation_id}/complete", {"facts": {"value": "lots"}}, OFFICER)
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "invalid_fact"


@pytest.mark.operation("valuations.rely_on")
def test_rely_on_unknown_is_404(api):
    response = api.post("/valuations/nothing/rely-on", {}, "u-uw1")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.operation("valuations.record_waiver", "valuations.record_copy")
def test_record_valuation_evidence(api):
    path = "/applications/s01-app-1/valuation-waivers"
    waiver = {
        "applicant_party_id": "s01-party-1",
        "waived_at": "2027-03-18T10:00:00-06:00",
        "form": "oral",
        "evidence": "Call note",
        "affirmative": True,
    }
    assert api.post(path, waiver, OFFICER).status_code == 200
    waiver["form"] = "implied"
    assert api.post(path, waiver, OFFICER).status_code == 422
    copy = {
        "valuation_id": "missing",
        "version_event_id": 123,
        "recipient_party_id": "s01-party-1",
        "method": "us_mail",
        "delivered_at": "2027-03-18T10:00:00-06:00",
    }
    assert api.post("/applications/s01-app-1/valuation-copies", copy, OFFICER).status_code == 422


@pytest.mark.operation("valuations.complete")
def test_recorded_credit_decider_cannot_complete_appraisal(api):
    from los.clock import FixedClock
    from los.runtime import close_runtime, open_runtime
    from los.services.facts import create_row
    from tests.api.conftest import NOW, REFERENCE_DIR

    valuation_id = order(api)
    rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        rt.conn.execute("UPDATE app_user SET party_id = 'inst-party-appraiser' WHERE user_id = 'u-uw1'")
        decision = create_row(rt, "credit_decision", by=OFFICER, parents={"application_id": "s01-app-1"})
        rt.store.set(
            "credit_decision", decision, "decided_by", ["u-uw1"], source="staff_observed", collected_by=OFFICER
        )
    finally:
        close_runtime(rt)
    facts = {
        "valuation_kind": "appraisal",
        "credential": "state_certified",
        "independence_attestation": "true",
        "no_target_value_certification": "true",
    }
    result = api.post(f"/valuations/{valuation_id}/complete", {"facts": facts}, "u-appraiser")
    assert result.status_code == 422
    assert "credit decision" in result.text


def test_caution_assessment_and_appraisal_requirement_at_gate(api):
    import json

    def record(path, values):
        response = api.post(path, {"values": values, "source": "document", "change_reason": "Synthetic test"}, OFFICER)
        assert response.status_code == 200, response.text

    record("/entities/collateral/s01-col-1/facts", {"collateral_type": "farm_real_estate"})
    record("/entities/credit_request/s01-cr-1/facts", {"transaction_value": "500000.00"})
    path = "/entities/collateral_link/s01-cl-1/facts"
    record(path, {"appraisal_exemption_claimed": "abundance_of_caution", "taken_in_abundance_of_caution": "true"})
    assert api.post("/applications/s01-app-1/determinations/run", {}, OFFICER).status_code == 200
    rules = api.get("/applications/s01-app-1/determinations", OFFICER).json()["items"]
    ar13 = next(row for row in rules if row["rule_id"] == "AR-13" and row["subject_id"] == "s01-cl-1")
    assert ar13["outcome"] == "appraisal_licensed_or_certified"
    assert "collateral_link:s01-cl-1:abundance_of_caution_assessment" in ar13["missing_facts"]
    valuation_id = order(api)
    facts = {
        "valuation_kind": "valuation",
        "credential": "state_licensed",
        "independence_attestation": "true",
        "no_target_value_certification": "true",
    }
    assert api.post(f"/valuations/{valuation_id}/complete", {"facts": facts}, "u-appraiser").status_code == 200
    assert api.post(f"/valuations/{valuation_id}/rely-on", {}, "u-uw1").status_code == 200
    gate = api.get("/applications/s01-app-1/gates/G-03", OFFICER).json()
    assert "G03_APPRAISAL_KIND" in {item["code"] for item in gate["blockers"]}
    facts["valuation_kind"] = "appraisal"
    appraisal_id = order(api)
    assert api.post(f"/valuations/{appraisal_id}/complete", {"facts": facts}, "u-appraiser").status_code == 200
    assert api.post(f"/valuations/{appraisal_id}/rely-on", {}, "u-uw1").status_code == 200
    gate = api.get("/applications/s01-app-1/gates/G-03", OFFICER).json()
    assert "G03_APPRAISAL_KIND" not in {item["code"] for item in gate["blockers"]}
    assessment = {
        "reference": "Synthetic review",
        "five_factors_support_without_property": True,
        "decision_based_on_other_support": True,
    }
    record(path, {"abundance_of_caution_assessment": json.dumps(assessment)})
    assert api.post("/applications/s01-app-1/determinations/run", {}, OFFICER).status_code == 200
    rules = api.get("/applications/s01-app-1/determinations", OFFICER).json()["items"]
    assert (
        next(row for row in rules if row["rule_id"] == "AR-13" and row["subject_id"] == "s01-cl-1")["outcome"]
        == "valuation"
    )
