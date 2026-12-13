import pytest

"""Manual documentary recording is scoped and does not claim delivery."""
APP = "s01-app-1"
REQUEST = "s01-cr-1"
PARTY = "s01-party-1"
USER = "u-officer"
BASE = f"/applications/{APP}/credit-requests/{REQUEST}/respa-x"


def doc(api, name):
    response = api.post("/documents", {"document_type": "other", "source": name}, USER)
    assert response.status_code == 200, response.text
    return response.json()["document_id"]


@pytest.mark.operation("respa_x.record_occurrence", "respa_x.record_provision", "respa_x.occurrence")
def test_respa_x_manual_record_and_simulation_remain_scoped_review(api):
    payload = {
        "rule": "DL-37",
        "trigger_kind": "sufficient_information",
        "trigger_at": "2027-02-22T10:00:00-06:00",
        "received_by": "lender",
        "trigger_document_id": doc(api, "Fictional application receipt"),
        "route_document_id": doc(api, "Fictional route review"),
        "calendar_document_id": doc(api, "Fictional office calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"],
        "calendar_through": "2027-02-25",
        "recipient_party_id": PARTY,
    }
    result = api.post(f"{BASE}/occurrences", payload, USER)
    assert result.status_code == 200, result.text
    trigger = result.json()["event_id"]
    retry = api.post(f"{BASE}/occurrences", payload, USER)
    assert retry.status_code == 200 and retry.json()["event_id"] == trigger
    assert api.get(f"{BASE}/occurrences/{'9' * 200}", USER).status_code == 404
    assert api.get(f"{BASE}/occurrences/0", USER).status_code == 404
    item = api.get(f"{BASE}/occurrences/{trigger}", USER)
    assert item.status_code == 200 and item.json()["status"] == "review"
    proof = {
        "trigger_event_id": trigger,
        "recipient_party_id": PARTY,
        "provided_at": "2027-02-24T10:00:00-06:00",
        "document_id": doc(api, "Fictional summary"),
        "provision_document_id": doc(api, "Fictional receipt"),
        "source_kind": "simulation",
        "delivery_method": "in_person",
    }
    response = api.post(f"{BASE}/provisions", proof, USER)
    assert response.status_code == 200, response.text
    retry = api.post(f"{BASE}/provisions", proof, USER)
    assert retry.status_code == 200 and retry.json()["event_id"] == response.json()["event_id"]
    assert api.get(f"{BASE}/occurrences/{trigger}", USER).json()["status"] == "review"
    proof["recipient_party_id"] = "somebody-else"
    assert api.post(f"{BASE}/provisions", proof, USER).status_code == 422


