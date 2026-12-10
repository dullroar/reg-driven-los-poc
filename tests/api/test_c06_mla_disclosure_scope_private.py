"""C06 disclosure integration with a real C05 personal-loan determination."""

import pytest

from los.db.connection import connect
from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc


@pytest.mark.spec("DL-41")
def test_mla_disclosure_actual_personal_scope_and_stale_c05_terms(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {
                "requested_amount": "5000.00",
                "credit_form": "closed_end",
                "product_id": "other",
                "term_months": "24",
                "payment_frequency": "monthly",
            },
            "purposes": [
                {"use_of_proceeds": "other", "amount": "5000.00", "purpose_class": "personal_family_household"}
            ],
        },
        OFFICER,
    )
    assert made.status_code == 200, made.text
    request = made.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    agreement, terms_doc, order = doc(api), doc(api), doc(api)
    tx = {
        "purpose": "personal_loan",
        "financed_object": "",
        "secured_object": "",
        "cash_out": False,
        "consumer_credit": True,
        "reg_z_disclosures_apply": True,
        "written_installment_count": 24,
        "written_agreement_document_id": agreement,
        "source_document_id": terms_doc,
        "source_reference": "Fictional written personal loan agreement",
    }
    response = api.post(path + "/transaction", tx, OFFICER)
    assert response.status_code == 200, response.text
    response = api.post(
        path + "/own-status",
        {
            "party_id": PARTY,
            "authority": "title_10",
            "order_start": "2027-01-01T00:00:00-06:00",
            "order_end": "2027-05-01T00:00:00-05:00",
            "source_document_id": order,
            "source_reference": "Fictional reviewed active duty order",
        },
        OFFICER,
    )
    assert response.status_code == 200, response.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "covered"
    conn = connect(api.db)
    try:
        conn.execute(
            "INSERT INTO term_set (credit_request_id,stage,amount,rate,maturity_date,first_payment_date,"
            "accrual_basis,payment_frequency,payment_amount,recorded_by,recorded_at) VALUES "
            "(?,'approved','5000','5','2029-03-01','2027-04-01','actual_365','monthly','220','u-officer',?)",
            (request, "2027-02-28T12:00:00-06:00"),
        )
        term = conn.execute("SELECT max(term_set_id) FROM term_set WHERE credit_request_id=?", (request,)).fetchone()[0]
    finally:
        conn.close()
    written, oral = doc(api), doc(api)
    disclosure_path = path + "/disclosures"
    before = api.get(f"/applications/{APP}/closing", OFFICER).json()
    assert "DL-41_NOT_MET" in str(before["groups"])
    before_file = api.get(f"/applications/{APP}/compliance-file", "u-exam")
    assert before_file.status_code == 200, before_file.text
    mla = next(item for item in before_file.json()["regimes"] if item["regime_id"] == "mla")
    duty = next(row for row in mla["deadlines"] if row["deadline_rule_id"] == "DL-41" and row["status"] == "open")
    assert duty["mla_scope"]["credit_request_id"] == request and duty["mla_scope"]["recipient_party_id"] == PARTY
    assert duty["met_by"] is None
    assert any(row["rule"] == "DL-41" and row["subject_id"] == PARTY for row in mla["reasons"])
    response = api.post(
        disclosure_path,
        {
            "party_id": PARTY,
            "term_set_id": term,
            "written_document_id": written,
            "oral_document_id": oral,
            "written_at": "2027-03-01T08:00:00-06:00",
            "oral_at": "2027-03-01T08:30:00-06:00",
            "retainable": True,
            "mapr_statement": True,
            "payment_description": True,
            "scope_attested": True,
            "method": "in_person",
        },
        OFFICER,
    )
    assert response.status_code == 200, response.text
    after = api.get(f"/applications/{APP}/closing", OFFICER).json()
    assert "DL-41_NOT_MET" not in str(after["groups"])
    after_file = api.get(f"/applications/{APP}/compliance-file", "u-exam").json()
    mla = next(item for item in after_file["regimes"] if item["regime_id"] == "mla")
    duty = next(row for row in mla["deadlines"] if row["deadline_rule_id"] == "DL-41" and row["status"] == "met")
    assert duty["mla_scope"]["credit_request_id"] == request
    assert duty["mla_scope"]["satisfaction_event_id"] == response.json()["event_id"]
    changed = api.post(
        f"/entities/credit_request/{request}/facts",
        {"values": {"term_months": "12"}, "source": "document", "change_reason": "Revised loan term"},
        OFFICER,
    )
    assert changed.status_code == 200, changed.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "indeterminate"
    stale = api.get(f"/applications/{APP}/closing", OFFICER).json()
    assert "G05_INDETERMINATE_DETERMINATION" in str(stale["groups"])
