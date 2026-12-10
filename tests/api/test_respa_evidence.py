"""Regulation X documentary scope through the API and examiner read models."""

import json

import pytest

APPLICATION = "s01-app-1"
REQUEST = "s01-cr-1"
PATH = f"/applications/{APPLICATION}/credit-requests/{REQUEST}/respa-evidence"
OFFICER = "u-officer"
EXAMINER = "u-exam"
KINDS = {
    "property": {
        "source": "Fictional title and property assessment",
        "all_security_documented": True,
        "liens": [
            {
                "collateral_link_id": "s01-cl-1",
                "collateral_id": "s01-col-1",
                "mode": "present",
                "structure_type": "one_to_four",
            }
        ],
    },
    "lender": {
        "source": "Fictional named lender's charter and financing",
        "limbs": [
            {
                "kind": "regulated_or_insured",
                "source": "Fictional FCA charter and documented funding",
                "maker_id": "fictional-farm-credit-lender",
                "federal_agency": "Farm Credit Administration",
                "funds_this_loan": True,
                "regulated_by_federal_agency": True,
            }
        ],
    },
    "transaction": {
        "source": "Fictional purchase credit agreement",
        "kind": "ordinary",
        "assistance_3h": False,
        "integrated_disclosure_applicable": True,
    },
}


def document(api, source="Fictional RESPA evidence"):
    result = api.post("/documents", {"document_type": "other", "source": source}, OFFICER)
    assert result.status_code == 200, result.text
    return result.json()["document_id"]


def payload(api, kind, doc=None):
    return {
        "kind": kind,
        "document_id": doc or document(api),
        "as_of_date": "2027-02-27",
        "evidence": KINDS[kind],
    }


def current(api):
    rows = api.get(f"/applications/{APPLICATION}/determinations", EXAMINER).json()["items"]
    row = next(item for item in rows if item["rule_id"] == "AR-20" and item["subject_id"] == REQUEST)
    response = api.get(f"/determinations/{row['determination_id']}", EXAMINER)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.spec("AR-20", "226")
@pytest.mark.operation("respa.record_evidence", "regimes.status", "regimes.dashboard")
def test_respa_attestation_is_scoped_audited_and_visible_to_examiner(api):
    doc = document(api)
    facts = {}
    for kind in KINDS:
        body = payload(api, kind, doc)
        row = api.post(PATH, body, OFFICER)
        assert row.status_code == 200, row.text
        facts[f"credit_request:{REQUEST}:respa_{kind}_basis"] = str(row.json()["fact_id"])
        replay = api.post(PATH, body, OFFICER)
        assert replay.status_code == 200 and replay.json() == row.json()
        assert row.json()["verification_status"] == "unverified"
        assert api.post(PATH, body, EXAMINER).status_code == 403
    result = current(api)
    assert result["outcome"] == "covered"
    assert result["details"]["disclosure_route"] == "partial_trid"
    for key in facts:
        assert str(result["facts_read"][key]) == facts[key]
    status = api.get(f"/applications/{APPLICATION}/regimes", EXAMINER).json()
    respa = next(item for item in status["regimes"] if item["regime_id"] == "respa")
    assert respa["mark"] == "attention"
    assert any(reason["subject_id"] == REQUEST and reason["rule"] == "AR-20" for reason in respa["reasons"])
    dash = api.get("/regimes/dashboard", EXAMINER, regime="respa").json()["items"]
    assert next(item for item in dash if item["application_id"] == APPLICATION)["marks"]["respa"] == "attention"


@pytest.mark.operation("respa.record_evidence")
def test_respa_scope_and_write_port_reject_forged_lineage(api):
    body = payload(api, "property")
    assert api.post(PATH.replace(APPLICATION, "different-app"), body, OFFICER).status_code == 404
    assert api.post(PATH, {**body, "as_of_date": "2037-02-27"}, OFFICER).status_code == 422
    assert api.post(PATH, {**body, "document_id": "not-recorded"}, OFFICER).status_code == 422
    assert api.post(PATH, {**body, "evidence": {**body["evidence"], "scope_snapshot": {}}}, OFFICER).status_code == 422
    wrong_link = {**body["evidence"]["liens"][0], "collateral_link_id": "not-a-request-link"}
    assert api.post(PATH, {**body, "evidence": {**body["evidence"], "liens": [wrong_link]}}, OFFICER).status_code == 422
    raw = {"values": {"respa_property_basis": json.dumps(body["evidence"])}, "source": "document"}
    assert api.post(f"/entities/credit_request/{REQUEST}/facts", raw, OFFICER).status_code == 422
    facts = api.get(f"/entities/credit_request/{REQUEST}/facts", OFFICER).json()["facts"]
    assert "respa_property_basis" not in facts


