import pytest

from tests.api.mla_case_fixtures import mixed_equipment_request
from tests.api.test_mla_coverage_draft import APP, OFFICER, PARTY, doc


def test_mla_mapr_closing_date_requires_matching_documented_advance(api):
    from los.operations import open_session
    from los.workflow.terms import record_terms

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
    evidence = {
        "terms": terms,
        "months": 1,
        "advance_on": "2027-03-01",
        "fee_inventory": [],
        "document_id": doc(api),
        "source_reference": "Fictional reviewed schedule",
    }
    assert api.post(path + "/mapr-evidence", evidence, OFFICER).status_code == 200
    with open_session(api.db) as rt:
        record_terms(rt, req, "executed", terms, by=OFFICER)
    aligned = api.get(f"/applications/{APP}/closing", OFFICER, consummation_date="2027-03-01").json()
    changed = api.get(f"/applications/{APP}/closing", OFFICER, consummation_date="2027-03-02").json()
    assert not any(x["code"] == "G05_MLA_MAPR_REVIEW" for x in aligned["blockers"])
    assert any(x["code"] == "G05_MLA_MAPR_REVIEW" for x in changed["blockers"])


@pytest.mark.parametrize(
    "charge_kind", ["credit_insurance", "debt_cancellation", "debt_suspension", "ancillary", "participation_fee"]
)
def test_mla_mapr_ancillary_charge_alone_moves_rate_above_limit(api, charge_kind):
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
    fee = api.post(
        f"/applications/{APP}/fees",
        {"credit_request_id": req, "fee_type": "credit_report", "amount": "10.00"},
        OFFICER,
    )
    assert fee.status_code == 200, fee.text
    evidence = {
        "terms": {
            "amount": "12000.00",
            "rate": "36.000",
            "maturity_date": "2027-04-01",
            "first_payment_date": "2027-04-01",
            "accrual_basis": "actual_365",
            "payment_frequency": "monthly",
            "payment_amount": "12360.00",
        },
        "months": 1,
        "advance_on": "2027-03-01",
        "fee_inventory": [
            {
                "fee_id": fee.json()["fee_id"],
                "kind": charge_kind,
                "source_document_id": doc(api),
                "timing": "prepaid_from_proceeds",
            }
        ],
        "document_id": doc(api),
        "source_reference": "Fictional reviewed ancillary charge and complete fee inventory",
    }
    result = api.post(path + "/mapr-evidence", evidence, OFFICER)
    assert result.status_code == 200, result.text
    from los.operations import open_session
    from los.workflow.decision import _gate_blockers

    with open_session(api.db) as rt:
        reasons = _gate_blockers(rt, APP, "approve", {req: evidence["terms"]})
    assert any("exceeds" in reason.lower() for reason in reasons)


def test_mla_mapr_gate_unproved_evidence_stays_review(api):
    req, path = mixed_equipment_request(api, APP, "25000.00")
    status = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional order",
    }
    assert api.post(path + "/own-status", status, OFFICER).status_code == 200
    for gate in ("G-03", "G-05"):
        data = api.get(f"/applications/{APP}/gates/{gate}", OFFICER).json()
        assert any(x["code"] == gate.replace("-", "") + "_MLA_MAPR_REVIEW" for x in data["blockers"])


