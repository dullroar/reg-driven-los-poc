import json

from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc


def test_mla_owned_vehicle_personal_scope_needs_exact_documented_owner_and_current_terms(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {
                "requested_amount": "5000.00",
                "credit_form": "closed_end",
                "product_id": "other",
                "term_months": "24",
                "payment_frequency": "monthly",
            },
            "purposes": [
                {"use_of_proceeds": "other", "amount": "5000.00", "purpose_class": "personal_family_household"}
            ],
        },
        OFFICER,
    )
    assert made.status_code == 200, made.text
    req = made.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{req}/mla"
    asset = api.post(
        f"/credit-requests/{req}/collateral",
        {
            "collateral": {"collateral_type": "motor_vehicle", "owner_party_ids": json.dumps([PARTY])},
            "link": {"lien_position": "1"},
        },
        OFFICER,
    )
    assert asset.status_code == 200, asset.text
    car = asset.json()["collateral_id"]
    title = api.post("/documents", {"document_type": "title_evidence", "source": "Fictional vehicle title"}, OFFICER)
    assert title.status_code == 200, title.text
    body = {
        "purpose": "personal_loan",
        "financed_object": "",
        "secured_object": car,
        "cash_out": False,
        "consumer_credit": True,
        "reg_z_disclosures_apply": True,
        "written_installment_count": 24,
        "written_agreement_document_id": doc(api),
        "title_evidence_document_id": title.json()["document_id"],
        "source_document_id": doc(api),
        "source_reference": "Fictional existing ownership and personal credit",
    }
    assert (
        api.post(path + "/transaction", {**body, "title_evidence_document_id": "missing"}, OFFICER).status_code == 422
    )
    assert api.post(path + "/transaction", {**body, "title_evidence_document_id": doc(api)}, OFFICER).status_code == 422
    assert (
        api.post(
            path + "/transaction",
            {**body, "title_evidence_document_id": body["written_agreement_document_id"]},
            OFFICER,
        ).status_code
        == 422
    )
    assert api.post(path + "/transaction", {**body, "secured_object": "unrelated-car"}, OFFICER).status_code == 422
    assert api.post(path + "/transaction", {**body, "financed_object": car}, OFFICER).status_code == 422
    assert api.post(path + "/transaction", body, OFFICER).status_code == 200
    order = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional order",
    }
    assert api.post(path + "/own-status", order, OFFICER).status_code == 200

    def outcome():
        return next(
            r
            for r in api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
            if r["rule_id"] == "AR-21" and r["subject_id"] == req
        )["outcome"]

    assert outcome() == "covered"
    corrected = api.post(
        f"/entities/document/{title.json()['document_id']}/facts",
        {"values": {"document_type": "other"}, "source": "document", "change_reason": "Corrected document type"},
        OFFICER,
    )
    assert corrected.status_code == 200, corrected.text
    assert api.post(f"/applications/{APP}/determinations/run", {}, OFFICER).status_code == 200
    assert outcome() == "indeterminate"
    corrected = api.post(
        f"/entities/document/{title.json()['document_id']}/facts",
        {
            "values": {"document_type": "title_evidence"},
            "source": "document",
            "change_reason": "Corrected document type",
        },
        OFFICER,
    )
    assert corrected.status_code == 200, corrected.text
    assert api.post(path + "/transaction", body, OFFICER).status_code == 200
    assert outcome() == "covered"
    overview = api.get(f"/applications/{APP}", OFFICER).json()
    allocation = next(r for r in overview["credit_requests"] if r["credit_request_id"] == req)["purposes"][0][
        "purpose_allocation_id"
    ]
    change = api.post(
        f"/entities/purpose_allocation/{allocation}/facts",
        {
            "values": {"use_of_proceeds": "purchase_motor_vehicle"},
            "source": "document",
            "change_reason": "Corrected the use",
        },
        OFFICER,
    )
    assert change.status_code == 200, change.text
    assert outcome() == "indeterminate"
    assert api.post(path + "/transaction", body, OFFICER).status_code == 422
    change = api.post(
        f"/entities/purpose_allocation/{allocation}/facts",
        {"values": {"use_of_proceeds": "other"}, "source": "document", "change_reason": "Corrected the use"},
        OFFICER,
    )
    assert change.status_code == 200, change.text
    assert api.post(path + "/transaction", body, OFFICER).status_code == 200
    assert outcome() == "covered"
    changed = api.post(
        f"/entities/collateral/{car}/facts",
        {
            "values": {"owner_party_ids": json.dumps(["not-borrower"])},
            "source": "document",
            "change_reason": "Corrected owner",
        },
        OFFICER,
    )
    assert changed.status_code == 200, changed.text
    assert outcome() == "indeterminate"
    assert api.post(path + "/transaction", body, OFFICER).status_code == 422


def test_mla_owned_vehicle_owner_must_be_individual_primary(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {
                "requested_amount": "5000.00",
                "credit_form": "closed_end",
                "product_id": "other",
                "term_months": "24",
                "payment_frequency": "monthly",
            },
            "purposes": [
                {"use_of_proceeds": "other", "amount": "5000.00", "purpose_class": "personal_family_household"}
            ],
        },
        OFFICER,
    )
    req = made.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{req}/mla"
    entity = "inst-party-appraiser"
    linked = api.post(
        f"/applications/{APP}/parties",
        {"party_id": entity, "role": "co_applicant", "liability": "primary", "signs_note": True},
        OFFICER,
    )
    assert linked.status_code == 200, linked.text
    asset = api.post(
        f"/credit-requests/{req}/collateral",
        {
            "collateral": {"collateral_type": "motor_vehicle", "owner_party_ids": json.dumps([entity])},
            "link": {"lien_position": "1"},
        },
        OFFICER,
    )
    assert asset.status_code == 200, asset.text
    title = api.post(
        "/documents", {"document_type": "title_evidence", "source": "Fictional vehicle title"}, OFFICER
    ).json()["document_id"]
    body = {
        "purpose": "personal_loan",
        "financed_object": "",
        "secured_object": asset.json()["collateral_id"],
        "cash_out": False,
        "consumer_credit": True,
        "reg_z_disclosures_apply": True,
        "written_installment_count": 24,
        "written_agreement_document_id": doc(api),
        "title_evidence_document_id": title,
        "source_document_id": doc(api),
        "source_reference": "Fictional vehicle title",
    }
    assert api.post(path + "/transaction", body, OFFICER).status_code == 422
