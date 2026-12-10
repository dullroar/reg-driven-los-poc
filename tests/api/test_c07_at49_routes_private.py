"""Partial Regulation X routes preserve the independent counseling duty."""

import pytest

from tests.api.respa_fixture import attest_home
from tests.api.test_respa_counseling import APP, BASE, CREDIT, OFFICER, document, duty, trigger


@pytest.mark.spec("AT-49")
@pytest.mark.parametrize("route", ["integrated", "assistance", "incomplete"])
def test_respa_partial_routes_preserve_counseling_and_limit_x_exceptions(api, route):
    if route != "integrated":
        change = api.post(
            "/entities/collateral_link/s01-cl-1/facts",
            {
                "values": {"lien_position": "2"},
                "source": "document",
                "change_reason": "Fictional junior assistance lien",
            },
            OFFICER,
        )
        assert change.status_code == 200, change.text
    attest_home(api, APP, CREDIT, "s01-cl-1", "s01-col-1", OFFICER, "2027-02-22")
    if route != "integrated":
        from los.operations import open_session
        from los.workflow.terms import record_terms

        with open_session(api.db) as rt:
            record_terms(
                rt,
                CREDIT,
                "executed",
                {
                    "amount": "250000.00",
                    "rate": "0",
                    "maturity_date": "2047-03-01",
                    "first_payment_date": "2047-03-01",
                    "accrual_basis": "actual_365",
                    "payment_frequency": "monthly",
                    "payment_amount": "1.00",
                },
                by=OFFICER,
            )
        proof = {
            "source": "Fictional assistance agreement",
            "assistance_purpose": "home_buyer_assistance",
            "contract_no_interest": True,
            "repayment_condition": "deferred_20_years",
            "minimum_deferral_years": 20,
            "costs_only_permitted": True,
            "fees_bona_fide_reasonable": True,
            "credit_extended": "250000.00",
            "application_fee": "300.00",
            "counseling_fee": "699.99",
            "disclosure_provided": "1026.18",
            "disclosure_complies": True,
        }
        if route == "incomplete":
            del proof["contract_no_interest"]
        tx = {
            "kind": "transaction",
            "document_id": document(api, "Fictional assistance source"),
            "as_of_date": "2027-03-01",
            "change_reason": "Fictional assistance transaction",
            "evidence": {
                "source": "Fictional assistance loan",
                "kind": "ordinary",
                "integrated_disclosure_applicable": False,
                "assistance_3h": proof,
            },
        }
        response = api.post(BASE + "/respa-evidence", tx, OFFICER)
        assert response.status_code == 200, response.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    ar20 = next(row for row in rows if row["rule_id"] == "AR-20" and row["subject_id"] == CREDIT)
    assert ar20["outcome"] == "covered"
    detail = api.get(f"/determinations/{ar20['determination_id']}", OFFICER).json()
    assert (
        detail["details"]["disclosure_route"]
        == {"integrated": "partial_trid", "assistance": "partial_3h", "incomplete": "unknown"}[route]
    )
    trigger(api, received_at="2027-03-01T08:00:00-06:00", office_dates=["2027-03-02", "2027-03-03", "2027-03-04"])
    assert duty(api)["status"] == "open"
    for rule, trigger_kind in (
        ("DL-36", "written_application"),
        ("DL-37", "sufficient_information"),
        ("DL-38", "settlement"),
    ):
        occurrence = {
            "rule": rule,
            "trigger_kind": trigger_kind,
            "trigger_at": "2027-03-01T08:00:00-06:00",
            "received_by": "settlement_agent" if rule == "DL-38" else "lender",
            "collateral_link_id": "s01-cl-1",
            "trigger_document_id": document(api, "Fictional application receipt"),
            "route_document_id": document(api, "Fictional route evidence"),
            "calendar_document_id": document(api, "Fictional calendar"),
            "office_open_dates": ["2027-03-02", "2027-03-03", "2027-03-04"],
            "calendar_through": "2027-03-04",
            "recipient_party_id": "s01-party-1",
        }
        result = api.post(BASE + "/respa-x/occurrences", occurrence, OFFICER)
        assert result.status_code == 200, result.text
        event = result.json()["event_id"]
        row = next(
            r
            for r in api.get(f"/applications/{APP}/deadlines", OFFICER).json()["legal"]
            if r["deadline_rule_id"] == rule and r["trigger_event_id"] == event
        )
        assert row["status"] == ("open" if route == "incomplete" else "not_applicable")