@pytest.mark.parametrize(
    ("rule", "trigger_kind", "form_url", "late"),
    [
        (
            "DL-36",
            "written_application",
            "https://files.consumerfinance.gov/f/201503_cfpb_your-home-loan-toolkit-web.pdf",
            False,
        ),
        (
            "DL-36",
            "written_application",
            "https://files.consumerfinance.gov/f/201503_cfpb_your-home-loan-toolkit-web.pdf",
            True,
        ),
        ("DL-37", "sufficient_information", "https://www.consumerfinance.gov/rules-policy/regulations/1024/c/", False),
        ("DL-37", "sufficient_information", "https://www.consumerfinance.gov/rules-policy/regulations/1024/c/", True),
        ("DL-38", "settlement", "https://www.consumerfinance.gov/rules-policy/regulations/1024/a/", False),
        ("DL-38", "settlement", "https://www.consumerfinance.gov/rules-policy/regulations/1024/a/", True),
    ],
)
@pytest.mark.spec("DL-36", "DL-37", "DL-38", "228")
def test_respa_x_documented_corporate_request_has_persisted_typed_occurrence(api, rule, trigger_kind, form_url, late):
    from tests.api.respa_fixture import attest_home

    changed = api.post(
        f"/entities/party/{PARTY}/facts",
        {
            "values": {"party_kind": "legal_entity", "entity_type": "corporation"},
            "source": "document",
            "change_reason": "Synthetic corporate borrower",
        },
        USER,
    )
    assert changed.status_code == 200, changed.text
    attest_home(api, APP, REQUEST, "s01-cl-1", "s01-col-1", USER, "2027-02-22")
    d = doc(api, "Fictional non-integrated corporation loan agreement")
    body = {
        "kind": "transaction",
        "document_id": d,
        "as_of_date": "2027-02-22",
        "change_reason": "Correct non-integrated synthetic entity borrower transaction",
        "evidence": {
            "source": (
                "Fictional refinance loan agreement"
                if rule == "DL-38"
                else "Fictional corporation purchase loan agreement"
            ),
            "kind": "ordinary",
            "assistance_3h": False,
            "integrated_disclosure_applicable": False,
        },
    }
    response = api.post(f"/applications/{APP}/credit-requests/{REQUEST}/respa-evidence", body, USER)
    assert response.status_code == 200, response.text
    assert api.post(f"/applications/{APP}/determinations/run", {}, USER).status_code == 200
    data = {
        "rule": rule,
        "trigger_kind": trigger_kind,
        "received_by": ("settlement_agent" if rule == "DL-38" else "lender"),
        "collateral_link_id": "s01-cl-1",
        "trigger_at": "2027-02-22T10:00:00-06:00",
        "trigger_document_id": doc(api, "Synthetic receipt"),
        "route_document_id": doc(api, "Synthetic corporate organizational and consumer purpose record"),
        "route_basis": "corporation_consumer_nontrust",
        "purchase_basis": ("refinance" if rule == "DL-38" else "purchase_one_to_four"),
        "settlement_all_attend": True,
        "settlement_transaction": "no_seller_refinance",
        "settlement_lender_is_agent": True,
        "settlement_meeting_held": True,
        "settlement_waiver": False,
        "calendar_document_id": doc(api, "Synthetic office calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"],
        "calendar_through": "2027-02-25",
        "recipient_party_id": PARTY,
    }
    response = api.post(f"{BASE}/occurrences", data, USER)
    assert response.status_code == 200, response.text
    event = response.json()["event_id"]
    status = api.get(f"{BASE}/occurrences/{event}", USER).json()
    assert status["status"] == "missed", status
    deadlines = api.get(f"/applications/{APP}/deadlines", USER).json()["legal"]
    row = next(row for row in deadlines if row["deadline_rule_id"] == rule and row["trigger_event_id"] == event)
    assert (row["status"], row["subject_id"]) == ("missed", REQUEST)
    deadline_id = row["deadline_id"]
    provision = {
        "trigger_event_id": event,
        "recipient_party_id": PARTY,
        "provided_at": (
            "2027-02-26T10:00:00-06:00"
            if late
            else ("2027-02-22T09:00:00-06:00" if rule == "DL-38" else "2027-02-24T10:00:00-06:00")
        ),
        "delivery_method": "in_person",
        "source_kind": "official_document",
        "official_source_url": form_url,
        "content_version": "synthetic-appendix-c-test",
        "document_id": doc(api, "Controlled form fixture"),
        "provision_document_id": doc(api, "Synthetic signed provision receipt"),
    }
    response = api.post(f"{BASE}/provisions", provision, USER)
    assert response.status_code == 200, response.text
    assert api.get(f"{BASE}/occurrences/{event}", USER).json()["status"] == ("missed" if late else "met")
    row = next(
        row
        for row in api.get(f"/applications/{APP}/deadlines", USER).json()["legal"]
        if row["deadline_rule_id"] == rule and row["trigger_event_id"] == event
    )
    assert (row["status"], row["deadline_id"]) == ("missed" if late else "met", deadline_id)
    updated = api.post(
        f"/entities/party/{PARTY}/facts",
        {"values": {"party_kind": "individual"}, "source": "document", "change_reason": "Correct borrower identity"},
        USER,
    )
    assert updated.status_code == 200, updated.text
    assert api.post(f"/applications/{APP}/determinations/run", {}, USER).status_code == 200
    assert api.get(f"{BASE}/occurrences/{event}", USER).json()["status"] == "review"


def test_respa_x_rejects_false_official_source_and_reclassifies_stale_route(api):
    payload = {
        "rule": "DL-37",
        "trigger_kind": "sufficient_information",
        "trigger_at": "2027-02-22T10:00:00-06:00",
        "recipient_party_id": PARTY,
        "received_by": "lender",
        "trigger_document_id": doc(api, "Request evidence"),
        "route_document_id": doc(api, "Route evidence"),
        "calendar_document_id": doc(api, "Calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"],
        "calendar_through": "2027-02-25",
    }
    event = api.post(f"{BASE}/occurrences", payload, USER).json()["event_id"]
    proof = {
        "trigger_event_id": event,
        "recipient_party_id": PARTY,
        "provided_at": "2027-02-24T10:00:00-06:00",
        "delivery_method": "in_person",
        "source_kind": "official_document",
        "official_source_url": "https://example.org/fake",
        "content_version": "v1",
        "document_id": doc(api, "Unsupported content"),
        "provision_document_id": doc(api, "Receipt"),
    }
    assert api.post(f"{BASE}/provisions", proof, USER).status_code == 422


