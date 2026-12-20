"""The appraiser desk and the independence of the evaluator, over HTTP, with no screen (F-09, requirement 053)."""

import json

import pytest

import los.services.valuation  # noqa: F401 - registers the loaders before the fixture loads the data
from los.db.connection import connect

OFFICER = "u-officer"
APPRAISER = "u-appraiser"
APPRAISER_PARTY = "inst-party-appraiser"
APPLICANT_PARTY = "s01-party-1"
COLLATERAL = "/collateral/s01-col-1/valuations"
ADDRESS = {"line1": "7 Sample Road", "city": "Exampleton", "state": "IA", "postal_code": "50000"}
RESULT = {
    "valuation_kind": "appraisal",
    "value": "275000.00",
    "value_basis": "as_is",
    "effective_date": "2027-02-26",
    "report_date": "2027-03-01",
    "approaches_used": '["sales_comparison"]',
    "credential": "state_certified",
    "interior_inspection": "Y",
    "independence_attestation": "true",
    "no_target_value_certification": "true",
}


def order(api, evaluator: str = APPRAISER_PARTY) -> str:
    response = api.post(COLLATERAL, {"evaluator_party_id": evaluator}, OFFICER)
    assert response.status_code == 200, response.text
    return response.json()["valuation_id"]


@pytest.mark.spec("053")
@pytest.mark.operation("valuations.mine", "valuations.desk_item", "valuations.complete")
def test_the_appraiser_completes_an_appraisal_and_cannot_read_the_credit_request(api):
    address = {"values": {"address": json.dumps(ADDRESS)}, "source": "staff_observed"}
    assert api.post("/entities/collateral/s01-col-1/facts", address, OFFICER).status_code == 200
    valuation_id = order(api)
    listed = api.get("/valuations/mine", APPRAISER)
    assert listed.status_code == 200, listed.text
    (row,) = listed.json()["items"]
    assert (row["valuation_id"], row["complete"], row["value"]) == (valuation_id, False, None)

    shown = api.get(f"/valuations/{valuation_id}/desk", APPRAISER)
    assert shown.status_code == 200, shown.text
    found = shown.json()
    assert found["collateral"] == "Dwelling for 1 to 4 families"
    assert "7 Sample Road" in found["property_address"]
    assert found["ordered_by"] == "Olivia Oakridge"
    assert set(found) == {*row, "collateral_facts", "result"}
    for text in (listed.text, shown.text):
        assert "250000" not in text and "amount" not in text

    done = api.post(f"/valuations/{valuation_id}/complete", {"facts": RESULT}, APPRAISER)
    assert done.status_code == 200, done.text
    after = api.get(f"/valuations/{valuation_id}/desk", APPRAISER).json()
    assert (after["complete"], after["value"], after["result"]["credential"]) == (True, "275000.00", "state_certified")

    for path in (
        "/applications/s01-app-1",
        "/entities/credit_request/s01-cr-1/facts",
        "/collateral/s01-col-1/valuation-list",
    ):
        refused = api.get(path, APPRAISER)
        assert (refused.status_code, refused.json()["error"]["code"]) == (403, "role"), path


@pytest.mark.operation("valuations.complete")
def test_completion_links_only_a_scoped_sourced_report_and_preserves_default(api):
    valuation_id = order(api)
    path = f"/valuations/{valuation_id}/complete"
    other_app = api.post("/applications", {"channel": "in_person"}, OFFICER).json()["application_id"]

    def report(app, hashed):
        response = api.post(
            "/documents",
            {"document_type": "appraisal_report", "source": "Synthetic report", "application_id": app},
            OFFICER,
        )
        assert response.status_code == 200, response.text
        doc = response.json()["document_id"]
        if hashed:
            response = api.post(
                f"/entities/document/{doc}/facts",
                {"values": {"hash": "sha256:" + "a" * 64}, "source": "staff_observed"},
                OFFICER,
            )
            assert response.status_code == 200, response.text
        return doc

    wrong_app = report(other_app, True)
    missing_hash = report("s01-app-1", False)
    valid = report("s01-app-1", True)
    for doc in (wrong_app, missing_hash):
        response = api.post(path, {"facts": RESULT, "document_id": doc}, APPRAISER)
        assert (response.status_code, response.json()["error"]["code"]) == (422, "invalid_fact"), response.text
    assert api.post(path, {"facts": RESULT, "document_id": valid}, "u-uw1").status_code == 403
    response = api.post(path, {"facts": RESULT, "document_id": valid}, APPRAISER)
    assert response.status_code == 200, response.text

    default_id = order(api)
    response = api.post(f"/valuations/{default_id}/complete", {"facts": RESULT}, APPRAISER)
    assert response.status_code == 200, response.text
    conn = connect(api.db)
    try:
        linked = conn.execute("SELECT * FROM valuation_version WHERE valuation_id=?", (valuation_id,)).fetchone()
        default = conn.execute("SELECT * FROM valuation_version WHERE valuation_id=?", (default_id,)).fetchone()
        assert linked["document_id"] == valid and json.loads(linked["document_versions_json"])["hash"]
        event = conn.execute(
            "SELECT evidence_document_ids FROM event WHERE event_id=?", (linked["event_id"],)
        ).fetchone()
        assert json.loads(event[0]) == [valid]
        assert default["document_id"] is None and json.loads(default["document_versions_json"]) == {}
    finally:
        conn.close()


