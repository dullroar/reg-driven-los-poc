"""Fictional documented active duty orders, no external lookup or legal safe harbor."""

import pytest

from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc


@pytest.mark.spec("AR-21", "241")
@pytest.mark.operation("mla_draft.own_status")
def test_mla_own_method_positive_requires_scoped_primary_and_exact_order(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {
                "requested_amount": "25000.00",
                "credit_form": "closed_end",
                "product_id": "other",
                "term_months": "24",
                "payment_frequency": "monthly",
            },
            "purposes": [
                {"use_of_proceeds": "other", "amount": "25000.00", "purpose_class": "personal_family_household"}
            ],
        },
        OFFICER,
    )
    request = made.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    transaction = {
        "purpose": "personal_loan",
        "financed_object": "",
        "secured_object": "",
        "cash_out": False,
        "written_installment_count": 24,
        "written_agreement_document_id": doc(api),
        "reg_z_disclosures_apply": True,
        "consumer_credit": True,
        "source_document_id": doc(api),
        "source_reference": "Fictional credit and cash terms",
    }
    assert api.post(path + "/transaction", transaction, OFFICER).status_code == 200
    evidence = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional active-duty order reviewed by staff",
    }
    assert api.post(path + "/own-status", evidence, "u-exam").status_code == 403
    assert api.post(path + "/own-status", {**evidence, "party_id": "other"}, OFFICER).status_code == 422
    assert api.post(path + "/own-status", {**evidence, "authority": "agr"}, OFFICER).status_code == 422
    assert (
        api.post(path + "/own-status", {**evidence, "order_end": "2027-01-31T00:00:00-06:00"}, OFFICER).status_code
        == 422
    )
    response = api.post(path + "/own-status", evidence, OFFICER)
    assert response.status_code == 200, response.text
    items = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    row = next(x for x in items if x["rule_id"] == "AR-21" and x["subject_id"] == request)
    detail = api.get(f"/determinations/{row['determination_id']}", OFFICER).json()
    assert row["outcome"] == "covered"
    assert detail["details"]["safe_harbor"] == "not_established"
    assert detail["details"]["source_confidence"] == "staff_attestation_not_independently_authenticated"


def test_mla_own_method_partial_day_cannot_prove_full_day_action(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {
                "requested_amount": "25000.00",
                "credit_form": "closed_end",
                "product_id": "other",
                "term_months": "24",
                "payment_frequency": "monthly",
            },
            "purposes": [
                {"use_of_proceeds": "other", "amount": "25000.00", "purpose_class": "personal_family_household"}
            ],
        },
        OFFICER,
    )
    request = made.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    transaction = {
        "purpose": "personal_loan",
        "financed_object": "",
        "secured_object": "",
        "cash_out": False,
        "written_installment_count": 24,
        "written_agreement_document_id": doc(api),
        "reg_z_disclosures_apply": True,
        "consumer_credit": True,
        "source_document_id": doc(api),
        "source_reference": "Fictional terms",
    }
    assert api.post(path + "/transaction", transaction, OFFICER).status_code == 200
    evidence = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-03-01T08:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional active-duty order",
    }
    assert api.post(path + "/own-status", evidence, OFFICER).status_code == 200
    items = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert (
        next(x for x in items if x["rule_id"] == "AR-21" and x["subject_id"] == request)["outcome"] == "indeterminate"
    )


def test_mla_fourteen_day_order_is_not_a_noncovered_determination(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {
                "requested_amount": "25000.00",
                "credit_form": "closed_end",
                "product_id": "other",
                "term_months": "24",
                "payment_frequency": "monthly",
            },
            "purposes": [
                {"use_of_proceeds": "other", "amount": "25000.00", "purpose_class": "personal_family_household"}
            ],
        },
        OFFICER,
    )
    request = made.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    evidence = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-02-20T00:00:00-06:00",
        "order_end": "2027-03-06T00:00:00-06:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional 14-day order",
    }
    assert api.post(path + "/own-status", evidence, OFFICER).status_code == 422
    assert api.post(f"/applications/{APP}/determinations/run", {}, OFFICER).status_code == 200
    items = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert (
        next(x for x in items if x["rule_id"] == "AR-21" and x["subject_id"] == request)["outcome"] == "indeterminate"
    )
