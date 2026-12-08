"""The fact operations over HTTP, with no screen."""

import pytest

pytestmark = pytest.mark.operation("facts.get", "facts.record", "facts.history")

PARTY = "/entities/party/s01-party-1/facts"
REQUEST = "/entities/credit_request/s01-cr-1/facts"


@pytest.mark.spec("IC-2", "WF-2")
@pytest.mark.parametrize("entity", ["disbursement", "loan", "credit_decision"])
def test_workflow_rows_have_no_generic_fact_writer(api, entity):
    from los.operations import open_session
    from los.services.facts import create_row

    with open_session(api.db) as rt:
        parents = {"application_id": "s01-app-1"}
        if entity == "loan":
            parents = {"credit_request_id": "s01-cr-1"}
        elif entity == "disbursement":
            loan = create_row(rt, "loan", by="u-closer", parents={"credit_request_id": "s01-cr-1"})
            parents = {"loan_id": loan}
        row = create_row(rt, entity, by="u-closer", parents=parents)
    response = api.post(f"/entities/{entity}/{row}/facts", {"values": {}, "source": "document"}, "u-officer")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_fact"


@pytest.mark.spec("DT-1")
def test_money_requires_a_number(api):
    body = {"values": {"requested_amount": "Unknown"}, "source": "document", "change_reason": "test"}
    assert api.post(REQUEST, body, "u-officer").status_code == 422


def test_get_gives_facts_with_provenance(api):
    data = api.get(PARTY, "u-officer").json()
    fact = data["facts"]["date_of_birth"]
    assert fact["value"] == "1988-04-12"
    assert fact["source"] == "seed"
    assert fact["collected_by"]
    assert fact["verification_status"]
    assert "as_of_date" in fact and "collected_at" in fact


def test_record_and_read_back(api):
    body = {"values": {"legal_name": "Rowan Meadowbrook Jr."}, "source": "document", "change_reason": "name fixed"}
    response = api.post(PARTY, body, "u-officer")
    assert response.status_code == 200
    assert response.json()["ok"] is True
    fact = api.get(PARTY, "u-officer").json()["facts"]["legal_name"]
    assert fact["value"] == "Rowan Meadowbrook Jr."
    assert fact["source"] == "document"
    assert fact["collected_by"] == "u-officer"
    assert fact["change_reason"] is None


def test_money_is_text(api):
    body = {"values": {"requested_amount": "1250.00"}, "source": "document", "change_reason": "new ask"}
    assert api.post(REQUEST, body, "u-officer").status_code == 200
    assert api.get(REQUEST, "u-officer").json()["facts"]["requested_amount"]["value"] == "1250.00"


def test_bad_money_is_422_and_writes_nothing(api):
    body = {
        "values": {"legal_name": "Other Name", "requested_amount": "twelve"},
        "source": "document",
        "change_reason": "test",
    }
    response = api.post(REQUEST, body, "u-officer")
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "invalid_fact"
    before = api.get(REQUEST, "u-officer").json()["facts"]["requested_amount"]["value"]
    assert before == "250000.00"


@pytest.mark.spec("F-1")
def test_bad_value_writes_nothing_for_the_other_cells(api):
    body = {
        "values": {"requested_amount": "300000.00", "term_months": "abc"},
        "source": "document",
        "change_reason": "x",
    }
    response = api.post(REQUEST, body, "u-officer")
    assert response.status_code == 422
    assert "term_months" in response.json()["error"]["message"]
    assert "credit_request.term_months" in response.json()["error"]["fields"]
    assert api.get(REQUEST, "u-officer").json()["facts"]["requested_amount"]["value"] == "250000.00"


def test_change_with_no_reason_is_refused(api):
    body = {"values": {"legal_name": "Changed Name"}, "source": "document"}
    response = api.post(PARTY, body, "u-officer")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_fact"
    assert api.get(PARTY, "u-officer").json()["facts"]["legal_name"]["value"] == "Rowan Meadowbrook"


