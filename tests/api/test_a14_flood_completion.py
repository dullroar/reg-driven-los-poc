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
    option_data = api.get(f"{APP}/flood-determination-completion-options", USER).json()["items"]
    second_choice = next(item for item in option_data if item["deadline_id"] == second_duty["deadline_id"])
    assert second_choice["building_label"] == "Building 2"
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


@pytest.mark.operation("flood.determination_completion_options")
@pytest.mark.spec("DL-26", "AT-36")
def test_recur_flood_options_require_matching_sfhdf_before_action(api):
    structure = child(api, "structure", physical_building_id="FLOOD-BUILDING-A", residential_units=1)
    post(api, f"{APP}/determinations/run", {})
    (deadline,) = rows(api).values()
    path = f"{APP}/flood-determination-completion-options"
    before = api.get(path, USER)
    assert before.status_code == 200, before.text
    assert not [
        item for item in before.json()["items"] if item["deadline_id"] == deadline["deadline_id"] and item["forms"]
    ]
    determination, document = form(api, structure, "demo-sfhdf-A")
    post(api, f"{APP}/determinations/run", {})
    after = api.get(path, USER)
    assert after.status_code == 200, after.text
    (item,) = [item for item in after.json()["items"] if item["deadline_id"] == deadline["deadline_id"]]
    assert item["building_label"] and item["credit_request_id"]
    assert any(
        option["flood_determination_id"] == determination and option["evidence_document_id"] == document
        for option in item["forms"]
    )


@pytest.mark.operation("flood.determination_completion_options", "flood.record_determination_completion")
def test_recur_flood_completion_roles_and_options_share_the_same_evidence(api):
    structure = child(api, "structure", physical_building_id="FLOOD-BUILDING-A", residential_units=1)
    determination, document = form(api, structure, "demo-sfhdf-A")
    post(api, f"{APP}/determinations/run", {})
    (deadline,) = rows(api).values()
    path = f"{APP}/flood-determination-completion-options"
    for user in ("u-officer", "u-comp", "u-csr", "u-exam"):
        assert api.get(path, user).status_code == 200
    for user in ("u-csr", "u-exam"):
        assert api.post(URL, body(deadline["deadline_id"], determination, document), user).status_code == 403
    done = api.post(URL, body(deadline["deadline_id"], determination, document), "u-comp")
    assert done.status_code == 200, done.text
    assert rows(api)[deadline["deadline_id"]]["satisfied_by_event_id"] == done.json()["event_id"]


@pytest.mark.operation("flood.record_determination_completion", "flood.determination_completion_options")
def test_recur_reversal_refuses_old_form_or_new_upload_of_old_determination(api, db_path):
    from datetime import timedelta

    from los.runtime import close_runtime
    from los.workflow.events import record_event
    from tests.api.test_decisions import NOW, runtime

    structure = child(api, "structure", physical_building_id="FLOOD-BUILDING-A", residential_units=1)
    old_form, old_document = form(api, structure, "original-form")
    post(api, f"{APP}/determinations/run", {})
    (prior,) = rows(api).values()
    old_event = post(api, URL, body(prior["deadline_id"], old_form, old_document))["event_id"]
    rt = runtime(db_path)
    try:
        record_event(rt, "s01-app-1", "EV-10", by=USER, payload={"decision": "deny"})
        record_event(rt, "s01-app-1", "committee_decision_made", by=USER, payload={"upheld": False})
    finally:
        close_runtime(rt)
    post(api, f"{APP}/determinations/run", {})
    current = rows(api)
    assert current[prior["deadline_id"]]["satisfied_by_event_id"] == old_event
    (fresh,) = [row for row in current.values() if row["deadline_id"] != prior["deadline_id"]]
    assert api.post(URL, body(fresh["deadline_id"], old_form, old_document), USER).status_code != 200
    later = NOW + timedelta(days=2)
    rt = runtime(db_path)
    try:
        rt.conn.execute("UPDATE app_setting SET value = ? WHERE key = 'demo_now'", (later.isoformat(),))
    finally:
        close_runtime(rt)
    new_document = post(api, "/documents", {"document_type": "flood_determination_form", "source": "old-form-upload"})[
        "document_id"
    ]
    relabeled = child(
        api,
        "flood_determination",
        structure_id=structure,
        sfhdf_document_id=new_document,
        in_sfha="N",
        determination_date="2000-01-01",
    )
    assert api.post(URL, body(fresh["deadline_id"], relabeled, new_document), USER).status_code != 200
    options_response = api.get(f"{APP}/flood-determination-completion-options", USER)
    assert options_response.status_code == 200
    assert not [
        form
        for item in options_response.json()["items"]
        if item["deadline_id"] == fresh["deadline_id"]
        for form in item["forms"]
        if form["flood_determination_id"] in (old_form, relabeled)
    ]
    assert rows(api)[fresh["deadline_id"]]["status"] == "open"
    fresh_document = post(api, "/documents", {"document_type": "flood_determination_form", "source": "new-form"})[
        "document_id"
    ]
    fresh_form = child(
        api,
        "flood_determination",
        structure_id=structure,
        sfhdf_document_id=fresh_document,
        in_sfha="N",
        determination_date=later.date().isoformat(),
    )
    post(api, f"{APP}/determinations/run", {})
    completed = post(api, URL, body(fresh["deadline_id"], fresh_form, fresh_document))["event_id"]
    assert rows(api)[fresh["deadline_id"]]["satisfied_by_event_id"] == completed


