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
