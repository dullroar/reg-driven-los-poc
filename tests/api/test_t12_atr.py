"""Ability-to-repay review must cover the actual loan and belong to its request."""

from decimal import Decimal

import pytest
from starlette.testclient import TestClient

from los.runtime import close_runtime
from los.web.app import create_app
from los.workflow import terms
from los.workflow.gates import check
from tests.api.conftest import NOW, REFERENCE_DIR
from tests.api.test_decisions import APP, OFFICER, PARTY, REQUEST, UW1, runtime, set_status
from tests.api.test_t11_dti import linked_evidence
from tests.web.conftest import sign_in
from tests.web.screen_text import visible_text

PATH = f"/credit-requests/{REQUEST}/atr"
TERMS = {
    "amount": "250000.00",
    "rate": "6.625",
    "maturity_date": "2057-04-01",
    "first_payment_date": "2027-05-01",
    "accrual_basis": "actual_365",
    "payment_frequency": "monthly",
    "payment_amount": "1600.78",
}
pytestmark = pytest.mark.spec("AR-22", "AT-91")


def _review(api, reviewed_terms=TERMS, *, verified_income=True, parties=(PARTY,)):
    data = linked_evidence(api)
    document = data["income"][0]["supporting_document_id"]
    data["income"][0].update(verification="verified" if verified_income else "unverified", party_id=PARTY, kind="wages")
    data["debts"][0].update(party_id=PARTY, kind="current_debt")
    rate = str(Decimal(reviewed_terms["rate"]) / 100)
    data["loan"].update(
        principal=reviewed_terms["amount"], term_months=360, introductory_rate=rate, fully_indexed_rate=rate
    )
    saved = api.post(f"/credit-requests/{REQUEST}/dti", {"evidence": data}, UW1)
    assert saved.status_code == 200, saved.text
    return {
        "document_id": document,
        "calculation_id": saved.json()["calculation_id"],
        "terms": reviewed_terms,
        "conclusion": "can_repay",
        "rationale": "Reviewed the recurring income and obligations and the remaining income.",
        "income_review": {"document_id": document, "future_changes_considered": True},
        "employment": [{"party_id": PARTY, "method": "oral", "notes": "Verified current employment with payroll."}],
        "simultaneous_loan": {"document_id": document, "included": False},
        "mortgage_obligations": {"document_id": document, "included": False},
        "current_debt": [{"party_id": party, "document_id": document} for party in parties],
        "credit_history": [{"party_id": party, "document_id": document} for party in parties],
    }


def record_atr_for_offer(api, reviewed_terms, *, parties=(PARTY,)):
    review = _review(api, reviewed_terms, parties=parties)
    saved = api.post(PATH, {"evidence": review}, UW1)
    assert saved.status_code == 200, saved.text


def _atr_codes(result):
    return {blocker.code for blocker in result.blockers if blocker.spec_id == "AR-22"}


def test_atr_without_verified_income_blocks_offer_but_can_deny(api, db_path):
    set_status(db_path, "underwriting")
    review = _review(api, verified_income=False)
    response = api.post(PATH, {"evidence": review}, UW1)
    assert response.status_code == 422, response.text
    rt = runtime(db_path)
    try:
        assert _atr_codes(check(rt, "G-03", APP, decision="approve", proposed_terms={REQUEST: TERMS}))
        assert not _atr_codes(check(rt, "G-03", APP, decision="deny"))
    finally:
        close_runtime(rt)


@pytest.mark.operation("underwriting.preview_atr", "underwriting.record_atr")
def test_atr_scope_versions_and_terms_at_offer_and_closing(api, db_path):
    set_status(db_path, "underwriting")
    review = _review(api)
    assert api.post(PATH, {"evidence": review}, OFFICER).status_code == 403
    response = api.post(PATH, {"evidence": review}, UW1)
    assert response.status_code == 200, response.text
    assessed = api.get(PATH, UW1).json()
    assert assessed["details"]["general_atr_complete"] is True
    assert assessed["conclusion"] == "can_repay"
    rt = runtime(db_path)
    try:
        assert not _atr_codes(check(rt, "G-03", APP, decision="approve", proposed_terms={REQUEST: TERMS}))
        changed = {**TERMS, "rate": "6.750"}
        assert _atr_codes(check(rt, "G-03", APP, decision="approve", proposed_terms={REQUEST: changed}))
        terms.record_terms(rt, REQUEST, "executed", TERMS, by="u-closer")
        assert not _atr_codes(check(rt, "G-05", APP, consummation_at=NOW))
        terms.record_terms(rt, REQUEST, "executed", changed, by="u-closer")
        assert _atr_codes(check(rt, "G-05", APP, consummation_at=NOW))
    finally:
        close_runtime(rt)


@pytest.mark.operation("underwriting.record_atr_scope")
def test_atr_scope_exclusion_requires_a_linked_document_and_current_scope(api, db_path):
    review = _review(api)
    url = f"/credit-requests/{REQUEST}/atr-scope"
    body = {
        "exclusion": "timeshare",
        "document_id": review["document_id"],
        "rationale": "The reviewed agreement identifies a regulated timeshare interest.",
    }
    assert api.post(url, body, OFFICER).status_code == 403
    invalid = api.post(url, {**body, "document_id": "unlinked"}, UW1)
    assert invalid.status_code == 422, invalid.text
    bare_fact = api.post(
        f"/entities/credit_request/{REQUEST}/facts",
        {"values": {"atr_scope_evidence": '{"exclusion":"timeshare"}'}, "source": "staff_observed"},
        UW1,
    )
    assert bare_fact.status_code == 422, bare_fact.text
    documented = api.post(url, body, UW1)
    assert documented.status_code == 200, documented.text
    assert documented.json()["details"]["scope"] == "not_applicable"
    from tests.api.test_decisions import set_fact

    set_fact(db_path, "credit_request", REQUEST, "term_months", 240, "applicant_stated")
    assessment = api.get(PATH, UW1)
    assert assessment.json()["details"]["scope"] == "unresolved"


def test_atr_page_explains_missing_verified_factors(api, db_path):
    set_status(db_path, "underwriting")
    with TestClient(create_app(db_path, REFERENCE_DIR), follow_redirects=False) as client:
        sign_in(client, UW1)
        response = client.get(f"/applications/{APP}/decision")
        assert response.status_code == 200, response.text
        text = visible_text(response.text)
        assert "Ability to repay" in text
        assert "Credit history" in text
        assert "Verified income or assets" in text
