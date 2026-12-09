"""The intake operations over HTTP, with no screen."""

import pytest

import los.services.intake  # noqa: F401 - registers the loader of the event types before the fixture loads the data

OFFICER = "u-officer"
UNDERWRITER = "u-uw1"

PARTY = {
    "party_kind": "individual",
    "legal_name": "Casey Fieldstone",
    "tax_id": "000-00-0002",
    "tax_id_type": "ssn",
    "date_of_birth": "1990-01-15",
    "citizenship_status": "us_citizen",
}
REQUEST = {
    "requested_amount": "180000.00",
    "credit_form": "closed_end",
    "product_id": "rural_home",
    "term_months": "360",
    "payment_frequency": "monthly",
}
PURPOSES = [
    {"use_of_proceeds": "purchase_dwelling", "amount": "170000.00", "purpose_class": "personal_family_household"},
    {"use_of_proceeds": "purchase_dwelling", "amount": "10000.00", "purpose_class": "personal_family_household"},
]
COLLATERAL = {
    "collateral_type": "dwelling_1_4",
    "state": "IA",
    "county_fips": "19000",
    "has_structure": "Y",
    "residential_units": "1",
    "construction_method": "site_built",
    "occupancy": "principal_residence",
}


@pytest.mark.spec("G-01")
def test_fee_has_a_dedicated_operation():
    from los.operations.applications import _OWN_OPERATION

    assert "fee" in _OWN_OPERATION


@pytest.mark.spec("AR-10")
def test_borrower_is_principal_when_there_is_no_notice_recipient(api):
    app = make_application(api)
    path = f"/applications/{app}/parties"
    body = {"party_id": "s01-party-1", "role": "borrower", "liability": "primary", "signs_note": True}
    assert api.post(path, body, OFFICER).status_code == 200
    item = next(row for row in api.get("/applications", OFFICER).json()["items"] if row["application_id"] == app)
    assert item["principal_applicant"] == "Rowan Meadowbrook"


@pytest.mark.spec("AR-14")
def test_agricultural_line_records_the_party_share(api):
    def child(parent, row, entity, values):
        result = api.post(
            f"/entities/{parent}/{row}/children/{entity}", {"values": values, "source": "document"}, OFFICER
        )
        assert result.status_code == 200, result.text
        return result.json()["entity_id"]

    statement = child("party", "s01-party-1", "financial_statement", {"statement_type": "tax_return"})
    child(
        "financial_statement",
        statement,
        "income_line",
        {"agricultural": True, "amount": "400.00", "ownership_share_pct": "0.25"},
    )
    facts = api.get(f"/entities/financial_statement/{statement}/facts", OFFICER).json()["facts"]
    assert facts["gross_cash_farm_income"]["value"] == "100.00"


def make_application(api) -> str:
    response = api.post("/applications", {"channel": "in_person"}, OFFICER)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "received"
    return response.json()["application_id"]


def add_request(api, application_id: str) -> str:
    body = {"facts": REQUEST, "purposes": PURPOSES}
    response = api.post(f"/applications/{application_id}/credit-requests", body, OFFICER)
    assert response.status_code == 200, response.text
    return response.json()["credit_request_id"]


def add_minimum(api, app):
    party = api.post(
        f"/applications/{app}/parties",
        {"party_id": "s01-party-1", "role": "applicant", "liability": "primary", "signs_note": True},
        OFFICER,
    )
    assert party.status_code == 200, party.text
    add_request(api, app)