def test_respa_assistance_amount_must_match_current_documented_credit_terms(api):
    from los.operations import open_session
    from los.workflow.terms import record_terms

    change = api.post(
        "/entities/collateral_link/s01-cl-1/facts",
        {"values": {"lien_position": "2"}, "source": "document", "change_reason": "Fictional junior lien"},
        OFFICER,
    )
    assert change.status_code == 200
    attest_home(api, APP, CREDIT, "s01-cl-1", "s01-col-1", OFFICER, "2027-02-22")
    terms = {
        "amount": "250000.00",
        "rate": "0",
        "maturity_date": "2047-03-01",
        "first_payment_date": "2047-03-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "1.00",
    }
    with open_session(api.db) as rt:
        term_id = record_terms(rt, CREDIT, "executed", terms, by=OFFICER)
    proof = {
        "source": "Fictional assistance agreement",
        "assistance_purpose": "home_buyer_assistance",
        "contract_no_interest": True,
        "repayment_condition": "deferred_20_years",
        "minimum_deferral_years": 20,
        "costs_only_permitted": True,
        "fees_bona_fide_reasonable": True,
        "credit_extended": "100000.00",
        "application_fee": "300.00",
        "counseling_fee": "699.99",
        "disclosure_provided": "1026.18",
        "disclosure_complies": True,
    }
    tx = {
        "kind": "transaction",
        "document_id": document(api, "Fictional signed assistance agreement"),
        "as_of_date": "2027-03-01",
        "change_reason": "Record signed agreement",
        "evidence": {
            "source": "Fictional signed terms",
            "kind": "ordinary",
            "integrated_disclosure_applicable": False,
            "assistance_3h": proof,
        },
    }
    forged = {**tx, "evidence": {**tx["evidence"], "assistance_terms_snapshot": {"term_set_id": term_id}}}
    assert api.post(BASE + "/respa-evidence", forged, OFFICER).status_code == 422
    saved = api.post(BASE + "/respa-evidence", tx, OFFICER)
    assert saved.status_code == 200, saved.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    ar20 = next(row for row in rows if row["rule_id"] == "AR-20" and row["subject_id"] == CREDIT)
    detail = api.get(f"/determinations/{ar20['determination_id']}", OFFICER).json()
    assert detail["details"]["disclosure_route"] == "unknown"
    assert term_id > 0
    proof["credit_extended"] = "250000.00"
    tx["change_reason"] = "Correct signed credit amount"
    corrected = api.post(BASE + "/respa-evidence", tx, OFFICER)
    assert corrected.status_code == 200, corrected.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    ar20 = next(row for row in rows if row["rule_id"] == "AR-20" and row["subject_id"] == CREDIT)
    detail = api.get(f"/determinations/{ar20['determination_id']}", OFFICER).json()
    assert detail["details"]["disclosure_route"] == "partial_3h"
    original_fact = api.get(f"/entities/credit_request/{CREDIT}/facts", OFFICER).json()["facts"][
        "respa_transaction_basis"
    ]
    assert original_fact["value"]["assistance_terms_snapshot"]["term_set_id"] == term_id
    trigger(api, received_at="2027-03-01T08:00:00-06:00", office_dates=["2027-03-02", "2027-03-03", "2027-03-04"])
    assert duty(api)["status"] == "open"
    occurrence = {
        "rule": "DL-37",
        "trigger_kind": "sufficient_information",
        "trigger_at": "2027-03-01T08:00:00-06:00",
        "received_by": "lender",
        "trigger_document_id": document(api, "Receipt"),
        "route_document_id": document(api, "Route"),
        "calendar_document_id": document(api, "Calendar"),
        "office_open_dates": ["2027-03-02", "2027-03-03", "2027-03-04"],
        "calendar_through": "2027-03-04",
        "recipient_party_id": "s01-party-1",
    }
    occurrence_response = api.post(BASE + "/respa-x/occurrences", occurrence, OFFICER)
    assert occurrence_response.status_code == 200, occurrence_response.text
    occurrence_id = occurrence_response.json()["event_id"]

    def get_duty():
        return next(
            r
            for r in api.get(f"/applications/{APP}/deadlines", OFFICER).json()["legal"]
            if r["deadline_rule_id"] == "DL-37" and r["trigger_event_id"] == occurrence_id
        )

    assert get_duty()["status"] == "not_applicable"
    with open_session(api.db) as rt:
        next_id = record_terms(rt, CREDIT, "executed", {**terms, "amount": "240000.00"}, by=OFFICER)
    assert next_id != term_id
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    ar20 = next(row for row in rows if row["rule_id"] == "AR-20" and row["subject_id"] == CREDIT)
    detail = api.get(f"/determinations/{ar20['determination_id']}", OFFICER).json()
    assert detail["outcome"] == "covered" and detail["details"]["disclosure_route"] == "unknown"
    assert get_duty()["status"] == "open"
    assert duty(api)["status"] == "open"
