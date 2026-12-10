import pytest

from los.db.connection import connect


@pytest.mark.operation("hvcre.reclassify")
def test_reclass_operation_restricts_actor_and_refuses_incomplete_evidence(api):
    body = {
        "collateral_id": "s01-col-1",
        "completion_evidence": {},
        "cash_flow_evidence": {},
        "underwriting_criterion": {},
        "current_exposure": {},
    }
    path = "/credit-requests/s01-cr-1/hvcre-reclassification"
    assert api.post(path, body, "u-officer").status_code == 403
    assert api.post(path, body, "u-appr1").status_code == 422


def test_reclass_generic_child_creation_is_refused(api):
    response = api.post(
        "/entities/credit_request/s01-cr-1/children/hvcre_reclassification",
        {"values": {}, "source": "staff_observed"},
        "u-officer",
    )
    assert response.status_code in (400, 403), response.text


@pytest.mark.operation("hvcre.reclassifications")
def test_reclass_read_is_examiner_accessible_and_scoped(api):
    response = api.get("/credit-requests/s01-cr-1/hvcre-reclassifications", "u-exam")
    assert response.status_code == 200, response.text
    assert response.json()["items"] == []
    assert api.get("/credit-requests/absent/hvcre-reclassifications", "u-exam").status_code == 404
    assert api.get("/credit-requests/s01-cr-1/hvcre-reclassifications", "u-appraiser").status_code == 403


def test_reclass_evidence_cannot_be_read_through_generic_facts_by_unrelated_role(api, user_with):
    conn = connect(api.db)
    try:
        conn.execute(
            "INSERT INTO hvcre_reclassification (id,credit_request_id,created_at,created_by) "
            "VALUES ('SCOPE-ONLY','s01-cr-1','2027-03-01T09:00:00-06:00','u-appr1')"
        )
    finally:
        conn.close()
    base = "/entities/hvcre_reclassification/SCOPE-ONLY/facts"
    assert api.get(base, "u-exam").status_code == 200
    assert api.get(base, user_with("funding_authorizer")).status_code == 404
