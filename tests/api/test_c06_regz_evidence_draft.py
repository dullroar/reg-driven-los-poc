import pytest

from tests.api.test_c06_mla_disclosure_private import PATH, body, prepare


@pytest.mark.operation("mla_disclosure_draft.regz_evidence")
def test_mla_regz_separate_document_version_timing_and_request_scope(api):
    term = prepare(api)
    assert api.post(PATH, body(term), "u-officer").status_code == 200
    assert api.get(PATH + "/evidence-status", "u-officer").json()["reg_z_status"] == "review"
    assert api.get(PATH + "/evidence-status", "u-officer").json()["n20_evidence_status"] == "review"

    def doc(kind):
        result = api.post("/documents", {"document_type": kind, "source": "Fictional Reg Z record"}, "u-officer")
        assert result.status_code == 200, result.text
        return result.json()["document_id"]

    disclosure, ack = doc("notice"), doc("other")
    digest = "a" * 64
    recorded = api.post(
        f"/entities/document/{disclosure}/facts", {"values": {"hash": digest}, "source": "document"}, "u-officer"
    )
    assert recorded.status_code == 200, recorded.text
    payload = {
        "party_id": "s01-party-1",
        "term_set_id": term,
        "disclosure_document_id": disclosure,
        "acknowledgement_document_id": ack,
        "content_version": "demo-version-1",
        "source_reference": "Fictional separate provided Reg Z record",
        "provided_at": "2027-03-01T08:40:00-06:00",
        "disclosure_kind": "closed_end_complete_package",
    }
    assert (
        api.post(PATH + "/reg-z-evidence", {**payload, "disclosure_document_id": doc("other")}, "u-officer").status_code
        == 422
    )
    assert api.post(PATH + "/reg-z-evidence", {**payload, "content_version": ""}, "u-officer").status_code == 422
    assert (
        api.post(PATH + "/reg-z-evidence", {**payload, "disclosure_kind": "loan_estimate"}, "u-officer").status_code
        == 422
    )
    assert api.post(PATH + "/reg-z-evidence", {**payload, "term_set_id": term - 1}, "u-officer").status_code == 422
    wrong = api.post(PATH + "/reg-z-evidence", {**payload, "party_id": "wrong"}, "u-officer")
    assert wrong.status_code == 422
    assert (
        api.post(
            PATH + "/reg-z-evidence", {**payload, "acknowledgement_document_id": disclosure}, "u-officer"
        ).status_code
        == 422
    )
    assert api.post(PATH + "/reg-z-evidence", payload, "u-exam").status_code == 403
    accepted = api.post(PATH + "/reg-z-evidence", payload, "u-officer")
    assert accepted.status_code == 200, accepted.text
    result = api.get(PATH + "/evidence-status", "u-officer").json()
    assert result["reg_z_status"] == "attested" and result["reg_z_evidence_type"] == "staff_attestation"
    assert result["n20_evidence_status"] == "staff_attested"
    changed = api.post(
        f"/entities/document/{disclosure}/facts",
        {"values": {"hash": "b" * 64}, "source": "document", "change_reason": "Corrected version"},
        "u-officer",
    )
    assert changed.status_code == 200, changed.text
    assert api.get(PATH + "/evidence-status", "u-officer").json()["reg_z_status"] == "review"
    accepted = api.post(PATH + "/reg-z-evidence", payload, "u-officer")
    assert accepted.status_code == 200, accepted.text
    second = api.post(
        "/applications/s01-app-1/parties",
        {
            "party": {
                "party_kind": "individual",
                "legal_name": "Fictional second applicant",
                "tax_id": "000-00-0152",
                "tax_id_type": "ssn",
                "date_of_birth": "1987-04-12",
                "citizenship_status": "us_citizen",
            },
            "role": "co_applicant",
            "liability": "primary",
            "signs_note": True,
        },
        "u-officer",
    )
    assert second.status_code == 200, second.text
    assert api.get(PATH + "/evidence-status", "u-officer").json()["reg_z_status"] == "review"
    from datetime import datetime

    from los.deadlines.mla_regz_evidence_draft import assessed
    from los.operations import open_session
    from los.workflow.terms import record_terms

    with open_session(api.db) as rt:
        early = datetime.fromisoformat("2027-03-01T08:30:00-06:00")
        later = datetime.fromisoformat("2027-03-01T08:50:00-06:00")
        assert assessed(rt, "s01-app-1", "s01-cr-1", "s01-party-1", early) is None
        assert assessed(rt, "s01-app-1", "s01-cr-1", "wrong", later) is None
        assert assessed(rt, "s01-app-1", "wrong", "s01-party-1", later) is None
        assert assessed(rt, "s01-app-1", "s01-cr-1", "s01-party-1", later) == accepted.json()["event_id"]
        terms = {
            "amount": "1000",
            "rate": "5",
            "maturity_date": "2030-01-01",
            "first_payment_date": "2027-04-01",
            "accrual_basis": "actual_365",
            "payment_frequency": "monthly",
            "payment_amount": "90",
        }
        record_terms(rt, "s01-cr-1", "executed", terms, by="u-officer")
    assert api.get(PATH + "/evidence-status", "u-officer").json()["reg_z_status"] == "review"