@pytest.mark.operation("mla_draft.mapr_evidence", "mla_draft.mapr_assessment")
def test_mla_mapr_documented_schedule_is_bound_to_proposed_and_executed_terms(api):
    from los.operations import open_session
    from los.workflow.decision import _gate_blockers
    from los.workflow.gates import check
    from los.workflow.terms import record_terms

    req, path = mixed_equipment_request(api, APP, "12000.00")
    status = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional order",
    }
    assert api.post(path + "/own-status", status, OFFICER).status_code == 200
    terms = {
        "amount": "12000.00",
        "rate": "36.000",
        "maturity_date": "2027-04-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "12360.00",
    }
    evidence = {
        "terms": terms,
        "months": 1,
        "advance_on": "2027-03-01",
        "fee_inventory": [],
        "document_id": doc(api),
        "source_reference": "Fictional reviewed agreement and complete fee inventory",
    }
    assert api.post(path + "/mapr-evidence", evidence, "u-exam").status_code == 403
    response = api.post(path + "/mapr-evidence", evidence, OFFICER)
    assert response.status_code == 200, response.text
    with open_session(api.db) as rt:
        safe = _gate_blockers(rt, APP, "approve", {req: terms})
        assert not any("military lending rate" in s.lower() for s in safe)
        record_terms(rt, req, "executed", terms, by=OFFICER)
        assert not any(b.code == "G05_MLA_MAPR_REVIEW" for b in check(rt, "G-05", APP).blockers)
        changed = {**terms, "payment_amount": "12360.10"}
        assert any("military lending rate" in s.lower() for s in _gate_blockers(rt, APP, "approve", {req: changed}))
        record_terms(rt, req, "executed", changed, by=OFFICER)
        assert any(b.code == "G05_MLA_MAPR_REVIEW" for b in check(rt, "G-05", APP).blockers)
    evidence["terms"] = changed
    response = api.post(path + "/mapr-evidence", evidence, OFFICER)
    assert response.status_code == 200, response.text
    with open_session(api.db) as rt:
        assert any("exceeds" in s.lower() for s in _gate_blockers(rt, APP, "approve", {req: changed}))
        assert any(b.code == "G05_MLA_MAPR_EXCEEDS" for b in check(rt, "G-05", APP).blockers)
    visible = api.get(path + "/mapr-assessment", OFFICER)
    assert visible.status_code == 200, visible.text
    assert visible.json()["status"] == "above" and visible.json()["basis"] == "executed"
    assert str(visible.json()["mapr"]) == "36.010"
    charged = api.post(
        f"/applications/{APP}/fees", {"credit_request_id": req, "fee_type": "credit_report", "amount": "10.00"}, OFFICER
    )
    assert charged.status_code == 200, charged.text
    with open_session(api.db) as rt:
        assert any("military lending rate" in s.lower() for s in _gate_blockers(rt, APP, "approve", {req: changed}))
    assert api.get(path + "/mapr-assessment", OFFICER).json()["status"] == "review"
    evidence["fee_inventory"] = [
        {
            "fee_id": charged.json()["fee_id"],
            "kind": "finance_charge",
            "source_document_id": doc(api),
            "timing": "prepaid_from_proceeds",
        }
    ]
    assert api.post(path + "/mapr-evidence", evidence, OFFICER).status_code == 200
    with open_session(api.db) as rt:
        assert any("exceeds" in s.lower() for s in _gate_blockers(rt, APP, "approve", {req: changed}))
    updated = api.post(
        f"/entities/fee/{charged.json()['fee_id']}/facts",
        {"values": {"amount": "11.00"}, "source": "document", "change_reason": "Corrected source amount"},
        OFFICER,
    )
    assert updated.status_code == 200, updated.text
    with open_session(api.db) as rt:
        assert any("military lending rate" in s.lower() for s in _gate_blockers(rt, APP, "approve", {req: changed}))


def test_mla_mapr_evidence_wrong_request_document_and_fee_inventory_are_refused(api):
    path = f"/applications/{APP}/credit-requests/s01-cr-1/mla/mapr-evidence"
    terms = {
        "amount": "25000.00",
        "rate": "36.000",
        "maturity_date": "2027-04-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": "25750.00",
    }
    evidence = {
        "terms": terms,
        "months": 1,
        "advance_on": "2027-03-01",
        "fee_inventory": [],
        "document_id": doc(api),
        "source_reference": "Fictional reviewed inventory",
    }
    assert api.post(path.replace("s01-cr-1", "s02-cr-operating"), evidence, OFFICER).status_code == 404
    assert api.post(path, {**evidence, "document_id": "missing"}, OFFICER).status_code == 422
    assert api.post(path, {**evidence, "fee_inventory": ["unexplained"]}, OFFICER).status_code == 422
    assert api.post(path, {**evidence, "advance_on": "2027-03-02"}, OFFICER).status_code == 422