@pytest.mark.operation("flood.record_seller_assurance")
@pytest.mark.spec("DL-27", "073")
def test_seller_assurance_is_scoped_and_checks_proposed_closing(api):
    from pathlib import Path
    from shutil import copytree

    from los.db.loader import load_seed
    from los.operations import open_session
    from los.rules.engine import run_rules

    seed = api.db.parent / "flood-seed"
    copytree(Path.cwd() / "data" / "seed" / "s06-flood-home", seed / "s06-flood-home")
    app = "/applications/s06-app-1"
    with open_session(api.db) as rt:
        load_seed(rt.conn, rt.catalog, rt.store, seed)
        run_rules(rt, "s06-app-1", by=USER)
    document = post(api, "/documents", {"document_type": "flood_seller_assurance", "source": "sample assurance"})[
        "document_id"
    ]
    legal = api.get(f"{app}/deadlines", USER).json()["legal"]
    duty = next(item for item in legal if item["deadline_rule_id"] == "DL-27" and item["status"] == "open")
    endpoint = f"{app}/flood-seller-assurances"
    payload = {
        "deadline_id": duty["deadline_id"],
        "recipient_party_id": "s06-party-1",
        "transaction_kind": "sale",
        "seller_name": "Sample Seller",
        "notice_given_on": "2027-03-01",
        "assurance_received_on": "2027-03-01",
        "transaction_on": "2027-03-11",
        "document_id": document,
        "satisfactory": True,
    }
    assert api.post(endpoint, payload, "u-csr").status_code == 403
    assert api.post(endpoint, {**payload, "recipient_party_id": "not-this-borrower"}, USER).status_code != 200
    assert api.post(endpoint, {**payload, "satisfactory": False}, USER).status_code != 200
    other_doc = post(api, "/documents", {"document_type": "flood_seller_assurance", "source": "other case"})[
        "document_id"
    ]
    with open_session(api.db) as rt:
        from los.workflow.events import record_event

        record_event(rt, "s01-app-1", "EV-01", by=USER, evidence=[other_doc])
    assert api.post(endpoint, {**payload, "document_id": other_doc}, USER).status_code != 200
    recorded = post(api, endpoint, payload)
    assert recorded["event_id"]
    for day, held in (("2027-03-05", True), ("2027-03-11", False), ("2027-03-12", True)):
        response = api.get(f"{app}/gates/G-05", USER, consummation_date=day)
        assert response.status_code == 200, response.text
        codes = {item["code"] for item in response.json()["blockers"]}
        assert ("DL-27_NOT_MET" in codes) is held
    assert post(api, endpoint, payload)["event_id"] == recorded["event_id"]
    sent = post(
        api,
        f"{app}/notices/N-06/send",
        {"recipient_party_id": "s06-party-1", "method": "us_mail", "credit_request_id": "s06-cr-1"},
    )
    communication = sent["communication_ids"][0]
    post(
        api,
        f"/communications/{communication}/receipt",
        {"received_on": "2027-03-01", "evidence": "actual", "receipt_note": "Signed receipt"},
    )
    response = api.get(f"{app}/gates/G-05", USER, consummation_date="2027-03-12")
    assert "DL-27_NOT_MET" not in {item["code"] for item in response.json()["blockers"]}
    assert api.post(f"{APP}/flood-seller-assurances", payload, USER).status_code != 200
    stale = api.post(
        "/entities/flood_determination/s06-fd-1/facts",
        {"values": {"flood_zone": "a"}, "source": "document", "change_reason": "Correct flood zone"},
        USER,
    )
    assert stale.status_code == 200, stale.text
    response = api.get(f"{app}/gates/G-05", USER, consummation_date="2027-03-11")
    assert "DL-27_NOT_MET" in {item["code"] for item in response.json()["blockers"]}
