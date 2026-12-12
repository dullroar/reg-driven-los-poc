"""RESPA coverage evidence presents readable lineage without offering a generic write."""

from fastapi.testclient import TestClient

from los.api.app import create_api_app
from tests.api.conftest import Api
from tests.api.respa_fixture import attest_home
from tests.web.conftest import REFERENCE_DIR, sign_in
from tests.web.screen_text import screen_problems, visible_text

APP = "s01-app-1"
REQUEST = "s01-cr-1"
OFFICER = "u-officer"


def test_respa_attestation_displays_facts_and_versions_without_raw_storage_fields(client, db_path):
    api = Api(TestClient(create_api_app(db_path, REFERENCE_DIR)), db_path)
    attest_home(api, APP, REQUEST, "s01-cl-1", "s01-col-1", OFFICER, "2027-02-27")
    records = api.get(f"/applications/{APP}/determinations", "u-exam").json()["items"]
    (respa,) = [row for row in records if row["rule_id"] == "AR-20"]
    assert respa["outcome"] == "covered"

    sign_in(client, "u-exam")
    for location in (
        f"/applications/{APP}/determinations/{respa['determination_id']}",
        f"/lineage/{respa['determination_id']}",
        f"/e/credit_request/{REQUEST}/respa_property_basis/history",
    ):
        page = client.get(location)
        assert page.status_code == 200, page.text
        assert screen_problems(page.text) == []
        assert "Fictional title and recorded one-family dwelling" in visible_text(page.text)

    sign_in(client, OFFICER)
    edit = client.get(f"/e/credit_request/{REQUEST}/edit")
    assert edit.status_code == 200, edit.text
    for field in ("respa_lender_basis", "respa_property_basis", "respa_transaction_basis"):
        assert field not in edit.text