@pytest.mark.parametrize(("payment", "expected"), [("12360.00", 200), ("12360.10", 409)])
def test_mla_mapr_http_approval_exact_boundary(api, payment, expected):
    created = api.post("/applications", {"channel": "in_person"}, OFFICER)
    assert created.status_code == 200, created.text
    app = created.json()["application_id"]
    linked = api.post(
        f"/applications/{app}/parties",
        {
            "party": {
                "party_kind": "individual",
                "legal_name": "Fictional Farmer",
                "tax_id": "000-00-0129",
                "tax_id_type": "ssn",
                "date_of_birth": "1988-04-12",
                "citizenship_status": "us_citizen",
            },
            "role": "applicant",
            "liability": "primary",
            "signs_note": True,
        },
        OFFICER,
    )
    assert linked.status_code == 200, linked.text
    party = linked.json()["party_id"]
    address = api.post(
        f"/entities/party/{party}/children/address",
        {
            "values": {
                "address_type": "residence",
                "line1": "100 Example Lane",
                "city": "Exampleton",
                "state": "IA",
                "postal_code": "50000",
                "county_fips": "19169",
            },
            "source": "applicant_stated",
        },
        OFFICER,
    )
    assert address.status_code == 200, address.text
    facts = api.post(
        f"/entities/party/{party}/facts",
        {
            "values": {
                "owns_agricultural_land": "Y",
                "produces_agricultural_products": "Y",
                "farming_posture": "part_time",
                "existing_exposure": "0.00",
                "identity_verification": '{"method":"id","result":"verified"}',
                "alert_status": "none",
            },
            "source": "document",
        },
        OFFICER,
    )
    assert facts.status_code == 200, facts.text
    facts = api.post(
        f"/entities/application/{app}/facts",
        {"values": {"notice_recipient_party_id": party, "speculation_attestation": "Y"}, "source": "document"},
        OFFICER,
    )
    assert facts.status_code == 200, facts.text
    org = api.post(
        f"/applications/{app}/organization",
        {
            "originating_institution_id": "demo-originating-institution",
            "originating_office_id": "demo-originating-office",
        },
        OFFICER,
    )
    assert org.status_code == 200, org.text
    req, path = mixed_equipment_request(api, app, "12000.00")
    status = {
        "party_id": party,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional order",
    }
    assert api.post(path + "/own-status", status, OFFICER).status_code == 200
    terms = {
        "amount": "12000.00",
        "rate": "36.000",
        "maturity_date": "2027-04-01",
        "first_payment_date": "2027-04-01",
        "accrual_basis": "actual_365",
        "payment_frequency": "monthly",
        "payment_amount": payment,
    }
    evidence = {
        "terms": terms,
        "months": 1,
        "advance_on": "2027-03-01",
        "fee_inventory": [],
        "document_id": doc(api),
        "source_reference": "Fictional reviewed agreement and complete fee inventory",
    }
    assert api.post(path + "/mapr-evidence", evidence, OFFICER).status_code == 200
    clause = {
        "waiver_legal_recourse": False,
        "mandatory_arbitration": False,
        "onerous_legal_notice": False,
        "unreasonable_legal_action_notice": False,
        "prepayment_prohibited": False,
        "prepayment_penalty": False,
        "required_allotment": False,
        "account_access": "none",
        "vehicle_title_security": False,
        "same_creditor_rollover": False,
    }
    contract = {
        "stage": "offer",
        "terms": terms,
        "document_id": doc(api),
        "source_reference": "Fictional reviewed contract",
        "clauses": clause,
    }
    assert api.post(path + "/terms-evidence", contract, OFFICER).status_code == 200
    complete = api.post(f"/applications/{app}/complete", {}, OFFICER)
    assert complete.status_code == 200, complete.text
    assert api.post(f"/applications/{app}/determinations/run", {}, OFFICER).status_code == 200
    offer = api.post(
        f"/applications/{app}/decision",
        {"decision": "approve", "risk_rating": 3, "approved_terms": {req: terms}},
        "u-appr1",
    )
    assert offer.status_code == expected, offer.text
    if expected == 409:
        assert any(b["code"] == "G03_MLA_MAPR_EXCEEDS" for b in offer.json()["error"]["blockers"])
    else:
        assert offer.json()["status"] == "approved"
        from los.operations import open_session
        from los.workflow.terms import current_terms

        with open_session(api.db) as rt:
            assert str(current_terms(rt, req, "approved")["payment_amount"]) == payment


def test_mla_prepayment_closing_blocker_requires_exact_covered_request(api):
    req, path = mixed_equipment_request(api, APP, "12000.00")
    status = {
        "party_id": PARTY,
        "authority": "title_10",
        "order_start": "2027-01-01T00:00:00-06:00",
        "order_end": "2027-05-01T00:00:00-05:00",
        "source_document_id": doc(api),
        "source_reference": "Fictional order",
    }
    assert api.post(path + "/own-status", status, OFFICER).status_code == 200
    facts = api.post(
        f"/entities/credit_request/{req}/facts",
        {"values": {"prepayment_penalty_months": "12"}, "source": "document"},
        OFFICER,
    )
    assert facts.status_code == 200, facts.text
    gate = api.get(f"/applications/{APP}/gates/G-05", OFFICER).json()
    assert any(b["code"] == "G05_MLA_PREPAYMENT_PROHIBITED" for b in gate["blockers"])
    from los.clock import FixedClock
    from los.runtime import close_runtime, open_runtime
    from tests.api.conftest import NOW, REFERENCE_DIR

    rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        rt.store.set("application", APP, "status", "closing_prep", source="system_derived", collected_by=OFFICER)
        prior = rt.conn.execute(
            "SELECT count(*) FROM event WHERE application_id=? AND event_type='EV-16'", (APP,)
        ).fetchone()[0]
    finally:
        close_runtime(rt)
    attempt = api.post(f"/applications/{APP}/consummate", {"consummation_date": "2027-03-01"}, "u-closer")
    assert attempt.status_code == 409, attempt.text
    assert "G05_MLA_PREPAYMENT_PROHIBITED" in attempt.text
    rt = open_runtime(api.db, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        assert (
            rt.conn.execute(
                "SELECT count(*) FROM event WHERE application_id=? AND event_type='EV-16'", (APP,)
            ).fetchone()[0]
            == prior
        )
    finally:
        close_runtime(rt)
    correction = api.post(
        f"/entities/credit_request/{req}/facts",
        {
            "values": {"prepayment_penalty_months": "0"},
            "source": "document",
            "change_reason": "Corrected the stated duration",
        },
        OFFICER,
    )
    assert correction.status_code == 200, correction.text
    gate = api.get(f"/applications/{APP}/gates/G-05", OFFICER).json()
    assert not any(b["code"] == "G05_MLA_PREPAYMENT_PROHIBITED" for b in gate["blockers"])
    assert any(b["code"] == "G05_MLA_MAPR_REVIEW" for b in gate["blockers"])
