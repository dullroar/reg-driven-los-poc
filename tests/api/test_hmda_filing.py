"""Headless HMDA filing review follows the stored register and role controls."""

import pytest

import los.services.valuation  # noqa: F401 - register loaders
from los.clock import FixedClock
from los.db.connection import connect
from los.runtime import runtime_for
from tests.api.conftest import NOW, REFERENCE_DIR
from tests.api.test_hmda_lar import COMPLIANCE, EXAMINER, FILE, OFFICER
from tests.api.test_reports import determine
from tests.reports.test_reports import hrt


@pytest.mark.operation("hmda.lar_file")
@pytest.mark.spec("080", "G-08")
def test_hmda_filing_build_lock_download_and_validation(api, catalog):
    conn = connect(api.db)
    try:
        rt = runtime_for(conn, catalog, FixedClock(NOW), REFERENCE_DIR)
        hrt.__wrapped__(rt)
        conn.commit()
    finally:
        conn.close()
    determine(api, "AR-08", "excluded", collect_demographics=False)
    assert api.get(FILE, COMPLIANCE).status_code == 409
    draft = api.get(FILE, COMPLIANCE, draft="true")
    assert draft.status_code == 200
    assert draft.json()["draft"] and not draft.json()["locked"]
    assert api.get(FILE, EXAMINER, draft="true").status_code == 403
    built = api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE)
    assert built.status_code == 200, built.text
    for quarter in range(1, 5):
        locked = api.post(f"/reports/hmda/2027Q{quarter}/lock", {}, COMPLIANCE)
        assert locked.status_code == 200, locked.text
    assert api.post("/reports/hmda/2027Q1/build", {}, COMPLIANCE).status_code != 200
    response = api.get(FILE, COMPLIANCE)
    assert response.status_code == 200
    body = response.json()
    assert body["locked"] and body["draft"] and not body["redacted"]
    assert body["guide"]["year"] == 2027 and body["gaps"]
    assert set(body["validation"]) == {"ran", "findings", "not_run"}
    assert body["validation"]["not_run"]
    assert all({"edit", "reason"} <= item.keys() for item in body["validation"]["not_run"])
    examiner = api.get(FILE, EXAMINER)
    assert examiner.status_code == 200 and examiner.json()["redacted"] and examiner.json()["draft"]
    compliance_row = body["content"].splitlines()[1].split("|")
    examiner_row = examiner.json()["content"].splitlines()[1].split("|")
    assert compliance_row[50] == "2" and examiner_row[50] == ""
    assert api.get(FILE, OFFICER).status_code == 403
