import pytest

from los.db.connection import connect

PATH = "/applications/s01-app-1/credit-requests/s01-cr-1/mla/disclosures"


def prepare(api):
    c = connect(api.db)
    try:
        for doc in ("W", "O"):
            c.execute(
                "INSERT INTO document (id,created_at,created_by) VALUES (?, ?, ?)",
                (doc, "2027-02-28T12:00:00-06:00", "u-officer"),
            )
        c.execute(
            "INSERT INTO term_set (credit_request_id,stage,amount,rate,maturity_date,first_payment_date,"
            "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at) VALUES "
            "('s01-cr-1','approved','1000','5','2030-01-01','2027-04-01','actual_365','monthly',"
            "'90','u-officer','2027-02-28T12:00:00-06:00')"
        )
        return c.execute("SELECT max(term_set_id) FROM term_set").fetchone()[0]
    finally:
        c.close()


def body(term):
    return {
        "party_id": "s01-party-1",
        "term_set_id": term,
        "written_document_id": "W",
        "oral_document_id": "O",
        "written_at": "2027-03-01T08:00:00-06:00",
        "oral_at": "2027-03-01T08:30:00-06:00",
        "retainable": True,
        "mapr_statement": True,
        "payment_description": True,
        "scope_attested": True,
        "method": "in_person",
    }


@pytest.mark.operation("mla_disclosure_draft.record")
def test_mla_disclosure_local_api_scoped_attested_evidence(api):
    term = prepare(api)
    payload = body(term)
    bad = api.post(PATH, payload | {"term_set_id": term - 1}, "u-officer")
    assert bad.status_code == 422
    assert api.post(PATH, payload | {"oral_document_id": "W"}, "u-officer").status_code == 422
    assert api.post(PATH, payload | {"party_id": "absent"}, "u-officer").status_code == 422
    assert api.post(PATH, payload | {"oral_document_id": "missing"}, "u-officer").status_code == 422
    assert api.post(PATH, payload | {"scope_attested": False}, "u-officer").status_code == 422
    assert api.post(PATH, payload | {"oral_at": "2027-03-02T08:00:00-06:00"}, "u-officer").status_code == 422
    assert api.post(PATH, payload, "u-exam").status_code == 403
    out = api.post(PATH, payload, "u-officer")
    assert out.status_code == 200, out.text
    assert out.json()["term_set_id"] == term
    assert out.json()["attested_by"] == "u-officer"
    assert out.json()["event_id"] > 0


@pytest.mark.operation("mla_disclosure_draft.preview")
def test_mla_disclosure_preview_is_fiction_and_never_delivery(api):
    term = prepare(api)
    response = api.get(PATH + "/preview", "u-officer")
    assert response.status_code == 200, response.text
    assert response.json()["simulation"] is True
    assert response.json()["sent"] is False
    assert response.json()["term_set_id"] == term


@pytest.mark.operation("mla_disclosure_draft.evidence_status")
def test_mla_scoped_disclosure_evidence_assessment_and_stale_terms(api):
    term = prepare(api)
    assert api.get(PATH + "/evidence-status", "u-officer").json()["status"] == "review"
    assert api.post(PATH, body(term), "u-officer").status_code == 200
    result = api.get(PATH + "/evidence-status", "u-officer")
    assert result.status_code == 200, result.text
    assert result.json()["status"] == "met"
    conn = connect(api.db)
    try:
        conn.execute(
            "INSERT INTO term_set (credit_request_id,stage,amount,rate,maturity_date,first_payment_date,"
            "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at) "
            "SELECT credit_request_id,'executed',amount,'9',maturity_date,first_payment_date,"
            "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at FROM term_set WHERE term_set_id=?",
            (term,),
        )
    finally:
        conn.close()
    assert api.get(PATH + "/evidence-status", "u-officer").json()["status"] == "review"


def test_mla_equivalent_executed_terms_preserve_scoped_evidence(api):
    term = prepare(api)
    assert api.post(PATH, body(term), "u-officer").status_code == 200
    conn = connect(api.db)
    try:
        conn.execute(
            "INSERT INTO term_set (credit_request_id,stage,amount,rate,maturity_date,first_payment_date,"
            "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at) "
            "SELECT credit_request_id,'executed',amount,rate,maturity_date,first_payment_date,"
            "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at "
            "FROM term_set WHERE term_set_id=?",
            (term,),
        )
    finally:
        conn.close()
    assert api.get(PATH + "/evidence-status", "u-officer").json()["status"] == "met"


