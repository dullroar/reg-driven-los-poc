"""Scratch-only diagnostic of action visibility against operation controls."""

import los.workflow.decision  # noqa: F401
from tests.api.conftest import Api
from tests.web.conftest import sign_in


def test_hidden_stale_purpose_override_diagnostic(client, db_path):
    api = Api(client, db_path)
    analysis = {"conclusion": "consumer", "reasons": "Fictional residence."}
    first = api.post("/credit-requests/s01-cr-1/purpose-analysis", analysis, "u-officer")
    assert first.status_code == 200, first.text
    current = api.get("/applications/s01-app-1/determinations", "u-officer").json()["items"]
    current_ar01 = next(d for d in current if d["rule_id"] == "AR-01" and d["subject_id"] == "s01-cr-1")
    sign_in(client, "u-officer")
    current_page = client.get(f"/applications/s01-app-1/determinations/{current_ar01['determination_id']}")
    assert current_page.status_code == 200
    assert 'button type="submit">Request an override</button>' in current_page.text
    fact = {"values": {"amount": "240000.00"}, "source": "staff_observed", "change_reason": "Fictional update"}
    assert api.post("/entities/purpose_allocation/s01-pa-1/facts", fact, "u-officer").status_code == 200
    ds = api.get("/applications/s01-app-1/determinations", "u-officer").json()["items"]
    ar01 = next(d for d in ds if d["rule_id"] == "AR-01" and d["subject_id"] == "s01-cr-1")
    assert ar01["outcome"] == "indeterminate"
    denied = api.post(
        f"/determinations/{ar01['determination_id']}/override",
        {"outcome": "consumer", "reason": "Fictional attempt"},
        "u-officer",
    )
    assert denied.status_code == 403
    sign_in(client, "u-officer")
    page = client.get(f"/applications/s01-app-1/determinations/{ar01['determination_id']}")
    assert page.status_code == 200
    assert 'button type="submit">Request an override</button>' not in page.text
    assert "Ask a Loan Officer to confirm or replace the purpose analysis." in page.text
    assert "/applications/s01-app-1/credit-requests/s01-cr-1/purpose-analysis" in page.text
