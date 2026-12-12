from tests.api.test_closing import APP, TERMS
from tests.web.conftest import sign_in
from tests.web.test_closing import (
    BOOKING,
    CLASSIFICATION,
    DISBURSEMENTS,
    REL,
    approved,  # noqa: F401
    authorize,
    consummate,
    disbursement_id,
)


def test_reclass_snapshot_shows_original_and_current_labels(client, approved):  # noqa: F811
    loan_id = consummate(client)
    authorize(client, loan_id)
    sign_in(client, REL)
    assert client.post(f"{DISBURSEMENTS}/{disbursement_id(client)}/release").status_code == 303
    sign_in(client, "u-closer")
    fields = {f"term_{name}": value for name, value in TERMS.items()} | CLASSIFICATION
    assert client.post(f"{BOOKING}/{loan_id}", data=fields).status_code == 303
    page = client.get(f"/applications/{APP}/loans/{loan_id}/snapshot")
    assert page.status_code == 200
    assert "HVCRE history" in page.text
    assert "At booking" in page.text
    assert "Current classification" in page.text


def test_reclass_snapshot_shows_real_recorded_act_and_unknown_weight(client, approved):  # noqa: F811
    from los.clock import FixedClock
    from los.runtime import close_runtime, open_runtime
    from los.services.hvcre_reclassification import reclassify
    from tests.api.test_closing import REQUEST, _determine
    from tests.services.test_b05_hvcre_reclassification import evidence_document
    from tests.web.conftest import NOW, REFERENCE_DIR

    loan_id = consummate(client)
    authorize(client, loan_id)
    sign_in(client, REL)
    assert client.post(f"{DISBURSEMENTS}/{disbursement_id(client)}/release").status_code == 303
    sign_in(client, "u-closer")
    fields = {f"term_{name}": value for name, value in TERMS.items()} | CLASSIFICATION
    assert client.post(f"{BOOKING}/{loan_id}", data=fields).status_code == 303
    rt = open_runtime(approved, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        rt.conn.execute(
            "UPDATE determination SET superseded_at=? WHERE rule_id='AR-19' AND subject_id=? AND superseded_at IS NULL",
            (NOW.isoformat(), REQUEST),
        )
        _determine(rt, "AR-19", REQUEST, "hvcre")
        rt.conn.execute(
            "UPDATE determination SET subject_entity='credit_request' WHERE rule_id='AR-19' "
            "AND subject_id=? AND superseded_at IS NULL",
            (REQUEST,),
        )
        for doc in ("D1", "D2", "D3"):
            evidence_document(rt, doc)
        base = {"credit_request_id": REQUEST, "collateral_id": "COL1", "observed_at": "2027-02-28T12:00:00+00:00"}
        reclassify(
            rt,
            REQUEST,
            by="u-appr1",
            collateral_id="COL1",
            completion_evidence={**base, "document_id": "D1", "substantially_complete": True},
            cash_flow_evidence={
                **base,
                "document_id": "D2",
                "supports_debt_service": True,
                "supports_expenses": True,
                "basis": "observed_property_cash_flow",
                "period_start": "2027-02-01",
                "period_end": "2027-02-28",
                "criterion_reference": "UW1",
                "criterion_version": "1",
            },
            underwriting_criterion={"reference": "UW1", "version": "1"},
            current_exposure={
                "loan_id": loan_id,
                "credit_request_id": REQUEST,
                "as_of": "2027-03-01",
                "outstanding_principal": "400000",
                "undisbursed": "0",
                "document_id": "D3",
            },
        )
    finally:
        close_runtime(rt)
    page = client.get(f"/applications/{APP}/loans/{loan_id}/snapshot")
    assert page.status_code == 200
    assert "Current risk weight" in page.text
    assert "Not established" in page.text
    assert "Reclassified at" in page.text
