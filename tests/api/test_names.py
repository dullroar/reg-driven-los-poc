"""`names.resolve`: a short text for a person for each reference (screen standard, part 3)."""

import pytest

from los.operations import registry

pytestmark = pytest.mark.operation("names.resolve")


def resolve(api, refs: str, user: str = "u-officer") -> dict:
    response = api.get("/names", user, refs=refs)
    assert response.status_code == 200, response.text
    return {item["ref"]: item for item in response.json()["items"]}


def test_each_kind_of_reference_gives_a_text_for_a_person(api):
    found = resolve(api, "party:s01-party-1,collateral:s01-col-1,credit_request:s01-cr-1,user:u-officer")
    assert found["party:s01-party-1"]["text"] == "Rowan Meadowbrook"
    assert found["collateral:s01-col-1"]["text"] == "Dwelling for 1 to 4 families, first lien"
    assert found["credit_request:s01-cr-1"]["text"] == "Rural home loan, 250,000.00 USD"
    assert found["user:u-officer"]["text"] == "Olivia Oakridge"
    assert all(item["found"] for item in found.values())


def test_an_application_shows_its_principal_applicant(api):
    assert resolve(api, "application:s01-app-1")["application:s01-app-1"]["text"] == "A-2027-0001 Rowan Meadowbrook"


def test_an_application_with_no_party_has_a_text(api):
    application_id = api.post("/applications", {"channel": "in_person"}, "u-officer").json()["application_id"]
    ref = f"application:{application_id}"
    number = api.get(f"/applications/{application_id}", "u-officer").json()["application_number"]
    assert resolve(api, ref)[ref]["text"] == number


def test_a_requirement_has_a_name_and_a_citation(api):
    found = resolve(api, "spec:DL-01,spec:G-05,spec:AR-05")
    assert found["spec:DL-01"]["text"] == "Deliver or mail Loan Estimate"
    assert "1026.19" in found["spec:DL-01"]["citation"]
    assert found["spec:G-05"]["text"] == "Consummation"
    assert found["spec:AR-05"]["text"] == "HPML"
    assert "1026.35" in found["spec:AR-05"]["citation"]


def test_what_does_not_exist_is_not_found(api):
    refs = "party:none,loan:none,user:none,application:none,spec:ZZ-99,nothing:1,no-colon"
    found = resolve(api, refs)
    assert [item["text"] for item in found.values()] == ["Not found"] * 7
    assert not any(item["found"] for item in found.values())


def test_no_reference_gives_an_empty_list(api):
    assert api.get("/names", "u-officer").json() == {"items": []}


def test_a_user_is_necessary(api):
    assert api.get("/names", refs="user:u-officer").status_code == 401


@pytest.mark.parametrize("user", ["u-csr", "u-uw1", "u-comp", "u-exam", "u-admin", "u-closer"])
def test_each_staff_role_and_the_examiner_read_names(api, user):
    assert resolve(api, "party:s01-party-1", user)["party:s01-party-1"]["found"]


def test_the_appraiser_gets_a_name_only_for_a_thing_of_the_desk(api, monkeypatch):
    # The registry opens the operation to the appraiser with the appraiser desk (step c07). This test opens it
    # to prove the limit that the operation itself keeps.
    monkeypatch.setattr(registry, "APPRAISER_READS", registry.APPRAISER_READS | {"names.resolve"})
    refs = "collateral:s01-col-1,party:s01-party-1,application:s01-app-1,credit_request:s01-cr-1,user:u-officer"
    before = resolve(api, refs, "u-appraiser")
    assert not before["collateral:s01-col-1"]["found"]
    ordered = api.post(
        "/collateral/s01-col-1/valuations", {"evaluator_party_id": "inst-party-appraiser"}, "u-officer"
    ).json()
    own = f"valuation:{ordered['valuation_id']}"
    after = resolve(api, f"{refs},{own}", "u-appraiser")
    assert after["collateral:s01-col-1"]["found"]
    assert after[own]["found"]
    assert after["user:u-officer"]["found"]
    for ref in ("party:s01-party-1", "application:s01-app-1", "credit_request:s01-cr-1"):
        assert after[ref]["text"] == "Not found", ref


def test_today_the_registry_refuses_the_appraiser(api):
    assert api.get("/names", "u-appraiser", refs="user:u-officer").status_code == 403