@pytest.mark.operation("valuations.mine", "valuations.desk_item")
def test_the_desk_holds_only_the_orders_of_the_party_of_the_user(api):
    other = order(api, "party-of-another-firm")
    assert api.get("/valuations/mine", APPRAISER).json()["items"] == []
    assert api.get(f"/valuations/{other}/desk", APPRAISER).status_code == 404
    assert api.get("/valuations/mine", OFFICER).status_code == 403


@pytest.mark.spec("053")
@pytest.mark.operation("valuations.order")
def test_an_applicant_of_the_same_application_is_refused_as_the_evaluator(api):
    refused = api.post(COLLATERAL, {"evaluator_party_id": APPLICANT_PARTY}, OFFICER)
    assert (refused.status_code, refused.json()["error"]["code"]) == (422, "invalid_fact"), refused.text
    assert "12 CFR 614.4255" in refused.json()["error"]["message"]
    assert api.get("/collateral/s01-col-1/valuation-list", OFFICER).json()["items"] == []


@pytest.mark.spec("053")
@pytest.mark.operation("valuations.complete")
@pytest.mark.parametrize("kind", ["appraisal", "valuation"])
@pytest.mark.parametrize(
    "change,citation",
    [
        ({"independence_attestation": None}, "12 CFR 614.4255"),
        ({"independence_attestation": "false"}, "12 CFR 614.4255"),
        ({"no_target_value_certification": None}, "12 CFR 614.4250(a)(7)"),
        ({"no_target_value_certification": "false"}, "12 CFR 614.4250(a)(7)"),
        ({"credential": None}, "12 CFR 614.4260(b)"),
        ({"credential": "none"}, "12 CFR 614.4260(b)"),
    ],
)
def test_completion_needs_the_credential_and_the_two_confirmations(api, kind, change, citation):
    valuation_id = order(api)
    facts = {key: value for key, value in {**RESULT, "valuation_kind": kind, **change}.items() if value is not None}
    refused = api.post(f"/valuations/{valuation_id}/complete", {"facts": facts}, APPRAISER)
    assert (refused.status_code, refused.json()["error"]["code"]) == (422, "invalid_fact"), refused.text
    assert citation in refused.json()["error"]["message"]
    assert api.get("/valuations/mine", APPRAISER).json()["items"][0]["complete"] is False


@pytest.mark.operation("valuations.evaluators", "applications.add_party")
def test_the_evaluator_list_holds_only_independent_parties_with_the_role(api):
    path = "/collateral/s01-col-1/evaluators"
    assert api.get(path, OFFICER).json()["items"] == []
    link = {"party_id": APPRAISER_PARTY, "role": "evaluator", "liability": "none", "signs_note": False}
    assert api.post("/applications/s01-app-1/parties", link, OFFICER).status_code == 200
    items = api.get(path, OFFICER).json()["items"]
    assert items == [{"party_id": APPRAISER_PARTY, "legal_name": "Prairie Benchmark Appraisal LLC"}]
    # A second role on the application takes the party out of the list, and an order is refused.
    seller = {**link, "role": "seller"}
    assert api.post("/applications/s01-app-1/parties", seller, OFFICER).status_code == 200
    assert api.get(path, OFFICER).json()["items"] == []
    assert api.post(COLLATERAL, {"evaluator_party_id": APPRAISER_PARTY}, OFFICER).status_code == 422
    assert api.get("/collateral/nothing/evaluators", OFFICER).status_code == 404


@pytest.mark.spec("053")
@pytest.mark.operation("valuations.mine")
def test_orders_of_the_same_time_are_on_the_desk_in_the_sequence_of_the_orders(api):
    # The clock of the test does not move, so each order has the same time. The IDs are random.
    ordered = [order(api) for _ in range(6)]
    listed = api.get("/valuations/mine", APPRAISER)
    assert listed.status_code == 200, listed.text
    assert [row["valuation_id"] for row in listed.json()["items"]] == ordered
