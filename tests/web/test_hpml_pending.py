"""The HPML determination shows each independent appraisal and escrow status."""

import re

from tests.web.conftest import sign_in


def test_hpml_pending_second_appraisal_is_named_on_determination_screen(client):
    sign_in(client, "u-officer")
    priced = client.post(
        "/api/v1/credit-requests/s01-cr-1/pricing",
        json={"terms": {"note_rate": "8.050", "rate_type": "fixed", "rate_set_date": "2027-03-01"}},
        headers={"X-LOS-User": "u-officer"},
    )
    assert priced.status_code == 200
    assert client.post("/applications/s01-app-1/determinations/run").status_code == 303
    page = client.get("/applications/s01-app-1").text
    match = re.search(r'/applications/s01-app-1/determinations/(\d+)\">AR-05<', page)
    assert match
    detail = client.get(f"/applications/s01-app-1/determinations/{match.group(1)}")
    assert detail.status_code == 200
    assert "First appraisal" in detail.text and "Escrow" in detail.text
    assert "Second appraisal" in detail.text and "Pending." in detail.text
    assert "seller" in detail.text.lower() or "contract" in detail.text.lower()
