"""The appraiser desk exposes a revision act for a completed valuation."""

import re

from tests.web.conftest import sign_in
from tests.web.test_appraiser import APPRAISER, FORM, order


def test_completed_desk_shows_the_revision_form(client):
    valuation_id = order(client)
    sign_in(client, APPRAISER)
    assert client.post(f"/appraiser/{valuation_id}", data=FORM).status_code == 303
    page = client.get(f"/appraiser/{valuation_id}")
    assert page.status_code == 200
    assert "Revise the valuation" in page.text
    assert 'name="predecessor_event_id"' in page.text
    assert 'name="document_id"' in page.text
    doc = client.post(
        "/api/v1/documents",
        json={"document_type": "appraisal_report", "source": "Report", "application_id": "s01-app-1"},
        headers={"X-LOS-User": "u-officer"},
    )
    assert doc.status_code == 200, doc.text
    document_id = doc.json()["document_id"]
    saved = client.post(
        f"/api/v1/entities/document/{document_id}/facts",
        json={"values": {"hash": "sha256:synthetic"}, "source": "staff_observed"},
        headers={"X-LOS-User": "u-officer"},
    )
    assert saved.status_code == 200, saved.text
    predecessor = re.search(r'name="predecessor_event_id" value="(\d+)"', page.text).group(1)
    revised = client.post(
        f"/appraiser/{valuation_id}/revision",
        data={
            **FORM,
            "value": "275000.01",
            "document_id": document_id,
            "reason": "Corrected report",
            "predecessor_event_id": predecessor,
        },
    )
    assert revised.status_code == 303, revised.text
    page = client.get(f"/appraiser/{valuation_id}")
    assert "275,000.01" in page.text and "275,000.00" in page.text
