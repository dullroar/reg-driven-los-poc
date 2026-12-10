from los.operations import open_session
from los.workflow.terms import record_terms
from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY


def test_mla_n20_preview_scoped_retainable_and_never_send(api):
    req = "s01-cr-1"
    terms = {
        "amount": "12000.00",
        "rate": "36.000",
        "maturity_date": "2027-04-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "12360.00",
    }
    with open_session(api.db) as rt:
        term = record_terms(rt, req, "approved", terms, by=OFFICER)
    with open_session(api.db) as rt:
        events_before = rt.conn.execute("SELECT count(*) FROM event").fetchone()[0]
        communications_before = rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0]
    preview = api.get(
        f"/applications/{APP}/notices/N-20/preview", OFFICER, credit_request_id=req, recipient_party_id=PARTY
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["data_snapshot"]["term_set_id"] == term
    assert body["data_snapshot"]["credit_request_id"] == req and body["data_snapshot"]["recipient_party_id"] == PARTY
    assert "12,360.00" in body["text"] and "2027-04-01" in body["text"]
    assert "Regulation Z disclosures are not provided" in body["text"]
    dedicated = api.get(
        f"/applications/{APP}/credit-requests/{req}/mla/disclosures/preview", OFFICER, recipient_party_id=PARTY
    )
    assert dedicated.status_code == 200, dedicated.text
    assert dedicated.json()["text"] == body["text"]
    with open_session(api.db) as rt:
        assert rt.conn.execute("SELECT count(*) FROM event").fetchone()[0] == events_before
        assert rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0] == communications_before
    assert api.post(
        f"/applications/{APP}/notices/N-20/send",
        {"recipient_party_id": PARTY, "credit_request_id": req, "method": "in_person"},
        OFFICER,
    ).status_code in (400, 403, 409)
    assert api.get(
        f"/applications/{APP}/notices/N-20/preview",
        OFFICER,
        credit_request_id="s02-cr-operating",
        recipient_party_id=PARTY,
    ).status_code in (404, 422)
    assert (
        api.get(
            f"/applications/{APP}/notices/N-20/preview", OFFICER, credit_request_id=req, recipient_party_id="missing"
        ).status_code
        == 422
    )
    added = api.post(
        f"/applications/{APP}/parties",
        {
            "party": {
                "party_kind": "individual",
                "legal_name": "Fictional Co-applicant",
                "tax_id": "000-00-0198",
                "tax_id_type": "ssn",
                "date_of_birth": "1987-04-12",
                "citizenship_status": "us_citizen",
            },
            "role": "co_applicant",
            "liability": "primary",
            "signs_note": True,
        },
        OFFICER,
    )
    assert added.status_code == 200, added.text
    assert api.get(f"/applications/{APP}/notices/N-20/preview", OFFICER, credit_request_id=req).status_code == 422
    co = added.json()["party_id"]
    other = api.get(f"/applications/{APP}/notices/N-20/preview", OFFICER, credit_request_id=req, recipient_party_id=co)
    assert other.status_code == 200 and "Fictional Co-applicant" in other.json()["text"]
    with open_session(api.db) as rt:
        new_term = record_terms(rt, req, "approved", {**terms, "payment_amount": "12361.00"}, by=OFFICER)
    revised = api.get(
        f"/applications/{APP}/notices/N-20/preview", OFFICER, credit_request_id=req, recipient_party_id=PARTY
    )
    assert revised.json()["data_snapshot"]["term_set_id"] == new_term
    assert "12,361.00" in revised.json()["text"]
