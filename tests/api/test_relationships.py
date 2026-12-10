"""The operation that records a relationship between two parties, over HTTP, with no screen (SYS-D06)."""

import json

import pytest

import los.services.intake  # noqa: F401 - registers the loader of the event types before the fixture loads the data

OFFICER = "u-officer"
UNDERWRITER = "u-uw1"


def ok(response) -> dict:
    assert response.status_code == 200, response.text
    return response.json()


def new_application(api) -> str:
    return ok(api.post("/applications", {"channel": "in_person"}, OFFICER))["application_id"]


def borrower(api, application_id: str, facts: dict) -> str:
    body = {"party": facts, "role": "borrower", "liability": "primary", "signs_note": True}
    return ok(api.post(f"/applications/{application_id}/parties", body, OFFICER))["party_id"]


def other_party(api, facts: dict) -> str:
    """A party that is not on the application under test: the borrower of a second application."""
    return borrower(api, new_application(api), facts)


def credit_request(api, application_id: str, amount: str) -> str:
    body = {
        "facts": {"requested_amount": amount, "credit_form": "closed_end"},
        "purposes": [{"use_of_proceeds": "operating_inputs", "amount": amount, "purpose_class": "agricultural"}],
    }
    return ok(api.post(f"/applications/{application_id}/credit-requests", body, OFFICER))["credit_request_id"]


def relate(api, from_party: str, to_party: str, values: dict, user: str = OFFICER, **more):
    body = {"to_party_id": to_party, "values": values, **more}
    return api.post(f"/parties/{from_party}/relationships", body, user)


def determination(api, application_id: str, rule_id: str) -> dict:
    items = ok(api.get(f"/applications/{application_id}/determinations", OFFICER))["items"]
    (item,) = [row for row in items if row["rule_id"] == rule_id]
    return ok(api.get(f"/determinations/{item['determination_id']}", OFFICER))


def two_parties(api) -> tuple[str, str]:
    app = new_application(api)
    return (
        borrower(api, app, {"party_kind": "individual", "legal_name": "Example Owner"}),
        other_party(api, {"party_kind": "legal_entity", "legal_name": "Example Entity"}),
    )


@pytest.mark.spec("006")
@pytest.mark.operation("parties.add_relationship")
def test_the_officer_records_ownership_and_the_facts_carry_the_source(api):
    owner, entity = two_parties(api)
    values = {"relationship_type": "owns", "ownership_pct": "0.6000", "voting_pct": "0.5500", "material_influence": "Y"}
    result = ok(relate(api, owner, entity, values, source="document"))
    assert result["ok"] is True
    facts = ok(api.get(f"/entities/party_relationship/{result['relationship_id']}/facts", OFFICER))["facts"]
    assert {name: fact["value"] for name, fact in facts.items()} == values
    assert {fact["source"] for fact in facts.values()} == {"document"}
    assert {fact["collected_by"] for fact in facts.values()} == {OFFICER}


@pytest.mark.spec("006")
@pytest.mark.operation("parties.add_relationship")
@pytest.mark.parametrize(
    "kind",
    [
        "owns",
        "controls_votes",
        "director_of",
        "officer_of",
        "general_partner_of",
        "managing_member_of",
        "guarantees",
        "spouse_of",
        "supplies_receipts_to",
        "commingled_with",
    ],
)
def test_each_relationship_type_can_be_recorded(api, kind):
    owner, entity = two_parties(api)
    result = ok(relate(api, owner, entity, {"relationship_type": kind}))
    facts = ok(api.get(f"/entities/party_relationship/{result['relationship_id']}/facts", OFFICER))["facts"]
    assert facts["relationship_type"]["value"] == kind
    assert facts["relationship_type"]["source"] == "applicant_stated"


