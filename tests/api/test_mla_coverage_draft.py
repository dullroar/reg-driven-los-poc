"""C05 isolated API prototype, all persons and documents fictional."""

import pytest

APP = "s01-app-1"
REQUEST = "s01-cr-1"
PARTY = "s01-party-1"
OFFICER = "u-officer"
PATH = f"/applications/{APP}/credit-requests/{REQUEST}/mla"


def doc(api):
    return api.post("/documents", {"document_type": "other", "source": "Fictional MLA source"}, OFFICER).json()[
        "document_id"
    ]


@pytest.mark.operation("mla_draft.assess")
def test_mla_mortgage_exclusion_requires_exact_live_lien(api):
    assessment = api.get(PATH, OFFICER)
    assert assessment.status_code == 200, assessment.text
    assert assessment.json()["transaction_scope"] == "excluded_mortgage"


@pytest.mark.operation("mla_draft.check")
def test_mla_simulation_scope_and_request_party_checks(api):
    data = {
        "party_id": PARTY,
        "method": "simulation",
        "result": "covered",
        "checked_at": "2027-03-01T08:00:00-06:00",
        "source_document_id": doc(api),
        "source_reference": "fictional check",
    }
    response = api.post(PATH + "/checks", data, OFFICER)
    assert response.status_code == 200, response.text
    assert api.post(PATH + "/checks", data, OFFICER).json() == response.json()
    assert api.post(PATH + "/checks", {**data, "party_id": "not-this-app"}, OFFICER).status_code == 422
    assert api.post(PATH + "/checks", data, "u-exam").status_code == 403
    view = api.get(PATH, "u-exam").json()
    assert view["checks"][0]["result"] == "covered"
    assert view["checks"][0]["safe_harbor"] == "not_established"
    assert view["transaction_scope"] == "excluded_mortgage"


@pytest.mark.operation("mla_draft.transaction")
def test_mla_cash_out_remains_scoped_and_never_excluded_by_simulation(api):
    data = {
        "purpose": "vehicle_purchase",
        "financed_object": "fictional-car-1",
        "secured_object": "fictional-car-1",
        "cash_out": True,
        "reg_z_disclosures_apply": True,
        "consumer_credit": True,
        "source_document_id": doc(api),
        "source_reference": "Fictional allocation and security terms",
    }
    recorded = api.post(PATH + "/transaction", data, OFFICER)
    assert recorded.status_code == 200, recorded.text
    view = api.get(PATH, OFFICER).json()
    assert view["transaction_scope"] == "excluded_mortgage"  # existing separately evidenced dwelling lien prevails
    assert api.post(PATH.replace(REQUEST, "missing") + "/transaction", data, OFFICER).status_code == 404


def test_mla_cash_out_without_mortgage_is_not_a_purchase_exclusion(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {"requested_amount": "25000.00", "credit_form": "closed_end", "product_id": "rural_home"},
            "purposes": [
                {
                    "use_of_proceeds": "purchase_dwelling",
                    "amount": "25000.00",
                    "purpose_class": "personal_family_household",
                }
            ],
        },
        OFFICER,
    )
    assert made.status_code == 200, made.text
    request = made.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    data = {
        "purpose": "vehicle_purchase",
        "financed_object": "fictional-car-1",
        "secured_object": "fictional-car-1",
        "cash_out": True,
        "reg_z_disclosures_apply": True,
        "consumer_credit": True,
        "source_document_id": doc(api),
        "source_reference": "Fictional allocation and security terms",
    }
    assert api.post(path + "/transaction", data, OFFICER).status_code == 200
    assert api.get(path, OFFICER).json()["transaction_scope"] == "potentially_covered_review"


def test_mla_recorded_real_source_never_fabricates_safe_harbor(api):
    data = {
        "party_id": PARTY,
        "method": "dmdc",
        "result": "not_covered",
        "checked_at": "2027-03-01T08:00:00-06:00",
        "source_document_id": doc(api),
        "source_reference": "Staff describes recorded DoD response",
    }
    assert api.post(PATH + "/checks", data, OFFICER).status_code == 200
    check = api.get(PATH, "u-exam").json()["checks"][0]
    assert check["confidence"] == "unverified_staff_attestation" and check["safe_harbor"] == "not_established"


def test_mla_check_old_and_future_dont_claim_current_safe_harbor(api):
    data = {
        "party_id": PARTY,
        "method": "dmdc",
        "result": "not_covered",
        "checked_at": "2027-01-01T08:00:00-06:00",
        "source_document_id": doc(api),
        "source_reference": "Staff describes old response",
    }
    assert api.post(PATH + "/checks", data, OFFICER).status_code == 200
    assert api.get(PATH, OFFICER).json()["checks"][0]["safe_harbor"] == "not_established"
    assert api.post(PATH + "/checks", {**data, "checked_at": "2028-01-01T08:00:00-06:00"}, OFFICER).status_code == 422


