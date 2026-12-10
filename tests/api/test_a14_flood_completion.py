"""A14 draft; uses real API occurrence/form/document evidence."""

import pytest

APP = "/applications/s01-app-1"
USER = "u-officer"
COLLATERAL = "s01-col-1"
URL = f"{APP}/flood-determination-completions"


def post(api, path, data):
    response = api.post(path, data, USER)
    assert response.status_code == 200, response.text
    return response.json()


def child(api, kind, **values):
    return post(
        api,
        f"/entities/collateral/{COLLATERAL}/children/{kind}",
        {"values": values, "source": "document", "verification_status": "documented"},
    )["entity_id"]


def form(api, structure, name):
    document = post(api, "/documents", {"document_type": "flood_determination_form", "source": name})["document_id"]
    determination = child(api, "flood_determination", structure_id=structure, sfhdf_document_id=document, in_sfha="N")
    return determination, document


def rows(api):
    response = api.get(f"{APP}/deadlines", USER)
    assert response.status_code == 200, response.text
    return {row["deadline_id"]: row for row in response.json()["legal"] if row["deadline_rule_id"] == "DL-26"}


def body(deadline, determination, document):
    return {"deadline_id": deadline, "flood_determination_id": determination, "evidence_document_id": document}


@pytest.mark.operation("flood.record_determination_completion")
@pytest.mark.spec("DL-26", "AT-36")
def test_recur_flood_completion_uses_exact_duty_form_and_document(api):
    structure = child(api, "structure", physical_building_id="FLOOD-BUILDING-A", residential_units=1)
    determination, document = form(api, structure, "demo-sfhdf-A")
    post(api, f"{APP}/determinations/run", {})
    (deadline,) = rows(api).values()
    assert deadline["status"] == "open"
    response = post(api, URL, body(deadline["deadline_id"], determination, document))
    event_id = response["event_id"]
    assert rows(api)[deadline["deadline_id"]]["satisfied_by_event_id"] == event_id
    assert post(api, URL, body(deadline["deadline_id"], determination, document))["event_id"] == event_id


@pytest.mark.operation("flood.record_determination_completion", "deadlines.record_condition")
@pytest.mark.spec("DL-26", "AT-36")
def test_recur_flood_completion_rejects_sibling_and_old_unscoped_event(api):
    first = child(api, "structure", physical_building_id="FLOOD-BUILDING-A", residential_units=1)
    first_form, first_doc = form(api, first, "demo-sfhdf-A")
    post(api, f"{APP}/determinations/run", {})
    (first_duty,) = rows(api).values()
    event = post(api, URL, body(first_duty["deadline_id"], first_form, first_doc))["event_id"]
    second = child(api, "structure", physical_building_id="FLOOD-BUILDING-B", residential_units=1)
    second_form, second_doc = form(api, second, "demo-sfhdf-B")
    post(api, f"{APP}/determinations/run", {})
    found = rows(api)
    assert found[first_duty["deadline_id"]]["satisfied_by_event_id"] == event
    (second_duty,) = [row for row in found.values() if row["deadline_id"] != first_duty["deadline_id"]]
    assert second_duty["status"] == "open"
    wrong = api.post(URL, body(second_duty["deadline_id"], first_form, first_doc), USER)
    assert wrong.status_code != 200
    wrong_doc = api.post(URL, body(second_duty["deadline_id"], second_form, first_doc), USER)
    assert wrong_doc.status_code != 200
    post(api, f"{APP}/conditions", {"condition": "flood_determination_completed", "evidence_document_id": first_doc})
    assert rows(api)[second_duty["deadline_id"]]["status"] == "open"
    for _ in range(10):
        post(api, f"{APP}/determinations/run", {})
    assert rows(api)[second_duty["deadline_id"]]["status"] == "open"
    completed = post(api, URL, body(second_duty["deadline_id"], second_form, second_doc))["event_id"]
    assert rows(api)[second_duty["deadline_id"]]["satisfied_by_event_id"] == completed


@pytest.mark.operation("flood.record_determination_completion")
@pytest.mark.spec("DL-26", "AT-36")
def test_recur_flood_completion_refuses_other_application_and_non_form_document(api):
    structure = child(api, "structure", physical_building_id="FLOOD-BUILDING-A", residential_units=1)
    good_form, good_document = form(api, structure, "demo-sfhdf-A")
    unrelated_doc = post(api, "/documents", {"document_type": "note", "source": "demo-note"})["document_id"]
    bad_form = child(api, "flood_determination", structure_id=structure, sfhdf_document_id=unrelated_doc, in_sfha="N")
    post(api, f"{APP}/determinations/run", {})
    (deadline,) = rows(api).values()
    other = post(api, "/applications", {"channel": "in_person"})["application_id"]
    wrong_app = api.post(
        f"/applications/{other}/flood-determination-completions",
        body(deadline["deadline_id"], good_form, good_document),
        USER,
    )
    assert wrong_app.status_code != 200
    wrong_type = api.post(URL, body(deadline["deadline_id"], bad_form, unrelated_doc), USER)
    assert wrong_type.status_code != 200
    assert rows(api)[deadline["deadline_id"]]["status"] == "open"
    valid_form, valid_document = form(api, structure, "demo-sfhdf-replacement")
    post(api, f"{APP}/determinations/run", {})
    completed = post(api, URL, body(deadline["deadline_id"], valid_form, valid_document))["event_id"]
    assert rows(api)[deadline["deadline_id"]]["satisfied_by_event_id"] == completed
