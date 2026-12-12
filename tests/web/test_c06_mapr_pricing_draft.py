from tests.api.mla_case_fixtures import mixed_equipment_request
from tests.web.conftest import sign_in


def test_mla_mapr_pricing_page_shows_proven_home_exemption(client, user_with):
    sign_in(client, user_with("loan_officer"))
    page = client.get("/applications/s01-app-1/credit-requests/s01-cr-1/pricing")
    assert page.status_code == 200, page.text
    assert "MAPR: not applicable" in page.text


def test_mla_mapr_pricing_shows_current_then_stale_request_evidence(client, db_path, user_with):
    from fastapi.testclient import TestClient

    from los.api.app import create_api_app
    from los.operations import open_session
    from los.workflow.terms import record_terms
    from tests.api.conftest import REFERENCE_DIR, Api
    from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc

    api = Api(TestClient(create_api_app(db_path, REFERENCE_DIR)), db_path)
    req, path = mixed_equipment_request(api, APP, "12000.00")
    status = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional order",
    }
    assert api.post(path + "/own-status", status, OFFICER).status_code == 200
    terms = {
        "amount": "12000.00",
        "rate": "36.000",
        "maturity_date": "2027-04-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "12360.10",
    }
    evidence = {
        "terms": terms,
        "months": 1,
        "advance_on": "2027-03-01",
        "fee_inventory": [],
        "document_id": doc(api),
        "source_reference": "Fictional reviewed agreement and complete fee inventory",
    }
    assert api.post(path + "/mapr-evidence", evidence, OFFICER).status_code == 200
    sign_in(client, user_with("loan_officer"))
    url = f"/applications/{APP}/credit-requests/{req}/pricing"
    page = client.get(url)
    assert "MAPR: 36.010 %" in page.text
    assert "hypothetical offer" in page.text
    assert api.get(path + "/mapr-assessment", OFFICER).json()["basis"] == "documented_offer"
    with open_session(db_path) as rt:
        record_terms(rt, req, "executed", terms, by=OFFICER)
    page = client.get(url)
    assert page.status_code == 200, page.text
    assert "MAPR: 36.010 %" in page.text
    charged = api.post(
        f"/applications/{APP}/fees", {"credit_request_id": req, "fee_type": "credit_report", "amount": "10.00"}, OFFICER
    )
    assert charged.status_code == 200, charged.text
    page = client.get(url)
    assert "MAPR: needs review" in page.text
    assert "MAPR: 36.010 %" not in page.text
