"""A completed appraisal can only be changed by its assigned evaluator's sourced revision."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date

import pytest

from los.clock import FixedClock
from los.runtime import close_runtime, open_runtime
from los.workflow.gates.g05_g07 import consummation_gate
from los.workflow.gates.valuation_copy import valuation_copy_assessment
from tests.api.conftest import NOW, REFERENCE_DIR
from tests.api.test_appraiser import APPRAISER, OFFICER, RESULT, order


@pytest.mark.operation("valuations.revise")
def test_revision_preserves_the_original_and_rejects_stale_and_generic_changes(api):
    valuation_id = order(api)
    base = f"/valuations/{valuation_id}"
    assert api.post(f"{base}/complete", {"facts": RESULT}, APPRAISER).status_code == 200
    previous = api.get(f"{base}/desk", APPRAISER).json()["result"]["version_event_id"]
    copy_path = "/applications/s01-app-1/valuation-copies"
    copy = {
        "valuation_id": valuation_id,
        "version_event_id": previous,
        "recipient_party_id": "s01-party-1",
        "method": "in_person",
        "delivered_at": NOW.isoformat(),
    }
    assert api.post(copy_path, copy, OFFICER).status_code == 200

    def copy_status(*, hpml=False):
        rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
        try:
            return valuation_copy_assessment(rt, "s01-app-1", date(2027, 3, 10), hpml=hpml)[0]
        finally:
            close_runtime(rt)

    assert copy_status()
    for attr, value in [("effective_date", "2027-02-25"), ("approaches_used", '["cost"]')]:
        response = api.post(
            f"/entities/valuation/{valuation_id}/facts", {"values": {attr: value}, "source": "staff_observed"}, OFFICER
        )
        assert response.status_code in (403, 422), response.text
    document = api.post(
        "/documents",
        {"document_type": "appraisal_report", "source": "Appraiser report", "application_id": "s01-app-1"},
        OFFICER,
    )
    assert document.status_code == 200, document.text
    document_id = document.json()["document_id"]
    response = api.post(
        f"/entities/document/{document_id}/facts",
        {"values": {"hash": "sha256:synthetic"}, "source": "staff_observed"},
        OFFICER,
    )
    assert response.status_code == 200, response.text
    body = {
        "facts": {**RESULT, "value": "275000.01"},
        "predecessor_event_id": previous,
        "document_id": document_id,
        "reason": "Corrected analysis",
    }
    missing = api.post(f"{base}/revisions", {**body, "reason": ""}, APPRAISER)
    assert missing.status_code in (400, 422), missing.text
    assert api.post(f"{base}/revisions", body, OFFICER).status_code == 403
    from los.db.connection import connect

    conn = connect(api.db)
    try:
        conn.execute(
            "INSERT INTO app_user VALUES (?, ?, ?, ?)",
            ("other-appraiser", "Other appraiser", '["appraiser"]', "different-party"),
        )
    finally:
        conn.close()
    assert api.post(f"{base}/revisions", body, "other-appraiser").status_code == 403
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: api.post(f"{base}/revisions", body, APPRAISER), range(2)))
    assert sorted(response.status_code for response in results) == [200, 422], [r.text for r in results]
    assert not copy_status()
    assert not copy_status(hpml=True)
    rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        assert "G05_VALUATION_REVISION_REVIEW" in {b.code for b in consummation_gate(rt, "s01-app-1").blockers}
    finally:
        close_runtime(rt)
    assert api.post(f"{base}/rely-on", {}, "u-uw1").status_code == 200
    rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        assert "G05_VALUATION_REVISION_REVIEW" not in {b.code for b in consummation_gate(rt, "s01-app-1").blockers}
    finally:
        close_runtime(rt)
    assert api.post(f"{base}/revisions", body, APPRAISER).status_code == 422
    result = api.get(f"{base}/desk", APPRAISER).json()["result"]
    assert result["value"] == "275000.01"
    assert result["versions"][0]["facts"]["value"] == "275000.00"
    assert api.post(copy_path, {**copy, "version_event_id": result["version_event_id"]}, OFFICER).status_code == 200
    assert copy_status()
    assert copy_status(hpml=True)


def test_upgraded_database_keeps_unversioned_completion_visible_but_holds_revision(api):
    from los.catalog import load_catalog
    from los.db.connection import connect
    from los.db.schema import init_db

    valuation_id = order(api)
    base = f"/valuations/{valuation_id}"
    assert api.post(f"{base}/complete", {"facts": RESULT}, APPRAISER).status_code == 200
    conn = connect(api.db)
    try:
        conn.execute("DROP TABLE valuation_revision_review")
        conn.execute("DROP TABLE valuation_version")
        init_db(conn, load_catalog(REFERENCE_DIR))
    finally:
        conn.close()
    shown = api.get(f"{base}/desk", APPRAISER).json()["result"]
    assert shown["value"] == "275000.00"
    assert "version_event_id" not in shown
    attempted = api.post(
        f"{base}/revisions",
        {
            "facts": {**RESULT, "value": "275000.01"},
            "predecessor_event_id": 1,
            "document_id": "missing",
            "reason": "Correction",
        },
        APPRAISER,
    )
    assert attempted.status_code == 422