def test_unknown_attribute_and_derived_attribute_are_refused(api):
    unknown = api.post(PARTY, {"values": {"nothing": "x"}, "source": "document"}, "u-officer")
    assert unknown.status_code == 422
    derived = api.post(
        "/entities/application/s01-app-1/facts",
        {"values": {"status": "x"}, "source": "system_derived"},
        "u-officer",
    )
    assert derived.status_code in (404, 422)


def test_empty_text_means_no_change(api):
    body = {"values": {"legal_name": ""}, "source": "document"}
    response = api.post(PARTY, body, "u-officer")
    assert response.status_code == 200
    assert api.get(PARTY, "u-officer").json()["facts"]["legal_name"]["value"] == "Rowan Meadowbrook"


@pytest.mark.spec("WF-2")
@pytest.mark.parametrize(("attribute", "value"), [("action_taken", "denied"), ("action_taken_date", "2027-04-01")])
def test_application_action_facts_are_written_only_by_workflow(api, attribute, value):
    path = "/entities/application/s01-app-1/facts"
    before = api.get(path, "u-officer").json()["facts"].get(attribute)
    body = {"values": {attribute: value}, "source": "system_derived", "change_reason": "test"}
    assert api.post(path, body, "u-officer").status_code == 422
    assert api.get(path, "u-officer").json()["facts"].get(attribute) == before


def test_history_shows_two_versions_after_a_change(api):
    body = {"values": {"legal_name": "Second Name"}, "source": "document", "change_reason": "correction"}
    assert api.post(PARTY, body, "u-officer").status_code == 200
    items = api.get(f"{PARTY}/legal_name/history", "u-officer").json()["items"]
    assert [item["value"] for item in items] == ["Rowan Meadowbrook", "Second Name"]
    assert items[0]["change_reason"] == "correction"
    assert items[0]["superseded_at"]
    assert items[1]["superseded_at"] is None


def test_history_unknown_attribute_is_404(api):
    response = api.get(f"{PARTY}/nothing/history", "u-officer")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.parametrize("role_user", ["u-comp", "u-uw1", "u-officer"])
def test_restricted_entity_is_404_for_each_role(api, role_user):
    path = "/entities/monitoring_information/x/facts"
    assert api.get(path, role_user).status_code == 404
    assert api.post(path, {"values": {"sex": "x"}, "source": "document"}, role_user).status_code == 404
    assert api.get(f"{path}/sex/history", role_user).status_code == 404


def test_record_needs_a_source(api):
    response = api.post(PARTY, {"values": {"legal_name": "X"}}, "u-officer")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "bad_request"


@pytest.mark.operation("facts.get", "facts.record", "facts.history")
def test_a_tax_id_is_masked_in_each_read(api):
    """Walk finding: the record of a party showed all nine digits."""
    path = "/entities/party/s01-party-1/facts"
    body = {"values": {"tax_id": "900123456"}, "source": "applicant_stated", "change_reason": "Test."}
    written = api.post(path, body, "u-officer")
    assert written.status_code == 200, written.text
    assert written.json()["facts"]["tax_id"]["value"] == "*****3456"
    assert api.get(path, "u-officer").json()["facts"]["tax_id"]["value"] == "*****3456"
    assert "900123456" not in api.get(f"{path}/tax_id/history", "u-officer").text
    again = api.post(path, {**body, "values": {"tax_id": "*****3456"}}, "u-officer")
    assert again.status_code == 200, again.text
    assert again.json()["facts"] == {}


@pytest.mark.operation("facts.record")
def test_an_address_is_accepted_as_a_person_writes_it(api):
    """Walk finding: the field Address refused a normal address."""
    path = "/entities/collateral/s01-col-1/facts"
    body = {"source": "applicant_stated", "change_reason": "Test."}
    done = api.post(path, {**body, "values": {"address": "412 Larkspur Lane, Woodward, IA 50276"}}, "u-officer")
    assert done.status_code == 200, done.text
    stored = done.json()["facts"]["address"]["value"]
    assert stored["city"] == "Woodward"
    assert stored["postal_code"] == "50276"
    bad = api.post(path, {**body, "values": {"address": "somewhere"}}, "u-officer")
    assert bad.status_code == 422
    assert "12 Main St" in bad.text
