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


def test_respa_x_manual_record_and_simulation_remain_scoped_review(api):
    payload = {
        "rule": "DL-37",
        "trigger_kind": "sufficient_information",
        "trigger_at": "2027-02-22T10:00:00-06:00",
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


@pytest.mark.parametrize(("rule", "trigger_kind", "form_url", "late"), [
    ("DL-36", "written_application", "https://files.consumerfinance.gov/f/201503_cfpb_your-home-loan-toolkit-web.pdf", False),
    ("DL-37", "sufficient_information", "https://www.consumerfinance.gov/rules-policy/regulations/1024/c/", False),
    ("DL-37", "sufficient_information", "https://www.consumerfinance.gov/rules-policy/regulations/1024/c/", True),
    ("DL-38", "settlement", "https://www.consumerfinance.gov/rules-policy/regulations/1024/a/", False),
])
def test_respa_x_documented_corporate_request_has_persisted_typed_occurrence(api, rule, trigger_kind, form_url, late):
    from tests.api.respa_fixture import attest_home

    changed = api.post(f"/entities/party/{PARTY}/facts",
                       {"values": {"party_kind": "legal_entity", "entity_type": "corporation"},
                        "source": "document", "change_reason": "Synthetic corporate borrower"}, USER)
    assert changed.status_code == 200, changed.text
    attest_home(api, APP, REQUEST, "s01-cl-1", "s01-col-1", USER, "2027-02-22")
    d = doc(api, "Fictional non-integrated corporation loan agreement")
    body = {"kind": "transaction", "document_id": d, "as_of_date": "2027-02-22",
            "change_reason": "Correct non-integrated synthetic entity borrower transaction",
            "evidence": {"source": ("Fictional refinance loan agreement" if rule == "DL-38" else "Fictional corporation purchase loan agreement"), "kind": "ordinary",
                         "assistance_3h": False, "integrated_disclosure_applicable": False}}
    response = api.post(f"/applications/{APP}/credit-requests/{REQUEST}/respa-evidence", body, USER)
    assert response.status_code == 200, response.text
    assert api.post(f"/applications/{APP}/determinations/run", {}, USER).status_code == 200
    data = {"rule": rule, "trigger_kind": trigger_kind,
            "trigger_at": "2027-02-22T10:00:00-06:00", "trigger_document_id": doc(api, "Synthetic receipt"),
            "route_document_id": doc(api, "Synthetic corporate organizational and consumer purpose record"),
            "route_basis": "corporation_consumer_nontrust", "purchase_basis": ("refinance" if rule == "DL-38" else "purchase_one_to_four"),
            "settlement_all_attend": True, "settlement_transaction": "no_seller_refinance",
            "settlement_lender_is_agent": True, "settlement_meeting_held": True, "settlement_waiver": False,
            "calendar_document_id": doc(api, "Synthetic office calendar"),
            "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"],
            "calendar_through": "2027-02-25", "recipient_party_id": PARTY}
    response = api.post(f"{BASE}/occurrences", data, USER)
    assert response.status_code == 200, response.text
    event = response.json()["event_id"]
    status = api.get(f"{BASE}/occurrences/{event}", USER).json()
    assert status["status"] == "missed", status
    deadlines = api.get(f"/applications/{APP}/deadlines", USER).json()["legal"]
    row = next(row for row in deadlines if row["deadline_rule_id"] == rule and row["trigger_event_id"] == event)
    assert (row["status"], row["subject_id"]) == ("missed", REQUEST)
    deadline_id = row["deadline_id"]
    provision = {"trigger_event_id": event, "recipient_party_id": PARTY,
                 "provided_at": ("2027-02-26T10:00:00-06:00" if late else ("2027-02-22T10:00:00-06:00" if rule == "DL-38" else "2027-02-24T10:00:00-06:00")), "delivery_method": "in_person",
                 "source_kind": "official_document", "official_source_url": form_url,
                 "content_version": "synthetic-appendix-c-test", "document_id": doc(api, "Controlled form fixture"),
                 "provision_document_id": doc(api, "Synthetic signed provision receipt")}
    response = api.post(f"{BASE}/provisions", provision, USER)
    assert response.status_code == 200, response.text
    assert api.get(f"{BASE}/occurrences/{event}", USER).json()["status"] == ("missed" if late else "met")
    row = next(row for row in api.get(f"/applications/{APP}/deadlines", USER).json()["legal"]
               if row["deadline_rule_id"] == rule and row["trigger_event_id"] == event)
    assert (row["status"], row["deadline_id"]) == ("missed" if late else "met", deadline_id)
    updated = api.post(f"/entities/party/{PARTY}/facts",
                       {"values": {"party_kind": "individual"}, "source": "document",
                        "change_reason": "Correct borrower identity"}, USER)
    assert updated.status_code == 200, updated.text
    assert api.post(f"/applications/{APP}/determinations/run", {}, USER).status_code == 200
    assert api.get(f"{BASE}/occurrences/{event}", USER).json()["status"] == "review"


def test_respa_x_rejects_false_official_source_and_reclassifies_stale_route(api):
    payload = {
        "rule": "DL-37", "trigger_kind": "sufficient_information",
        "trigger_at": "2027-02-22T10:00:00-06:00", "recipient_party_id": PARTY,
        "trigger_document_id": doc(api, "Request evidence"), "route_document_id": doc(api, "Route evidence"),
        "calendar_document_id": doc(api, "Calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"], "calendar_through": "2027-02-25",
    }
    event = api.post(f"{BASE}/occurrences", payload, USER).json()["event_id"]
    proof = {"trigger_event_id": event, "recipient_party_id": PARTY,
             "provided_at": "2027-02-24T10:00:00-06:00", "delivery_method": "in_person",
             "source_kind": "official_document", "official_source_url": "https://example.org/fake",
             "content_version": "v1", "document_id": doc(api, "Unsupported content"),
             "provision_document_id": doc(api, "Receipt")}
    assert api.post(f"{BASE}/provisions", proof, USER).status_code == 422


def test_respa_x_multiple_primary_borrowers_require_review(api):
    other = api.post(
        f"/applications/{APP}/parties",
        {"party": {"party_kind": "individual", "legal_name": "Fictional Co-Borrower"},
         "role": "co_applicant", "liability": "primary", "signs_note": True}, USER,
    )
    assert other.status_code == 200, other.text
    payload = {
        "rule": "DL-37", "trigger_kind": "sufficient_information",
        "trigger_at": "2027-02-22T10:00:00-06:00", "recipient_party_id": PARTY,
        "trigger_document_id": doc(api, "Request evidence"), "route_document_id": doc(api, "Route evidence"),
        "calendar_document_id": doc(api, "Calendar"),
        "office_open_dates": ["2027-02-23", "2027-02-24", "2027-02-25"], "calendar_through": "2027-02-25",
    }
    response = api.post(f"{BASE}/occurrences", payload, USER)
    assert response.status_code == 422, response.text