@pytest.mark.operation(
    "applications.create",
    "applications.get",
    "applications.add_party",
    "applications.add_credit_request",
    "applications.add_collateral",
    "applications.add_child",
    "applications.price",
    "applications.intent_to_proceed",
    "applications.mark_complete",
    "applications.list",
)
def test_path_from_an_empty_application_to_underwriting(api):
    application_id = make_application(api)
    path = f"/applications/{application_id}"

    party = api.post(
        f"{path}/parties",
        {"party": PARTY, "role": "applicant", "liability": "primary", "signs_note": True},
        OFFICER,
    )
    assert party.status_code == 200, party.text
    party_id = party.json()["party_id"]

    request_id = add_request(api, application_id)

    collateral = api.post(
        f"/credit-requests/{request_id}/collateral", {"collateral": COLLATERAL, "link": {"lien_position": "1"}}, OFFICER
    )
    assert collateral.status_code == 200, collateral.text

    address = api.post(
        f"/entities/party/{party_id}/children/address",
        {
            "values": {
                "address_type": "residence",
                "line1": "1 Field Road",
                "city": "Exampleton",
                "state": "IA",
                "postal_code": "50000",
                "county_fips": "19000",
            },
            "source": "applicant_stated",
        },
        OFFICER,
    )
    assert address.status_code == 200, address.text
    assert address.json()["entity"] == "address"

    priced = api.post(
        f"/credit-requests/{request_id}/pricing",
        {"terms": {"note_rate": "6.500", "rate_type": "fixed", "rate_set_date": "2027-03-01"}},
        OFFICER,
    )
    assert priced.status_code == 200, priced.text
    assert {"apr", "apor", "rate_spread", "eir"} <= set(priced.json())

    intent = api.post(f"{path}/intent-to-proceed", {"method": "in_person", "who": "Casey Fieldstone"}, OFFICER)
    assert intent.status_code == 200, intent.text

    overview = api.get(path, OFFICER).json()
    assert overview["status"] == "received"
    assert overview["allowed_transitions"] == ["complete", "incomplete", "withdrawn"]
    assert overview["parties"][0]["legal_name"] == "Casey Fieldstone"
    assert overview["parties"][0]["role"] == "applicant"
    credit_request = overview["credit_requests"][0]
    assert credit_request["requested_amount"] == "180000.00"
    assert sorted(row["amount"] for row in credit_request["purposes"]) == ["10000.00", "170000.00"]
    assert credit_request["collateral"][0]["lien_position"] == 1
    assert credit_request["pricing"]["note_rate"]

    done = api.post(f"{path}/complete", {}, OFFICER)
    assert done.status_code == 200, done.text
    assert done.json()["status"] == "underwriting"
    assert api.get(path, OFFICER).json()["status"] == "underwriting"

    listed = api.get("/applications", OFFICER, status="underwriting").json()["items"]
    row = next(item for item in listed if item["application_id"] == application_id)
    assert row["principal_applicant"] == "Casey Fieldstone"
    assert row["requested_amount"] == "180000.00"


@pytest.mark.operation("applications.add_credit_request")
def test_purposes_that_do_not_sum_are_refused(api):
    application_id = make_application(api)
    body = {"facts": REQUEST, "purposes": PURPOSES[:1]}
    response = api.post(f"/applications/{application_id}/credit-requests", body, OFFICER)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_fact"
    assert api.get(f"/applications/{application_id}", OFFICER).json()["credit_requests"] == []


@pytest.mark.operation("applications.get", "applications.list")
def test_seeded_scenario_overview(api):
    overview = api.get("/applications/s01-app-1", OFFICER).json()
    assert overview["status"] == "inquiry"
    assert overview["allowed_transitions"] == ["received", "withdrawn"]
    assert overview["parties"][0]["party_id"] == "s01-party-1"
    assert overview["parties"][0]["legal_name"] == "Rowan Meadowbrook"
    request = overview["credit_requests"][0]
    assert request["credit_request_id"] == "s01-cr-1"
    assert request["requested_amount"] == "250000.00"
    assert request["purposes"][0]["amount"] == "250000.00"
    assert request["collateral"][0]["collateral_id"] == "s01-col-1"
    assert request["pricing"] is None
    listed = api.get("/applications", UNDERWRITER).json()["items"]
    assert [item["application_id"] for item in listed] == ["s01-app-1"]
    assert listed[0]["status"] == "inquiry"
    assert listed[0]["principal_applicant"] == "Rowan Meadowbrook"
    assert api.get("/applications", UNDERWRITER, status="denied").json() == {"items": []}


