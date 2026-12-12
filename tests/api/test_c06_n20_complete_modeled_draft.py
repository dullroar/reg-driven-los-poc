"""Bounded modeled evidence workflow; no independent legal/content authentication."""

from datetime import datetime, timedelta
from hashlib import sha256

import pytest

from los.deadlines.mla_disclosure_evidence_private import assess_party
from los.deadlines.mla_regz_evidence_draft import assessed
from los.operations import open_session
from los.workflow.terms import record_terms
from tests.api.mla_case_fixtures import mixed_equipment_request
from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc


@pytest.mark.spec("N-20")
def test_mla_n20_modeled_scoped_written_oral_and_regz_evidence(api):
    req, path = mixed_equipment_request(api, APP, "12000.00")
    order = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional active duty order",
    }
    assert api.post(path + "/own-status", order, OFFICER).status_code == 200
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
        event_count = rt.conn.execute("SELECT count(*) FROM event").fetchone()[0]
        comm_count = rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0]
    endpoint = path + "/disclosures"
    before = api.get(endpoint + "/evidence-status", OFFICER).json()
    assert before["n20_evidence_status"] == "review"
    preview = api.get(
        f"/applications/{APP}/notices/N-20/preview", OFFICER, credit_request_id=req, recipient_party_id=PARTY
    )
    assert preview.status_code == 200, preview.text
    assert preview.json()["data_snapshot"]["term_set_id"] == term
    assert "Regulation Z disclosures are not provided" in preview.json()["text"]
    assert api.get(endpoint + "/evidence-status", OFFICER).json()["n20_evidence_status"] == "review"
    with open_session(api.db) as rt:
        assert rt.conn.execute("SELECT count(*) FROM event").fetchone()[0] == event_count
        assert rt.conn.execute("SELECT count(*) FROM communication").fetchone()[0] == comm_count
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
    assert api.post(endpoint, written, OFFICER).status_code == 200
    after_mla = api.get(endpoint + "/evidence-status", OFFICER).json()
    assert after_mla["status"] == "met" and after_mla["n20_evidence_status"] == "review"
    content = (
        b"Fictional Regulation Z package for the 12000 dollar, one-month demonstration; not an official disclosure."
    )
    digest = sha256(content).hexdigest()
    notice = api.post(
        "/documents", {"document_type": "notice", "source": "Fictional separately provided Reg Z package"}, OFFICER
    ).json()["document_id"]
    assert (
        api.post(
            f"/entities/document/{notice}/facts", {"values": {"hash": digest}, "source": "document"}, OFFICER
        ).status_code
        == 200
    )
    acknowledgement = doc(api)
    regz = {
        "party_id": PARTY,
        "term_set_id": term,
        "disclosure_document_id": notice,
        "acknowledgement_document_id": acknowledgement,
        "content_version": "fictional-package-v1",
        "source_reference": "Fictional package and separately dated acknowledgement",
        "provided_at": now,
        "disclosure_kind": "closed_end_complete_package",
    }
    assert api.post(endpoint + "/reg-z-evidence", {**regz, "party_id": "wrong"}, OFFICER).status_code == 422
    assert (
        api.post(endpoint + "/reg-z-evidence", {**regz, "acknowledgement_document_id": "missing"}, OFFICER).status_code
        == 422
    )
    assert api.post(endpoint + "/reg-z-evidence", {**regz, "term_set_id": term - 1}, OFFICER).status_code == 422
    saved = api.post(endpoint + "/reg-z-evidence", regz, OFFICER)
    assert saved.status_code == 200, saved.text
    assert saved.json()["verification"] == "staff_attested_not_independently_authenticated"
    final = api.get(endpoint + "/evidence-status", OFFICER).json()
    assert final["n20_evidence_status"] == "staff_attested" and final["reg_z_status"] == "attested"
    obligation = datetime.fromisoformat(now)
    with open_session(api.db) as rt:
        from los.workflow.events import events_of

        record = next(
            e for e in events_of(rt, APP, "mla_regz_package_attested_draft") if e.event_id == saved.json()["event_id"]
        )
        assert record.payload["content_hash"] == digest
        assert record.payload["disclosure_document_id"] == notice
        assert record.payload["acknowledgement_document_id"] == acknowledgement
        assert rt.store.get("document", acknowledgement, "received_or_generated_at").value == obligation
        assert assess_party(rt, APP, req, PARTY, obligation_at=obligation).status == "met"
        assert assessed(rt, APP, req, PARTY, obligation) == saved.json()["event_id"]
        assert assessed(rt, APP, req, PARTY, obligation - timedelta(seconds=1)) is None
        assert assessed(rt, APP, req, "wrong", obligation) is None