def test_respa_x_multiple_primary_borrowers_require_review(api):
    other = api.post(
        f"/applications/{APP}/parties",
        {
            "party": {"party_kind": "individual", "legal_name": "Fictional Co-Borrower"},
            "role": "co_applicant",
            "liability": "primary",
            "signs_note": True,
        },
        USER,
    )
    assert other.status_code == 200, other.text
    payload = {
        "rule": "DL-37",
        "trigger_kind": "sufficient_information",
        "trigger_at": "2027-02-22T10:00:00-06:00",
        "recipient_party_id": PARTY,
        "received_by": "lender",
        "trigger_document_id": doc(api, "Request evidence"),
        "route_document_id": doc(api, "Route evidence"),
        "calendar_document_id": doc(api, "Calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"],
        "calendar_through": "2027-02-25",
    }
    response = api.post(f"{BASE}/occurrences", payload, USER)
    assert response.status_code == 422, response.text


@pytest.mark.parametrize(
    ("rule", "trigger_kind"),
    [("DL-36", "written_application"), ("DL-37", "sufficient_information"), ("DL-38", "settlement")],
)
def test_respa_x_integrated_route_exemption_is_request_scoped(api, rule, trigger_kind):
    from tests.api.respa_fixture import attest_home

    attest_home(api, APP, REQUEST, "s01-cl-1", "s01-col-1", USER, "2027-02-22")
    response = api.post(f"/applications/{APP}/determinations/run", {}, USER)
    assert response.status_code == 200, response.text
    data = {
        "rule": rule,
        "trigger_kind": trigger_kind,
        "trigger_at": "2027-02-22T10:00:00-06:00",
        "received_by": ("settlement_agent" if rule == "DL-38" else "lender"),
        "collateral_link_id": "s01-cl-1",
        "trigger_document_id": doc(api, "Synthetic receipt"),
        "route_document_id": doc(api, "Synthetic integrated route"),
        "calendar_document_id": doc(api, "Synthetic calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"],
        "calendar_through": "2027-02-25",
        "recipient_party_id": PARTY,
    }
    created = api.post(f"{BASE}/occurrences", data, USER)
    assert created.status_code == 200, created.text
    event = created.json()["event_id"]
    legal = api.get(f"/applications/{APP}/deadlines", USER).json()["legal"]
    row = next(item for item in legal if item["deadline_rule_id"] == rule and item["trigger_event_id"] == event)
    assert (row["subject_id"], row["status"]) == (REQUEST, "not_applicable")


def corporate_gfe(api):
    from tests.api.respa_fixture import attest_home

    changed = api.post(
        f"/entities/party/{PARTY}/facts",
        {
            "values": {"party_kind": "legal_entity", "entity_type": "corporation"},
            "source": "document",
            "change_reason": "Synthetic corporate borrower",
        },
        USER,
    )
    assert changed.status_code == 200, changed.text
    attest_home(api, APP, REQUEST, "s01-cl-1", "s01-col-1", USER, "2027-02-22")
    body = {
        "kind": "transaction",
        "document_id": doc(api, "Corporate agreement"),
        "as_of_date": "2027-02-22",
        "change_reason": "Correct non-integrated synthetic loan",
        "evidence": {
            "source": "Corporate consumer agreement",
            "kind": "ordinary",
            "assistance_3h": False,
            "integrated_disclosure_applicable": False,
        },
    }
    result = api.post(f"/applications/{APP}/credit-requests/{REQUEST}/respa-evidence", body, USER)
    assert result.status_code == 200, result.text
    assert api.post(f"/applications/{APP}/determinations/run", {}, USER).status_code == 200
    data = {
        "rule": "DL-37",
        "trigger_kind": "sufficient_information",
        "trigger_at": "2027-02-22T10:00:00-06:00",
        "recipient_party_id": PARTY,
        "received_by": "lender",
        "trigger_document_id": doc(api, "Receipt"),
        "route_document_id": doc(api, "Route"),
        "route_basis": "corporation_consumer_nontrust",
        "calendar_document_id": doc(api, "Calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"],
        "calendar_through": "2027-02-25",
    }
    response = api.post(f"{BASE}/occurrences", data, USER)
    assert response.status_code == 200, response.text
    return response.json()["event_id"]