@pytest.mark.spec("AR-15")
@pytest.mark.spec("AT-13")
@pytest.mark.operation("parties.add_relationship")
def test_a_recorded_relationship_attributes_loans_to_the_borrower(api):
    app = new_application(api)
    a = borrower(
        api, app, {"party_kind": "legal_entity", "legal_name": "Example A", "existing_exposure": "20000000.00"}
    )
    b = other_party(api, {"party_kind": "legal_entity", "legal_name": "Example B", "existing_exposure": "7500000.00"})
    credit_request(api, app, "3000000.00")
    before = determination(api, app, "AR-15")
    assert before["outcome"] == "within_limit"

    values = {"relationship_type": "owns", "ownership_pct": "0.30", "voting_pct": "0.30", "control_condition_met": "Y"}
    ok(relate(api, a, b, values))

    after = determination(api, app, "AR-15")
    assert after["outcome"] == "over_limit"
    assert after["details"]["attributed_party_ids"] == [b]
    assert after["details"]["borrower_total"] == "30500000.00"


@pytest.mark.spec("AR-14")
@pytest.mark.operation("parties.add_relationship")
def test_a_recorded_owner_is_looked_through_for_the_young_farmer_flag(api):
    app = new_application(api)
    entity = borrower(
        api,
        app,
        {
            "party_kind": "legal_entity",
            "legal_name": "Example Farm",
            "closely_held": "Y",
            "produces_agricultural_products": "Y",
        },
    )
    owner = other_party(
        api,
        {
            "party_kind": "individual",
            "legal_name": "Example Young Owner",
            "date_of_birth": "2000-01-15",
            "year_began_farming": "2022",
            "produces_agricultural_products": "Y",
        },
    )
    statement = ok(
        api.post(
            f"/entities/party/{entity}/children/financial_statement",
            {"values": {"statement_type": "tax_return"}, "source": "document"},
            OFFICER,
        )
    )["entity_id"]
    ok(
        api.post(
            f"/entities/financial_statement/{statement}/children/income_line",
            {"values": {"agricultural": True, "amount": "900000.00", "ownership_share_pct": "1"}, "source": "document"},
            OFFICER,
        )
    )
    request = credit_request(api, app, "100000.00")
    basis = {
        "filing_year": 2027,
        "lending_title": "title_i",
        "loan_type": "production_intermediate_term",
        "record_type": "loan",
        "filing_treatment": "included",
        "supporting_document": "Example farm lending record",
    }
    ok(
        api.post(
            f"/entities/credit_request/{request}/facts",
            {
                "values": {"fca_lending_authority": "producer", "ybs_reporting_basis": json.dumps(basis)},
                "source": "document",
            },
            OFFICER,
        )
    )
    before = determination(api, app, "AR-14")
    assert before["outcome"] == "indeterminate"
    assert owner not in before["details"].get("qualifying_party_ids", [])

    ok(relate(api, owner, entity, {"relationship_type": "owns", "ownership_pct": "1", "material_influence": "Y"}))

    result = determination(api, app, "AR-14")
    assert result["details"]["qualifying_party_ids"] == [owner]
    assert result["details"]["young"] is True


@pytest.mark.spec("006")
@pytest.mark.operation("parties.add_relationship")
def test_an_unknown_party_is_404(api):
    owner, entity = two_parties(api)
    values = {"relationship_type": "owns"}
    for response in (relate(api, "nobody", entity, values), relate(api, owner, "nobody", values)):
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"


@pytest.mark.spec("006")
@pytest.mark.operation("parties.add_relationship")
@pytest.mark.parametrize(
    "values",
    [
        {"relationship_type": "friend_of"},
        {},
        {"relationship_type": ""},
        {"relationship_type": "owns", "ownership_pct": "much"},
        {"relationship_type": "owns", "no_such_attribute": "1"},
    ],
)
def test_a_value_that_is_not_valid_is_422(api, values):
    owner, entity = two_parties(api)
    response = relate(api, owner, entity, values)
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "invalid_fact"


@pytest.mark.spec("006")
@pytest.mark.operation("parties.add_relationship")
def test_the_same_party_at_both_ends_is_422(api):
    owner, _ = two_parties(api)
    response = relate(api, owner, owner, {"relationship_type": "owns"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_fact"


@pytest.mark.spec("006")
@pytest.mark.operation("parties.add_relationship")
def test_only_the_loan_officer_records_a_relationship(api):
    owner, entity = two_parties(api)
    response = relate(api, owner, entity, {"relationship_type": "owns"}, user=UNDERWRITER)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "role"