@pytest.mark.operation("applications.list")
def test_list_finds_by_applicant_name_and_by_number(api):
    number = api.get("/applications/s01-app-1", OFFICER).json()["application_number"]
    searches = ["meadow", "MEADOWBROOK"] + ([number[-4:].lower()] if number else [])
    for text in searches:
        found = api.get("/applications", OFFICER, q=text).json()["items"]
        assert [item["application_id"] for item in found] == ["s01-app-1"], text
    assert api.get("/applications", OFFICER, q="no such name").json() == {"items": []}


@pytest.mark.operation("applications.get")
def test_get_says_when_the_status_is_final(api):
    assert api.get("/applications/s01-app-1", OFFICER).json()["is_final"] is False
    assert api.post("/applications/s01-app-1/withdraw", {}, OFFICER).status_code == 200
    assert api.get("/applications/s01-app-1", OFFICER).json()["is_final"] is True


@pytest.mark.operation("applications.get")
def test_get_unknown_application_is_404(api):
    response = api.get("/applications/nothing", OFFICER)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.operation("applications.withdraw")
def test_withdraw_twice_is_409_the_second_time(api):
    first = api.post("/applications/s01-app-1/withdraw", {}, OFFICER)
    assert first.status_code == 200
    assert first.json()["status"] == "withdrawn"
    second = api.post("/applications/s01-app-1/withdraw", {}, OFFICER)
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "workflow"


@pytest.mark.operation("applications.create")
def test_create_needs_the_loan_officer_role(api):
    response = api.post("/applications", {"channel": "in_person"}, UNDERWRITER)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "role"


@pytest.mark.operation("applications.mark_incomplete", "applications.items_supplied")
def test_incomplete_and_back(api):
    path = f"/applications/{make_application(api)}"
    refused = api.post(f"{path}/incomplete", {"missing_items": []}, OFFICER)
    assert refused.status_code == 422
    marked = api.post(f"{path}/incomplete", {"missing_items": ["proof of income"]}, OFFICER)
    assert marked.status_code == 200
    assert marked.json()["status"] == "incomplete"
    again = api.post(f"{path}/incomplete", {"missing_items": ["x"]}, OFFICER)
    assert again.status_code == 409
    supplied = api.post(f"{path}/items-supplied", {"items": ["proof of income"]}, OFFICER)
    assert supplied.status_code == 200
    assert supplied.json()["status"] == "received"
    assert api.post(f"{path}/items-supplied", {}, OFFICER).status_code == 409


@pytest.mark.operation("applications.mark_complete")
def test_mark_complete_twice_is_409(api):
    app = make_application(api)
    add_minimum(api, app)
    path = f"/applications/{app}/complete"
    assert api.post(path, {}, OFFICER).status_code == 200
    second = api.post(path, {}, OFFICER)
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "workflow"


@pytest.mark.operation("applications.intent_to_proceed")
def test_intent_to_proceed_needs_who(api):
    path = f"/applications/{make_application(api)}/intent-to-proceed"
    assert api.post(path, {"method": "in_person", "who": "Rowan"}, OFFICER).status_code == 200
    refused = api.post(path, {"method": "in_person", "who": ""}, OFFICER)
    assert refused.status_code == 422
    assert refused.json()["error"]["code"] == "invalid_fact"


@pytest.mark.operation("applications.add_party", "parties.search")
def test_add_existing_party_and_search(api):
    application_id = make_application(api)
    found = api.get("/parties", OFFICER, q="meadow").json()["items"]
    assert [item["party_id"] for item in found] == ["s01-party-1"]
    added = api.post(
        f"/applications/{application_id}/parties",
        {"party_id": "s01-party-1", "role": "co_borrower", "liability": "primary", "signs_note": True},
        OFFICER,
    )
    assert added.status_code == 200, added.text
    assert added.json()["party_id"] == "s01-party-1"
    parties = api.get(f"/applications/{application_id}", OFFICER).json()["parties"]
    assert parties[0]["legal_name"] == "Rowan Meadowbrook"
    assert api.get("/parties", OFFICER, q="zzz").json() == {"items": []}