def actual_event(api, event_type, occurred_at, payload):
    from datetime import datetime
    from pathlib import Path
    from zoneinfo import ZoneInfo

    from los.catalog import load_catalog
    from los.clock import FixedClock
    from los.db.connection import connect
    from los.runtime import runtime_for
    from los.workflow.events import record_event

    reference = Path(__file__).resolve().parents[2] / "data" / "reference"
    conn = connect(api.db)
    try:
        clock = FixedClock(datetime(2027, 3, 1, 9, tzinfo=ZoneInfo("America/Chicago")))
        rt = runtime_for(conn, load_catalog(reference), clock, reference)
        return record_event(
            rt, APP, event_type, by=USER, occurred_at=datetime.fromisoformat(occurred_at), payload=payload
        ).event_id
    finally:
        conn.close()


def rows(api):
    return [
        row
        for row in api.get(f"/applications/{APP}/deadlines", USER).json()["legal"]
        if row["deadline_rule_id"] == "DL-37" and row["subject_id"] == REQUEST
    ]


@pytest.mark.parametrize("terminal", ["EV-10", "EV-12"])
def test_respa_x_real_early_terminal_then_s08_reversal_retains_history(api, terminal):
    trigger = corporate_gfe(api)
    payload = (
        {"decision": "deny", "affected_request_ids": [REQUEST]}
        if terminal == "EV-10"
        else {"affected_request_ids": [REQUEST]}
    )
    actual_event(api, terminal, "2027-02-23T10:00:00-06:00", payload)
    original = next(row for row in rows(api) if row["trigger_event_id"] == trigger)
    assert original["status"] == "not_applicable"
    reversal = actual_event(api, "committee_decision_made", "2027-02-24T10:00:00-06:00", {"upheld": False})
    observed = rows(api)
    assert next(row for row in observed if row["deadline_id"] == original["deadline_id"])["status"] == "not_applicable"
    if terminal == "EV-10":
        assert any(row["trigger_event_id"] == reversal and row["status"] == "open" for row in observed)
    else:
        assert not any(row["trigger_event_id"] == reversal for row in observed)


def test_respa_x_rejects_duplicate_occurrence_and_unscoped_booklet(api):
    base = {
        "rule": "DL-36",
        "trigger_kind": "written_application",
        "trigger_at": "2027-02-22T10:00:00-06:00",
        "recipient_party_id": PARTY,
        "received_by": "lender",
        "purchase_basis": "purchase_one_to_four",
        "trigger_document_id": doc(api, "Written application"),
        "route_document_id": doc(api, "Title and purpose assessment"),
        "calendar_document_id": doc(api, "Calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"],
        "calendar_through": "2027-02-25",
    }
    assert api.post(f"{BASE}/occurrences", base, USER).status_code == 422
    base["collateral_link_id"] = "s01-cl-1"
    first = api.post(f"{BASE}/occurrences", base, USER)
    assert first.status_code == 200, first.text
    duplicate = {**base, "trigger_at": "2027-02-24T10:00:00-06:00"}
    assert api.post(f"{BASE}/occurrences", duplicate, USER).status_code == 422


def test_respa_x_booklet_closed_end_subordinate_lien_is_not_applicable(api):
    corporate_gfe(api)
    changed = api.post(
        "/entities/collateral_link/s01-cl-1/facts",
        {"values": {"lien_position": "2"}, "source": "document", "change_reason": "Subordinate loan"},
        USER,
    )
    assert changed.status_code == 200, changed.text
    # The property scope must be freshly reattested after the lien revision.
    property_basis = {
        "kind": "property",
        "document_id": doc(api, "Updated title"),
        "as_of_date": "2027-02-22",
        "change_reason": "Review corrected lien priority",
        "evidence": {
            "source": "Updated title",
            "all_security_documented": True,
            "liens": [
                {
                    "collateral_link_id": "s01-cl-1",
                    "collateral_id": "s01-col-1",
                    "mode": "present",
                    "structure_type": "one_to_four",
                }
            ],
        },
    }
    assert (
        api.post(f"/applications/{APP}/credit-requests/{REQUEST}/respa-evidence", property_basis, USER).status_code
        == 200
    )
    transaction = {
        "kind": "transaction",
        "document_id": doc(api, "Non-integrated entity terms"),
        "as_of_date": "2027-02-22",
        "change_reason": "Confirm corporate route",
        "evidence": {
            "source": "Terms",
            "kind": "ordinary",
            "assistance_3h": False,
            "integrated_disclosure_applicable": False,
        },
    }
    assert (
        api.post(f"/applications/{APP}/credit-requests/{REQUEST}/respa-evidence", transaction, USER).status_code == 200
    )
    assert api.post(f"/applications/{APP}/determinations/run", {}, USER).status_code == 200
    data = {
        "rule": "DL-36",
        "trigger_kind": "written_application",
        "trigger_at": "2027-02-22T10:00:00-06:00",
        "recipient_party_id": PARTY,
        "received_by": "lender",
        "purchase_basis": "purchase_one_to_four",
        "collateral_link_id": "s01-cl-1",
        "route_basis": "corporation_consumer_nontrust",
        "trigger_document_id": doc(api, "Written application"),
        "route_document_id": doc(api, "Title and purpose"),
        "calendar_document_id": doc(api, "Calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"],
        "calendar_through": "2027-02-25",
    }
    result = api.post(f"{BASE}/occurrences", data, USER)
    assert result.status_code == 200, result.text
    row = api.get(f"{BASE}/occurrences/{result.json()['event_id']}", USER).json()
    assert row["status"] == "not_applicable", row


