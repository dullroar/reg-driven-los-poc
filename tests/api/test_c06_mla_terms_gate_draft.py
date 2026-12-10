import pytest

from los.operations import open_session
from los.workflow.gates import check
from los.workflow.terms import record_terms
from tests.api.mla_case_fixtures import mixed_equipment_request
from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc


def setup(api):
    req, path = mixed_equipment_request(api, APP, "12000.00")
    assert (
        api.post(
            path + "/own-status",
            {
                "party_id": PARTY,
                "authority": "title_10",
                "order_start": "2027-01-01T00:00:00-06:00",
                "order_end": "2027-05-01T00:00:00-05:00",
                "source_document_id": doc(api),
                "source_reference": "Fictional order",
            },
            OFFICER,
        ).status_code
        == 200
    )
    terms = {
        "amount": "12000.00",
        "rate": "36.000",
        "maturity_date": "2027-04-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "12360.00",
    }
    return req, path, terms


@pytest.mark.operation("mla_draft.terms_evidence")
def test_mla_terms_mandatory_arbitration_blocks_actual_offered_terms(api):
    req, path, terms = setup(api)
    data = {
        "stage": "offer",
        "terms": terms,
        "document_id": doc(api),
        "source_reference": "Fictional reviewed offer",
        "clauses": {"mandatory_arbitration": True},
    }
    assert api.post(path + "/terms-evidence", data, "u-exam").status_code == 403
    assert api.post(path.replace(req, "wrong") + "/terms-evidence", data, OFFICER).status_code == 404
    response = api.post(path + "/terms-evidence", data, OFFICER)
    assert response.status_code == 200, response.text
    with open_session(api.db) as rt:
        result = check(rt, "G-03", APP, decision="approve", proposed_terms={req: terms})
        assert any(
            b.code == "G03_MLA_TERMS_232_8_C"
            and "32 CFR 232.8(c)" in b.text
            and "mandatory arbitration" in b.text.lower()
            for b in result.blockers
        )
        changed = {**terms, "payment_amount": "12360.10"}
        result = check(rt, "G-03", APP, decision="approve", proposed_terms={req: changed})
        assert not any(b.code == "G03_MLA_TERMS_232_8_C" for b in result.blockers)
        assert any(b.code == "G03_MLA_TERMS_REVIEW" for b in result.blockers)


def test_mla_terms_prepayment_binds_current_executed_term_version(api):
    req, path, terms = setup(api)
    with open_session(api.db) as rt:
        term_id = record_terms(rt, req, "executed", terms, by=OFFICER)
    data = {
        "stage": "executed",
        "term_set_id": term_id,
        "document_id": doc(api),
        "source_reference": "Fictional executed note",
        "clauses": {"prepayment_penalty": True},
    }
    response = api.post(path + "/terms-evidence", data, OFFICER)
    assert response.status_code == 200, response.text
    with open_session(api.db) as rt:
        result = check(rt, "G-05", APP)
        assert any(
            b.code == "G05_MLA_TERMS_232_8_H" and "32 CFR 232.8(h)" in b.text and "prepayment penalty" in b.text.lower()
            for b in result.blockers
        )
        record_terms(rt, req, "executed", terms, by=OFFICER)
        result = check(rt, "G-05", APP)
        assert not any(b.code == "G05_MLA_TERMS_232_8_H" for b in result.blockers)
        assert any(b.code == "G05_MLA_TERMS_REVIEW" for b in result.blockers)


def test_mla_terms_expired_status_blocks_exact_scope_on_both_gates_and_rate_read(api):
    req, path, terms = setup(api)
    assessment = api.get(path + "/mapr-assessment", OFFICER)
    assert assessment.status_code == 200, assessment.text
    advanced = api.post("/clock", {"now": "2027-03-02T09:00:00-06:00"}, "u-admin")
    assert advanced.status_code == 200, advanced.text
    for gate in ("G-03", "G-05"):
        response = api.get(f"/applications/{APP}/gates/{gate}", OFFICER)
        assert response.status_code == 200, response.text
        assert any(
            item["code"] == gate.replace("-", "") + "_MLA_COVERAGE_REVIEW" for item in response.json()["blockers"]
        )
    assert api.get(path + "/mapr-assessment", OFFICER).json()["status"] == "review"


def test_mla_terms_covered_and_unknown_primary_remain_separate(api):
    req, path, terms = setup(api)
    added = api.post(
        f"/applications/{APP}/parties",
        {
            "party": {
                "party_kind": "individual",
                "legal_name": "Second Fictional Applicant",
                "tax_id": "000-00-0182",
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
    deadlines = api.get(f"/applications/{APP}/deadlines", OFFICER).json()["legal"]
    active_disclosures = [row for row in deadlines if row["deadline_rule_id"] == "DL-41" and row["status"] == "open"]
    assert {row["subject_id"] for row in active_disclosures} == {PARTY}
    for gate in ("G-03", "G-05"):
        response = api.get(f"/applications/{APP}/gates/{gate}", OFFICER)
        assert any(
            item["code"] == gate.replace("-", "") + "_MLA_CONSUMER_REVIEW" for item in response.json()["blockers"]
        )
        assert any(item["code"] == gate.replace("-", "") + "_MLA_MAPR_REVIEW" for item in response.json()["blockers"])
    assessment = api.get(path + "/mapr-assessment", OFFICER)
    assert assessment.json()["consumer_review"] is True


def test_mla_current_proven_dwelling_exemption_wins_over_old_covered(api):
    req, path, terms = setup(api)
    collateral = api.post(
        f"/credit-requests/{req}/collateral",
        {
            "collateral": {
                "collateral_type": "dwelling_1_4",
                "has_structure": "Y",
                "residential_units": "1",
                "state": "IA",
            },
            "link": {"lien_position": "1"},
        },
        OFFICER,
    )
    assert collateral.status_code == 200, collateral.text
    for gate in ("G-03", "G-05"):
        response = api.get(f"/applications/{APP}/gates/{gate}", OFFICER)
        codes = {item["code"] for item in response.json()["blockers"]}
        assert gate.replace("-", "") + "_MLA_COVERAGE_REVIEW" not in codes
        assert gate.replace("-", "") + "_MLA_MAPR_REVIEW" not in codes
    assert api.get(path + "/mapr-assessment", OFFICER).json()["status"] == "not_applicable"


def test_mla_unscoped_unknown_does_not_add_a_blanket_scope_blocker(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {"requested_amount": "12000.00", "credit_form": "closed_end", "product_id": "other"},
            "purposes": [
                {"use_of_proceeds": "other", "amount": "12000.00", "purpose_class": "personal_family_household"}
            ],
        },
        OFFICER,
    )
    assert made.status_code == 200, made.text
    response = api.get(f"/applications/{APP}/gates/G-03", OFFICER)
    assert not any(item["code"] == "G03_MLA_COVERAGE_REVIEW" for item in response.json()["blockers"])
