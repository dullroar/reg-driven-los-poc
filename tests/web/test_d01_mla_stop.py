import los.workflow.decision  # noqa: F401
from los.operations.registry import all_operations
from tests.api.conftest import Api
from tests.api.test_mla_coverage_draft import APP, OFFICER, doc
from tests.web.conftest import sign_in
from tests.web.screen_text import visible_text


def test_stop_mla_review_exact_scope_and_examiner_read_only(client, db_path):
    all_operations()
    api = Api(client, db_path)
    made = api.post(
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
    assert made.status_code == 200, made.text
    req = made.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{req}/mla"
    tx = {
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
    }
    assert api.post(path + "/transaction", tx, OFFICER).status_code == 200
    for gate in ("G-03", "G-05"):
        data = api.get(f"/applications/{APP}/gates/{gate}", OFFICER).json()
        row = next(b for b in data["blockers"] if b["code"] == gate.replace("-", "") + "_MLA_COVERAGE_REVIEW")
        assert row["next_step"]["operation"] == "mla_draft.assess"
        assert row["next_step"]["role"] == "loan_officer"
    assert api.get(path, OFFICER).status_code == 200
    assert api.get(path, "u-exam").status_code == 200
    assert api.post(path + "/transaction", tx, "u-exam").status_code == 403
    sign_in(client, "u-uw1")
    html = client.get(f"/applications/{APP}/decision")
    assert html.status_code == 200
    assert "Ask a Loan Officer to review the military lending evidence for this credit request." in visible_text(
        html.text
    )


def test_stop_mapr_review_uses_actual_assessment_not_an_automatic_cure(client, db_path):
    from tests.api.mla_case_fixtures import mixed_equipment_request
    from tests.api.test_mla_coverage_draft import PARTY

    api = Api(client, db_path)
    req, path = mixed_equipment_request(api, APP, "25000.00")
    status = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional order",
    }
    assert api.post(path + "/own-status", status, OFFICER).status_code == 200
    for gate in ("G-03", "G-05"):
        rows = api.get(f"/applications/{APP}/gates/{gate}", OFFICER).json()["blockers"]
        row = next(b for b in rows if b["code"] == gate.replace("-", "") + "_MLA_MAPR_REVIEW")
        assert row["next_step"]["operation"] == "mla_draft.mapr_assessment"
        assert row["next_step"]["role"] == "loan_officer"
    assert api.get(path + "/mapr-assessment", OFFICER).json()["status"] == "review"
    assert api.get(path + "/mapr-assessment", "u-exam").status_code == 200
    sign_in(client, "u-uw1")
    page = client.get(f"/applications/{APP}/decision")
    assert "Ask a Loan Officer to review the military lending rate assessment for this credit request." in visible_text(
        page.text
    )