@pytest.mark.operation("mla_disclosure_draft.tollfree")
def test_mla_tollfree_placement_and_evidenced_availability(api):
    term = prepare(api)
    b = body(term)
    toll = {
        "party_id": b["party_id"],
        "term_set_id": term,
        "written_document_id": "W",
        "availability_document_id": "O",
        "written_at": b["written_at"],
        "available_from": "2027-03-01T08:00:00-06:00",
        "available_through": "2027-03-01T08:50:00-06:00",
        "toll_free_number": "800-555-0100",
        "placed_number": "800-555-0100",
        "number_placement": "written_disclosure",
        "scope_attested": True,
        "retainable": True,
        "mapr_statement": True,
        "payment_description": True,
        "toll_free": True,
        "reasonable_duration": True,
    }
    path = PATH + "/tollfree"
    assert api.post(path, toll | {"placed_number": "800-555-9999"}, "u-officer").status_code == 422
    assert api.post(path, toll | {"available_through": "2027-03-02T08:50:00-06:00"}, "u-officer").status_code == 422
    assert api.post(path, toll | {"term_set_id": term - 1}, "u-officer").status_code == 422
    out = api.post(path, toll, "u-officer")
    assert out.status_code == 200, out.text
    assert api.get(PATH + "/evidence-status", "u-officer").json()["status"] == "met"
    conn = connect(api.db)
    try:
        conn.execute(
            "INSERT INTO term_set (credit_request_id,stage,amount,rate,maturity_date,first_payment_date,"
            "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at) "
            "SELECT credit_request_id,'executed',amount,'9',maturity_date,first_payment_date,"
            "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at FROM term_set WHERE term_set_id=?",
            (term,),
        )
    finally:
        conn.close()
    assert api.get(PATH + "/evidence-status", "u-officer").json()["status"] == "review"


def test_mla_backdated_consummation_cannot_use_later_disclosure(api):
    from los.clock import FixedClock
    from los.runtime import close_runtime, open_runtime
    from tests.api.conftest import NOW, REFERENCE_DIR
    from tests.deadlines.test_conditions import determine

    term = prepare(api)
    assert api.post(PATH, body(term), "u-officer").status_code == 200
    rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        rt.store.set(
            "application", "s01-app-1", "status", "closing_prep", source="system_derived", collected_by="u-officer"
        )
        determine(
            rt,
            "AR-21",
            "credit_request",
            "s01-cr-1",
            "covered",
            consumers=[{"party_id": "s01-party-1", "status": "covered"}],
        )
    finally:
        close_runtime(rt)
    old = api.post("/applications/s01-app-1/consummate", {"consummation_date": "2027-02-28"}, "u-closer")
    assert old.status_code == 409, old.text
    assert "DL-41_NOT_MET" in old.text
    conn = connect(api.db)
    try:
        assert (
            conn.execute(
                "SELECT count(*) FROM event WHERE application_id='s01-app-1' AND event_type='EV-16'"
            ).fetchone()[0]
            == 0
        )
    finally:
        conn.close()
    today = api.get("/applications/s01-app-1/closing", "u-officer", consummation_date="2027-03-01").json()
    assert "DL-41_NOT_MET" not in str(today["groups"])


def test_mla_historical_ev16_uses_actual_obligation_time(api):
    from datetime import timedelta

    from los.clock import FixedClock
    from los.deadlines.conditions import condition_state
    from los.runtime import close_runtime, open_runtime
    from los.workflow.events import record_event
    from tests.api.conftest import NOW, REFERENCE_DIR
    from tests.deadlines.test_conditions import determine

    term = prepare(api)
    assert api.post(PATH, body(term), "u-officer").status_code == 200
    assert api.get(PATH + "/evidence-status", "u-officer").json()["status"] == "met"
    rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        determine(
            rt,
            "AR-21",
            "credit_request",
            "s01-cr-1",
            "covered",
            consumers=[{"party_id": "s01-party-1", "status": "covered"}],
        )
        record_event(rt, "s01-app-1", "EV-16", by="u-closer", occurred_at=NOW - timedelta(days=1))
        assert condition_state(rt, "s01-app-1", "DL-41") == "open"
    finally:
        close_runtime(rt)
    assert api.get(PATH + "/evidence-status", "u-officer").json()["status"] == "review"