@pytest.mark.spec("AR-20")
@pytest.mark.operation("respa.record_evidence")
def test_respa_lien_revision_reopens_review_until_exact_reattestation(api):
    doc = document(api)
    for kind in KINDS:
        response = api.post(PATH, payload(api, kind, doc), OFFICER)
        assert response.status_code == 200, response.text
    old = current(api)
    assert old["outcome"] == "covered"
    changed = api.post(
        "/entities/collateral_link/s01-cl-1/facts",
        {"values": {"lien_position": "2"}, "source": "document", "change_reason": "Corrected title priority"},
        OFFICER,
    )
    assert changed.status_code == 200, changed.text
    assert current(api)["outcome"] == "indeterminate"
    review = api.post(PATH, {**payload(api, "property", doc), "change_reason": "Reviewed corrected title"}, OFFICER)
    assert review.status_code == 200, review.text
    new = current(api)
    assert new["outcome"] == "covered"
    assert new["determination_id"] != old["determination_id"]
    assert (
        new["facts_read"][f"credit_request:{REQUEST}:respa_property_basis"]
        != old["facts_read"][f"credit_request:{REQUEST}:respa_property_basis"]
    )


@pytest.mark.spec("AR-20", "G-05")
@pytest.mark.operation("closing.get", "determinations.request_override", "determinations.approve_override")
def test_respa_a_generic_override_does_not_supply_missing_closing_evidence(api):
    run = api.post(f"/applications/{APPLICATION}/determinations/run", {}, OFFICER)
    assert run.status_code == 200, run.text
    original = current(api)
    assert original["outcome"] == "indeterminate"
    asked = api.post(
        f"/determinations/{original['determination_id']}/override",
        {"outcome": "exempt", "reason": "A fictional reviewer proposes an exception without documented scope."},
        OFFICER,
    )
    assert asked.status_code == 200, asked.text
    approved = api.post(f"/overrides/{asked.json()['override_id']}/approve", {"authority": "Demo policy"}, "u-appr1")
    assert approved.status_code == 200, approved.text
    closing = api.get(f"/applications/{APPLICATION}/closing", OFFICER)
    assert closing.status_code == 200, closing.text
    assert any(
        row["code"] == "G05_INDETERMINATE_DETERMINATION" and row["spec_id"] == "AR-20"
        for row in closing.json()["blockers"]
    )


@pytest.mark.spec("AR-20")
@pytest.mark.parametrize("change", ["new optional fact", "new collateral link"])
def test_respa_shared_property_scope_revalidates_first_facts_and_membership(api, change):
    for kind in KINDS:
        result = api.post(PATH, payload(api, kind), OFFICER)
        assert result.status_code == 200, result.text
    assert current(api)["outcome"] == "covered"
    if change == "new optional fact":
        changed = api.post(
            "/entities/collateral/s01-col-1/facts",
            {"values": {"cooperative_unit": "true"}, "source": "document"},
            OFFICER,
        )
    else:
        changed = api.post(
            f"/credit-requests/{REQUEST}/collateral",
            {
                "collateral": {"collateral_type": "dwelling_1_4", "state": "IA", "has_structure": "Y"},
                "link": {"lien_position": "1"},
                "source": "document",
            },
            OFFICER,
        )
    assert changed.status_code == 200, changed.text
    assert current(api)["outcome"] == "indeterminate"


@pytest.mark.operation("respa.record_evidence")
@pytest.mark.parametrize(
    ("role", "expected"), [("underwriter", 200), ("compliance", 200), ("customer_service_rep", 403), ("appraiser", 403)]
)
def test_respa_only_designated_staff_can_record_an_attestation(api, user_with, role, expected):
    response = api.post(PATH, payload(api, "lender"), user_with(role))
    assert response.status_code == expected, response.text


@pytest.mark.spec("AR-20")
def test_respa_construction_scope_reopens_when_the_documented_loan_term_changes(api):
    for kind in ("property", "lender"):
        response = api.post(PATH, payload(api, kind), OFFICER)
        assert response.status_code == 200, response.text
    facts_url = f"/entities/credit_request/{REQUEST}/facts"
    first_term = {"values": {"term_months": "12"}, "source": "document", "change_reason": "Fictional construction term"}
    changed = api.post(facts_url, first_term, OFFICER)
    assert changed.status_code == 200, changed.text
    body = payload(api, "transaction")
    body["evidence"] = {
        "source": "Fictional construction agreement and transfer of title to first user",
        "kind": "construction",
        "residential_1_4_construction": True,
        "temporary_financing": True,
        "term_start": "2027-03-01",
        "term_end": "2028-03-01",
        "first_user_title_transfer": True,
    }
    recorded = api.post(PATH, body, OFFICER)
    assert recorded.status_code == 200, recorded.text
    assert current(api)["outcome"] == "covered"
    changed = api.post(facts_url, {**first_term, "values": {"term_months": "13"}}, OFFICER)
    assert changed.status_code == 200, changed.text
    assert current(api)["outcome"] == "indeterminate"