@pytest.mark.operation("applications.add_party")
def test_add_party_refusals(api):
    base = {"role": "applicant", "liability": "primary", "signs_note": True}
    both = api.post("/applications/s01-app-1/parties", {**base, "party_id": "s01-party-1", "party": PARTY}, OFFICER)
    assert both.status_code == 400
    unknown = api.post("/applications/s01-app-1/parties", {**base, "party_id": "nobody"}, OFFICER)
    assert unknown.status_code == 422
    assert unknown.json()["error"]["code"] == "invalid_fact"
    assert api.post("/applications/s01-app-1/parties", base, UNDERWRITER).status_code == 403


@pytest.mark.operation("applications.add_collateral")
def test_add_collateral_refusals(api):
    missing = api.post("/credit-requests/nothing/collateral", {"collateral": COLLATERAL, "link": {}}, OFFICER)
    assert missing.status_code == 404
    bad = api.post(
        "/credit-requests/s01-cr-1/collateral",
        {"collateral": {"residential_units": "many"}, "link": {}},
        OFFICER,
    )
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "invalid_fact"


@pytest.mark.operation("applications.add_child")
def test_add_child_refusals(api):
    base = {"values": {"city": "Exampleton"}, "source": "applicant_stated"}
    not_a_child = api.post("/entities/party/s01-party-1/children/collateral", base, OFFICER)
    assert not_a_child.status_code == 400
    own = api.post("/entities/application/s01-app-1/children/credit_request", base, OFFICER)
    assert own.status_code == 400
    restricted = api.post("/entities/application/s01-app-1/children/monitoring_information", base, OFFICER)
    assert restricted.status_code == 404
    absent = api.post("/entities/party/nobody/children/address", base, OFFICER)
    assert absent.status_code == 404
    bad = api.post(
        "/entities/party/s01-party-1/children/address",
        {"values": {"postal_code": 5}, "source": "applicant_stated"},
        OFFICER,
    )
    assert bad.status_code == 422


@pytest.mark.operation("applications.price")
def test_price_refusals(api):
    missing = api.post("/credit-requests/nothing/pricing", {"terms": {"note_rate": "6.5"}}, OFFICER)
    assert missing.status_code == 404
    derived = api.post("/credit-requests/s01-cr-1/pricing", {"terms": {"apr": "1.0"}}, OFFICER)
    assert derived.status_code == 422
    assert derived.json()["error"]["code"] == "invalid_fact"
    assert api.post("/credit-requests/s01-cr-1/pricing", {"terms": {}}, UNDERWRITER).status_code == 403


@pytest.mark.operation("applications.get", "applications.mark_incomplete")
def test_the_overview_lists_the_missing_items(api):
    created = api.post("/applications", {"channel": "telephone"}, "u-officer")
    assert created.status_code == 200, created.text
    path = f"/applications/{created.json()['application_id']}"
    assert api.get(path, "u-officer").json()["missing_items"] == []
    marked = api.post(f"{path}/incomplete", {"missing_items": ["tax return", "survey"]}, "u-officer")
    assert marked.status_code == 200, marked.text
    assert api.get(path, "u-officer").json()["missing_items"] == ["tax return", "survey"]


@pytest.mark.spec("059")
@pytest.mark.operation("applications.mark_complete")
@pytest.mark.parametrize("party,has_request", [(False, False), (True, False), (False, True), (True, True)])
def test_complete_requires_party_and_request_without_writes(api, party, has_request):
    import sqlite3

    app = make_application(api)
    if party:
        added = api.post(
            f"/applications/{app}/parties",
            {"party_id": "s01-party-1", "role": "applicant", "liability": "primary", "signs_note": True},
            OFFICER,
        )
        assert added.status_code == 200, added.text
    if has_request:
        add_request(api, app)

    def snapshot():
        with sqlite3.connect(api.db) as conn:
            return {
                table: conn.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall()
                for table in ("fact", "event", "deadline")
            }

    before = snapshot()
    response = api.post(f"/applications/{app}/complete", {}, OFFICER)
    if party and has_request:
        assert response.status_code == 200, response.text
        assert response.json()["status"] == "underwriting"
    else:
        assert response.status_code == 409, response.text
        message = response.json()["error"]["message"]
        assert ("a linked party" in message) == (not party)
        assert ("a credit request" in message) == (not has_request)
        assert snapshot() == before
        assert api.get(f"/applications/{app}", OFFICER).json()["status"] == "received"
