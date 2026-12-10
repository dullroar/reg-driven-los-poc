"""A past proposed consummation cannot inherit today's MLA assessment."""

from tests.api.test_mla_coverage_draft import APP, OFFICER, doc


def test_mla_historical_g05_scoped_coverage_and_contract_need_review(api):
    from los.operations import open_session
    from los.workflow.terms import record_terms
    from tests.api.test_c06_mla_terms_gate_draft import setup

    req, path, terms = setup(api)
    with open_session(api.db) as rt:
        term_id = record_terms(rt, req, "executed", terms, by=OFFICER)
    rate = {
        "terms": terms,
        "months": 1,
        "advance_on": "2027-03-01",
        "fee_inventory": [],
        "document_id": doc(api),
        "source_reference": "Fictional reviewed rate evidence",
    }
    assert api.post(path + "/mapr-evidence", rate, OFFICER).status_code == 200
    clauses = {
        "waiver_legal_recourse": False,
        "mandatory_arbitration": False,
        "onerous_legal_notice": False,
        "unreasonable_legal_action_notice": False,
        "prepayment_prohibited": False,
        "prepayment_penalty": False,
        "same_creditor_rollover": False,
        "account_access": "none",
        "vehicle_title_security": False,
        "required_allotment": False,
    }
    evidence = {
        "stage": "executed",
        "term_set_id": term_id,
        "document_id": doc(api),
        "source_reference": "Fictional reviewed executed note",
        "clauses": clauses,
    }
    assert api.post(path + "/terms-evidence", evidence, OFFICER).status_code == 200
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(x for x in rows if x["rule_id"] == "AR-21" and x["subject_id"] == req)["outcome"] == "covered"
    past = api.get(f"/applications/{APP}/closing", OFFICER, consummation_date="2027-02-28").json()
    present = api.get(f"/applications/{APP}/closing", OFFICER, consummation_date="2027-03-01").json()
    assert "G05_MLA_HISTORICAL_REVIEW" in str(past["groups"])
    assert "G05_MLA_HISTORICAL_REVIEW" not in str(present["groups"])


def test_mla_historical_g05_does_not_add_unscoped_legacy_block(api):
    past = api.get(f"/applications/{APP}/closing", OFFICER, consummation_date="2027-02-28").json()
    assert "G05_MLA_HISTORICAL_REVIEW" not in str(past["groups"])
