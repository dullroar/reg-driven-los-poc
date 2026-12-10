"""An ordinary unsecured loan needs current, documented transaction scope."""

from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc


def test_mla_personal_unsecured_written_installments_are_scoped_and_stale(api):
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
    request = made.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    body = {
        "purpose": "personal_loan",
        "financed_object": "",
        "secured_object": "",
        "cash_out": False,
        "consumer_credit": True,
        "reg_z_disclosures_apply": True,
        "written_installment_count": 24,
        "written_agreement_document_id": doc(api),
        "source_document_id": doc(api),
        "source_reference": "Fictional written personal loan agreement",
    }
    recorded = api.post(path + "/transaction", body, OFFICER)
    assert recorded.status_code == 200, recorded.text
    assert api.post(path + "/transaction", {**body, "written_agreement_document_id": ""}, OFFICER).status_code == 422
    order = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional reviewed active duty order",
    }
    assert api.post(path + "/own-status", order, OFFICER).status_code == 200
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "covered"
    changed = api.post(
        f"/entities/credit_request/{request}/facts",
        {"values": {"term_months": "12"}, "source": "document", "change_reason": "Revised terms"},
        OFFICER,
    )
    assert changed.status_code == 200, changed.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "indeterminate"
    assert api.post(path + "/transaction", body, OFFICER).status_code == 422
    assert api.post(path + "/transaction", {**body, "written_installment_count": 12}, OFFICER).status_code == 200
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "covered"
    secured = api.post(
        f"/credit-requests/{request}/collateral",
        {"collateral": {"collateral_type": "equipment"}, "link": {"lien_position": "1"}},
        OFFICER,
    )
    assert secured.status_code == 200, secured.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "indeterminate"