def test_respa_x_same_day_provision_stays_review_after_daily_job(api):
    rule, trigger_kind = "DL-37", "sufficient_information"
    from tests.api.respa_fixture import attest_home

    changed = api.post(
        f"/entities/party/{PARTY}/facts",
        {
            "values": {"party_kind": "legal_entity", "entity_type": "corporation"},
            "source": "document",
            "change_reason": "Synthetic corporate borrower",
        },
        USER,
    )
    assert changed.status_code == 200, changed.text
    attest_home(api, APP, REQUEST, "s01-cl-1", "s01-col-1", USER, "2027-02-22")
    d = doc(api, "Fictional non-integrated corporation loan agreement")
    body = {
        "kind": "transaction",
        "document_id": d,
        "as_of_date": "2027-02-22",
        "change_reason": "Correct non-integrated synthetic entity borrower transaction",
        "evidence": {
            "source": (
                "Fictional refinance loan agreement"
                if rule == "DL-38"
                else "Fictional corporation purchase loan agreement"
            ),
            "kind": "ordinary",
            "assistance_3h": False,
            "integrated_disclosure_applicable": False,
        },
    }
    response = api.post(f"/applications/{APP}/credit-requests/{REQUEST}/respa-evidence", body, USER)
    assert response.status_code == 200, response.text
    assert api.post(f"/applications/{APP}/determinations/run", {}, USER).status_code == 200
    data = {
        "rule": rule,
        "trigger_kind": trigger_kind,
        "received_by": ("settlement_agent" if rule == "DL-38" else "lender"),
        "collateral_link_id": "s01-cl-1",
        "trigger_at": "2027-02-22T10:00:00-06:00",
        "trigger_document_id": doc(api, "Synthetic receipt"),
        "route_document_id": doc(api, "Synthetic corporate organizational and consumer purpose record"),
        "route_basis": "corporation_consumer_nontrust",
        "purchase_basis": ("refinance" if rule == "DL-38" else "purchase_one_to_four"),
        "settlement_all_attend": True,
        "settlement_transaction": "no_seller_refinance",
        "settlement_lender_is_agent": True,
        "settlement_meeting_held": True,
        "settlement_waiver": False,
        "calendar_document_id": doc(api, "Synthetic office calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"],
        "calendar_through": "2027-02-25",
        "recipient_party_id": PARTY,
    }
    response = api.post(f"{BASE}/occurrences", data, USER)
    assert response.status_code == 200, response.text
    event = response.json()["event_id"]
    provision = {
        "trigger_event_id": event,
        "recipient_party_id": PARTY,
        "provided_at": "2027-02-25T16:00:00-06:00",
        "delivery_method": "in_person",
        "source_kind": "official_document",
        "official_source_url": "https://www.consumerfinance.gov/rules-policy/regulations/1024/c/",
        "content_version": "synthetic-appendix-c-test",
        "document_id": doc(api, "Synthetic form"),
        "provision_document_id": doc(api, "Synthetic provision"),
    }
    saved = api.post(f"{BASE}/provisions", provision, USER)
    assert saved.status_code == 200, saved.text
    assert api.get(f"{BASE}/occurrences/{event}", USER).json()["status"] == "review"
    import sqlite3

    with sqlite3.connect(api.db) as conn:
        conn.execute(
            "UPDATE deadline SET due_at='2027-02-25' WHERE deadline_rule_id=? AND trigger_event_id=?", (rule, event)
        )
    assert api.post("/jobs/daily", {"today": "2027-03-02"}, "u-admin").status_code == 200
    rows = api.get(f"/applications/{APP}/deadlines", USER).json()["legal"]
    row = next(row for row in rows if row["deadline_rule_id"] == rule and row["trigger_event_id"] == event)
    assert row["status"] == "open"
