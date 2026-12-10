import pytest

from los.operations import open_session
from tests.api.respa_fixture import attest_home
from tests.api.test_notices_fees import APP, OFFICER, UNDERWRITER, prepare


def count(api):
    with open_session(api.db) as rt:
        return rt.conn.execute("SELECT count(*) FROM fee WHERE credit_request_id=?", ("s01-cr-1",)).fetchone()[0]


def doc(api):
    return api.post("/documents", {"document_type": "other", "source": "Fictional fee instructions"}, OFFICER).json()[
        "document_id"
    ]


@pytest.mark.operation("fees.charge")
def test_respa_fee_explicit_prohibited_rejected_before_allocation_and_unrelated_unchanged(api):
    prepare(api)
    attest_home(api, "s01-app-1", "s01-cr-1", "s01-cl-1", "s01-col-1", OFFICER, "2027-02-22")
    assert (
        api.post(
            f"{APP}/organization",
            {
                "originating_institution_id": "demo-originating-institution",
                "originating_office_id": "demo-originating-office",
            },
            OFFICER,
        ).status_code
        == 200
    )
    assert api.post(f"{APP}/determinations/run", {}, OFFICER).status_code == 200
    source = doc(api)
    base = {"credit_request_id": "s01-cr-1", "fee_type": "credit_report", "amount": "45.00"}
    proposal = {
        "document_id": source,
        "payer_party_id": "s01-party-1",
        "imposing_institution_id": "demo-originating-institution",
        "charged_by": "lender",
        "loan_scope": "federally_related_made_by_lender",
        "statement": "tila_required",
        "charge_purpose": "preparation_or_distribution",
    }
    before = count(api)
    answer = api.post(f"{APP}/fees", {**base, "respa_fee_proposal": proposal}, OFFICER)
    assert answer.status_code == 409, answer.text
    assert "prohibited" in answer.json()["error"]["message"]
    assert count(api) == before
    assert api.post(f"{APP}/fees", base, OFFICER).status_code == 200
    assert api.post(f"{APP}/fees", {**base, "respa_fee_proposal": proposal}, UNDERWRITER).status_code == 403
    assert (
        api.post(
            f"{APP}/fees", {**base, "respa_fee_proposal": {**proposal, "document_id": "missing"}}, OFFICER
        ).status_code
        == 422
    )


def test_respa_fee_proposal_review_and_unrelated_are_distinct(api):
    prepare(api)
    attest_home(api, "s01-app-1", "s01-cr-1", "s01-cl-1", "s01-col-1", OFFICER, "2027-02-22")
    assert (
        api.post(
            f"{APP}/organization",
            {
                "originating_institution_id": "demo-originating-institution",
                "originating_office_id": "demo-originating-office",
            },
            OFFICER,
        ).status_code
        == 200
    )
    assert api.post(f"{APP}/determinations/run", {}, OFFICER).status_code == 200
    source = doc(api)
    base = {"credit_request_id": "s01-cr-1", "fee_type": "credit_report", "amount": "45.00"}
    proposal = {
        "document_id": source,
        "payer_party_id": "s01-party-1",
        "imposing_institution_id": "demo-originating-institution",
        "charged_by": "lender",
        "loan_scope": "unknown",
        "statement": "tila_required",
        "charge_purpose": "preparation_or_distribution",
    }
    before = count(api)
    assert api.post(f"{APP}/fees", {**base, "respa_fee_proposal": proposal}, OFFICER).status_code == 409
    assert count(api) == before
    assert (
        api.post(
            f"{APP}/fees", {**base, "respa_fee_proposal": {**proposal, "imposing_institution_id": "missing"}}, OFFICER
        ).status_code
        == 409
    )
    assert (
        api.post(
            f"{APP}/fees",
            {
                **base,
                "respa_fee_proposal": {
                    **proposal,
                    "loan_scope": "other",
                    "statement": "other",
                    "charge_purpose": "other",
                },
            },
            OFFICER,
        ).status_code
        == 200
    )
