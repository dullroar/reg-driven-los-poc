"""Spousal own-method evidence is scoped and never a safe harbor."""

import pytest

from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc


@pytest.mark.spec("AT-54")
@pytest.mark.operation("mla_draft.spouse_status")
def test_mla_spouse_personal_loan_uses_distinct_source_evidence(api, user_with):
    created = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {
                "requested_amount": "5000.00",
                "credit_form": "closed_end",
                "product_id": "other",
                "term_months": 24,
                "payment_frequency": "monthly",
            },
            "purposes": [
                {
                    "use_of_proceeds": "other",
                    "amount": "5000.00",
                    "purpose_class": "personal_family_household",
                }
            ],
        },
        OFFICER,
    )
    assert created.status_code == 200, created.text
    request = created.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    other_app = api.post("/applications", {"channel": "in_person"}, OFFICER)
    assert other_app.status_code == 200, other_app.text
    other_id = other_app.json()["application_id"]
    member = api.post(
        f"/applications/{other_id}/parties",
        {
            "party": {"party_kind": "individual", "legal_name": "Fictional Service Member"},
            "role": "applicant",
            "liability": "primary",
            "signs_note": True,
        },
        OFFICER,
    )
    assert member.status_code == 200, member.text
    member_id = member.json()["party_id"]
    co = api.post(
        f"/applications/{APP}/parties",
        {
            "party": {"party_kind": "individual", "legal_name": "Fictional Coapplicant"},
            "role": "co_applicant",
            "liability": "primary",
            "signs_note": True,
        },
        OFFICER,
    )
    assert co.status_code == 200, co.text
    co_id = co.json()["party_id"]
    terms = {
        "purpose": "personal_loan",
        "financed_object": "",
        "secured_object": "",
        "cash_out": False,
        "reg_z_disclosures_apply": True,
        "consumer_credit": True,
        "written_installment_count": 24,
        "written_agreement_document_id": doc(api),
        "source_document_id": doc(api),
        "source_reference": "Reviewed written unsecured agreement",
    }
    assert api.post(path + "/transaction", terms, OFFICER).status_code == 200
    relationship, order = doc(api), doc(api)
    proof = {
        "party_id": PARTY,
        "member_party_id": member_id,
        "relationship": "spouse",
        "relationship_start": "2020-01-01T00:00:00-06:00",
        "relationship_end": "2028-01-01T00:00:00-06:00",
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-06-01T00:00:00-06:00",
        "relationship_document_id": relationship,
        "order_document_id": order,
        "relationship_source_reference": "Reviewed marriage record",
        "order_source_reference": "Reviewed member order",
    }
    assert api.post(path + "/spouse-status", proof | {"order_document_id": relationship}, OFFICER).status_code == 422
    assert api.post(path + "/spouse-status", proof | {"party_id": "OTHER"}, OFFICER).status_code == 422
    entity = api.post(
        f"/applications/{other_id}/parties",
        {
            "party": {"party_kind": "legal_entity", "legal_name": "Fictional Entity"},
            "role": "co_applicant",
            "liability": "primary",
            "signs_note": True,
        },
        OFFICER,
    )
    assert entity.status_code == 200, entity.text
    assert (
        api.post(path + "/spouse-status", proof | {"member_party_id": entity.json()["party_id"]}, OFFICER).status_code
        == 422
    )
    assert (
        api.post(path + "/spouse-status", proof | {"order_end": "2027-01-20T00:00:00-06:00"}, OFFICER).status_code
        == 422
    )
    response = api.post(path + "/spouse-status", proof, OFFICER)
    assert response.status_code == 200, response.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    result = next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)
    assert result["outcome"] == "covered"
    detail = api.get(f"/determinations/{result['determination_id']}", OFFICER).json()
    assert detail["details"]["safe_harbor"] == "not_established"
    assert detail["details"]["party_id"] == PARTY
    assert {entry["party_id"]: entry["status"] for entry in detail["details"]["consumers"]} == {
        PARTY: "covered",
        co_id: "unknown",
    }
    old_id = result["determination_id"]
    assert api.post("/clock", {"now": "2027-06-02T09:00:00-05:00"}, user_with("administrator")).status_code == 200
    assert api.post(f"/applications/{APP}/determinations/run", {}, OFFICER).status_code == 200
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    newer = next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)
    assert newer["outcome"] != "covered"
    old = api.get(f"/determinations/{old_id}", OFFICER).json()
    assert old["outcome"] == "covered"