@pytest.mark.spec("AR-21", "240")
def test_mla_registered_rule_uses_real_dwelling_lien_and_recomputes(api):
    run = api.post(f"/applications/{APP}/determinations/run", {}, OFFICER)
    assert run.status_code == 200, run.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    rule = next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == REQUEST)
    assert rule["outcome"] == "not_covered"
    changed = api.post(
        "/entities/collateral_link/s01-cl-1/facts",
        {"values": {"lien_position": "0"}, "source": "document", "change_reason": "Corrected security status"},
        OFFICER,
    )
    assert changed.status_code == 200, changed.text
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == REQUEST)["outcome"] == "indeterminate"


def test_mla_generic_evidence_writes_refused(api):
    import json

    body = {"values": {"mla_consumer_checks": json.dumps({"result": "not_covered"})}, "source": "document"}
    assert api.post(f"/entities/credit_request/{REQUEST}/facts", body, OFFICER).status_code == 422


def test_mla_simulated_primary_consumer_is_distinct_from_unknown(api):
    made = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {
                "requested_amount": "25000.00",
                "credit_form": "closed_end",
                "product_id": "rural_home",
                "term_months": "24",
                "payment_frequency": "monthly",
            },
            "purposes": [
                {
                    "use_of_proceeds": "purchase_dwelling",
                    "amount": "25000.00",
                    "purpose_class": "personal_family_household",
                }
            ],
        },
        OFFICER,
    )
    assert made.status_code == 200, made.text
    request = made.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    terms = {
        "purpose": "personal_loan",
        "financed_object": "",
        "secured_object": "",
        "cash_out": False,
        "written_installment_count": 24,
        "written_agreement_document_id": doc(api),
        "reg_z_disclosures_apply": True,
        "consumer_credit": True,
        "source_document_id": doc(api),
        "source_reference": "Fictional purchase terms and allocation",
    }
    assert api.post(path + "/transaction", terms, OFFICER).status_code == 200
    assert api.post(f"/applications/{APP}/determinations/run", {}, OFFICER).status_code == 200
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    assert next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)["outcome"] == "indeterminate"
    check = {
        "party_id": PARTY,
        "method": "simulation",
        "result": "covered",
        "checked_at": "2027-03-01T08:00:00-06:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional military status",
    }
    assert api.post(path + "/checks", check, OFFICER).status_code == 200
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    result = next(r for r in rows if r["rule_id"] == "AR-21" and r["subject_id"] == request)
    assert result["outcome"] == "indeterminate"
    detail = api.get(f"/determinations/{result['determination_id']}", OFFICER).json()
    assert detail["details"]["status"] == "covered_simulation"


def test_mla_fictional_bureau_indicator_is_report_request_and_consumer_scoped(api):
    created = api.post(
        f"/applications/{APP}/credit-requests",
        {
            "facts": {
                "requested_amount": "25000.00",
                "credit_form": "closed_end",
                "product_id": "rural_home",
                "term_months": "24",
                "payment_frequency": "monthly",
            },
            "purposes": [
                {
                    "use_of_proceeds": "purchase_dwelling",
                    "amount": "25000.00",
                    "purpose_class": "personal_family_household",
                }
            ],
        },
        OFFICER,
    )
    assert created.status_code == 200, created.text
    request = created.json()["credit_request_id"]
    path = f"/applications/{APP}/credit-requests/{request}/mla"
    terms = {
        "purpose": "personal_loan",
        "financed_object": "",
        "secured_object": "",
        "cash_out": False,
        "written_installment_count": 24,
        "written_agreement_document_id": doc(api),
        "reg_z_disclosures_apply": True,
        "consumer_credit": True,
        "source_document_id": doc(api),
        "source_reference": "Fictional purchase and cash allocation",
    }
    assert api.post(path + "/transaction", terms, OFFICER).status_code == 200
    body = {"application_id": APP, "credit_request_id": request, "permissible_purpose": "credit_transaction"}
    assert (
        api.post(f"/parties/{PARTY}/credit-reports/pull", {**body, "credit_request_id": "other"}, OFFICER).status_code
        == 422
    )
    assert (
        api.post(
            f"/parties/{PARTY}/credit-reports/pull", {**body, "permissible_purpose": "account_review"}, OFFICER
        ).status_code
        == 422
    )
    pulled = api.post(f"/parties/{PARTY}/credit-reports/pull", body, OFFICER)
    assert pulled.status_code == 200, pulled.text
    view = api.get(path, "u-exam").json()
    indicator = view["checks"][0]
    assert indicator["method"] == "fictional_bureau" and indicator["result"] == "covered"
    assert indicator["credit_report_id"] == pulled.json()["credit_report_id"]
    assert indicator["party_id"] == PARTY and indicator["credit_request_id"] == request
    assert indicator["confidence"] == "simulated" and indicator["safe_harbor"] == "not_established"
    assert api.get(PATH, OFFICER).json()["checks"] == []
    rows = api.get(f"/applications/{APP}/determinations", OFFICER).json()["items"]
    row = next(x for x in rows if x["rule_id"] == "AR-21" and x["subject_id"] == request)
    assert row["outcome"] == "indeterminate"
    detail = api.get(f"/determinations/{row['determination_id']}", OFFICER).json()["details"]
    assert detail["status"] == "covered_simulation" and detail["check_event_id"] == indicator["event_id"]
