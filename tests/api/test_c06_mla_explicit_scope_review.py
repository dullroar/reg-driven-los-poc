"""An explicitly documented personal loan needs its own borrower status."""

from tests.api.test_mla_coverage_draft import APP, OFFICER, doc


def test_mla_documented_unsecured_scope_without_status_blocks_review(api):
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
                {"use_of_proceeds": "other", "amount": "5000.00", "purpose_class": "personal_family_household"}
            ],
        },
        OFFICER,
    )
    assert created.status_code == 200, created.text
    request = created.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    scope = api.post(
        path + "/transaction",
        {
            "purpose": "personal_loan",
            "financed_object": "",
            "secured_object": "",
            "cash_out": False,
            "reg_z_disclosures_apply": True,
            "consumer_credit": True,
            "written_installment_count": 24,
            "written_agreement_document_id": doc(api),
            "source_document_id": doc(api),
            "source_reference": "Fictional 24-installment agreement",
        },
        OFFICER,
    )
    assert scope.status_code == 200, scope.text
    for gate in ("G-03", "G-05"):
        data = api.get(f"/applications/{APP}/gates/{gate}", OFFICER).json()
        assert any(row["code"] == gate.replace("-", "") + "_MLA_COVERAGE_REVIEW" for row in data["blockers"])
    assert api.get(path + "/mapr-assessment", OFFICER).json()["status"] == "review"