def test_mla_regz_g05_requires_timely_separate_evidence_for_covered_person(api):
    from datetime import datetime

    from los.operations import open_session
    from los.workflow.gates import check
    from los.workflow.terms import record_terms
    from tests.api.mla_case_fixtures import mixed_equipment_request
    from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc

    req, path = mixed_equipment_request(api, APP, "12000.00")
    order = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional order",
    }
    assert api.post(path + "/own-status", order, OFFICER).status_code == 200
    terms = {
        "amount": "12000.00",
        "rate": "5",
        "maturity_date": "2030-01-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "1000",
    }
    with open_session(api.db) as rt:
        term = record_terms(rt, req, "approved", terms, by=OFFICER)
    dpath = path + "/disclosures"
    now = "2027-03-01T09:00:00-06:00"
    written = {
        "party_id": PARTY,
        "term_set_id": term,
        "written_document_id": doc(api),
        "oral_document_id": doc(api),
        "written_at": now,
        "oral_at": now,
        "retainable": True,
        "mapr_statement": True,
        "payment_description": True,
        "scope_attested": True,
        "method": "in_person",
    }
    assert api.post(dpath, written, OFFICER).status_code == 200
    with open_session(api.db) as rt:
        codes = {b.code for b in check(rt, "G-05", APP, consummation_at=datetime.fromisoformat(now)).blockers}
        assert "G05_MLA_REGZ_REVIEW" in codes
    notice = api.post(
        "/documents", {"document_type": "notice", "source": "Fictional provided package"}, OFFICER
    ).json()["document_id"]
    assert (
        api.post(
            f"/entities/document/{notice}/facts", {"values": {"hash": "a" * 64}, "source": "document"}, OFFICER
        ).status_code
        == 200
    )
    payload = {
        "party_id": PARTY,
        "term_set_id": term,
        "disclosure_document_id": notice,
        "acknowledgement_document_id": doc(api),
        "content_version": "example-v1",
        "source_reference": "Fictional provided package",
        "provided_at": now,
        "disclosure_kind": "closed_end_complete_package",
    }
    assert api.post(dpath + "/reg-z-evidence", payload, OFFICER).status_code == 200
    with open_session(api.db) as rt:
        codes = {b.code for b in check(rt, "G-05", APP, consummation_at=datetime.fromisoformat(now)).blockers}
        assert "G05_MLA_REGZ_REVIEW" not in codes
        early = "2027-03-01T08:59:59-06:00"
        codes = {b.code for b in check(rt, "G-05", APP, consummation_at=datetime.fromisoformat(early)).blockers}
        assert "G05_MLA_REGZ_REVIEW" in codes
    assert api.post("/clock", {"now": "2027-03-01T10:00:00-06:00"}, "u-admin").status_code == 200
    with open_session(api.db) as rt:
        later = "2027-03-01T10:00:00-06:00"
        codes = {b.code for b in check(rt, "G-05", APP, consummation_at=datetime.fromisoformat(later)).blockers}
        assert "G05_MLA_REGZ_REVIEW" not in codes


def test_mla_regz_unknown_coapplicant_gets_coverage_review_not_known_regz_duty(api):
    from tests.api.mla_case_fixtures import mixed_equipment_request
    from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc

    req, path = mixed_equipment_request(api, APP, "12000.00")
    order = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional order",
    }
    assert api.post(path + "/own-status", order, OFFICER).status_code == 200
    added = api.post(
        f"/applications/{APP}/parties",
        {
            "party": {
                "party_kind": "individual",
                "legal_name": "Fictional unknown co-applicant",
                "tax_id": "000-00-0176",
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
    other = added.json()["party_id"]
    response = api.get(f"/applications/{APP}/gates/G-05", OFFICER)
    assert response.status_code == 200, response.text
    blocks = response.json()["blockers"]
    assert any(b["code"] == "G05_MLA_CONSUMER_REVIEW" for b in blocks)
    regz = [b for b in blocks if b["code"] == "G05_MLA_REGZ_REVIEW"]
    assert len(regz) == 1 and PARTY in regz[0]["text"]
    assert all(other not in b["text"] for b in regz)
