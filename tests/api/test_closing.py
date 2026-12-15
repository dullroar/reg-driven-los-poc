"""The closing, disbursement and booking operations over HTTP, with no screen."""

import json
from datetime import date

import pytest

from los.clock import FixedClock
from los.runtime import close_runtime, open_runtime
from los.workflow.closing import record_executed_terms
from los.workflow.events import record_event
from los.workflow.terms import record_terms
from tests.api.conftest import NOW, REFERENCE_DIR

CLOSER = "u-closer"
AUTH = "u-fauth"
REL = "u-frel"
BOTH = "u-both"
OFFICER = "u-officer"
APP = "APP1"
REQUEST = "CR1"
DAY = "2027-03-01"
TERMS = {
    "amount": "400000.00",
    "rate": "5.250",
    "maturity_date": "2037-03-01",
    "first_payment_date": "2027-04-01",
    "accrual_basis": "actual_365",
    "payment_frequency": "monthly",
    "payment_amount": "2500.00",
}
CLASSIFICATION = {
    "gl_account_map": {"loan": "1100"},
    "call_report_category": "RC-C 4",
    "cecl_segment": "farm_real_estate",
    "risk_weight": "100",
}


def _row(rt, table, row_id, **parents):
    names = ["id", *parents, "created_at", "created_by"]
    values = [row_id, *parents.values(), rt.clock.now().isoformat(), "setup"]
    rt.conn.execute(f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})", values)


def _fact(rt, entity, entity_id, attribute, value, source="applicant_stated"):
    rt.store.set(entity, entity_id, attribute, value, source=source, collected_by="setup", change_reason="test")


def _determine(rt, rule_id, subject_id, outcome, **details):
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, missing_facts,"
        " facts_read, params_read, outcomes_read, rationale, cites, evaluated_at)"
        " VALUES (?, '1', 'x', ?, ?, ?, '[]', '{}', '{}', '{}', '', '[]', ?)",
        (rule_id, subject_id, outcome, json.dumps(details), rt.clock.now().isoformat()),
    )


@pytest.fixture
def closing(db_path, api):
    """The API over a database with one approved application (`APP1`) that has equal approved and executed terms."""
    rt = open_runtime(db_path, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        rt.conn.execute(
            "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
            (BOTH, BOTH, json.dumps(["funding_authorizer", "funding_releaser"])),
        )
        _row(rt, "party", "P1")
        _row(rt, "application", APP)
        _row(rt, "application_party", "AP1", application_id=APP, party_id="P1")
        _row(rt, "credit_request", REQUEST, application_id=APP)
        _row(rt, "collateral", "COL1")
        _row(rt, "collateral_link", "CL1", credit_request_id=REQUEST, collateral_id="COL1")
        _fact(rt, "application_party", "AP1", "role", "applicant")
        _fact(rt, "party", "P1", "entity_type", "sole_proprietorship")
        _fact(rt, "collateral", "COL1", "has_structure", "N")
        _fact(rt, "collateral_link", "CL1", "lien_position_confirmed", True)
        _fact(rt, "application", APP, "status", "closing_prep", source="system_derived")
        _determine(rt, "AR-04", REQUEST, "not_covered")
        from tests.workflow.test_gates_g05_g07 import _real_non_hpml

        _real_non_hpml(rt, REQUEST, "CL1", "COL1")
        _determine(rt, "AR-07", REQUEST, "not_required", appraisal_copies_required=False)
        _determine(rt, "AR-09", REQUEST, "not_required")
        _determine(rt, "AR-12", APP, "in_territory")
        _determine(rt, "AR-16", "CL1", "no_structure")
        _determine(rt, "AR-18", REQUEST, "not_applicable", reason="no_consumer_report_used_in_pricing")
        _determine(rt, "AR-19", REQUEST, "not_hvcre", exclusion="small_loan")
        _determine(rt, "AR-14", REQUEST, "ybs", scope_status="included", young=True, beginning=False, small=True)
        record_event(rt, APP, "determinations_changed", by="setup")
        record_event(rt, APP, "notice_sent:N-05", by="setup")
        record_event(rt, APP, "EV-01", by="setup")
        record_event(rt, APP, "lending_limit_checked", by="setup")
        record_terms(rt, REQUEST, "approved", TERMS, by="u-appr1")
        record_executed_terms(rt, REQUEST, TERMS, by=CLOSER)
        rt.conn.commit()
    finally:
        close_runtime(rt)
    return api


def consummate(api) -> str:
    response = api.post(f"/applications/{APP}/consummate", {"consummation_date": DAY}, CLOSER)
    assert response.status_code == 200, response.text
    return response.json()["loan_ids"][0]


def authorize(api, loan_id: str, user: str = AUTH, verification: str | None = "call-back") -> str:
    body = {"loan_id": loan_id, "amount": "400000.00", "payee": "Ada Farm LLC"}
    if verification:
        body["payee_verification"] = verification
    response = api.post(f"/applications/{APP}/disbursements", body, user)
    assert response.status_code == 200, response.text
    return response.json()["disbursement_id"]


def funded(api) -> str:
    loan_id = consummate(api)
    assert api.post(f"/disbursements/{authorize(api, loan_id)}/release", {}, REL).status_code == 200
    return loan_id


# -- closing.get -------------------------------------------------------------------------------------


@pytest.mark.operation("closing.get")
def test_get_lists_the_blockers_of_a_seeded_application_in_groups(api):
    response = api.get("/applications/s01-app-1/closing", OFFICER)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["passed"] is False
    assert set(data["groups"]) == {
        "determinations",
        "waiting_periods",
        "disclosures",
        "flood",
        "stock",
        "evidence",
        "terms",
        "other",
    }
    assert [b["code"] for b in data["groups"]["terms"]] == ["G05_TERMS_MISSING"]
    assert data["groups"]["determinations"] or data["groups"]["flood"] or data["groups"]["disclosures"]
    assert sum(len(items) for items in data["groups"].values()) == len(data["blockers"])
    assert data["terms"][0]["differences"] is None


@pytest.mark.operation("closing.get")
def test_get_shows_approved_beside_executed_with_each_difference(closing):
    clean = closing.get(f"/applications/{APP}/closing", OFFICER).json()
    assert clean["passed"] is True, clean["blockers"]
    assert clean["terms"][0]["differences"] == []
    assert clean["terms"][0]["approved"]["amount"] == "400000.00"
    changed = closing.post(f"/credit-requests/{REQUEST}/executed-terms", {"terms": {**TERMS, "rate": "5.260"}}, CLOSER)
    assert changed.status_code == 200, changed.text
    data = closing.get(f"/applications/{APP}/closing", OFFICER).json()
    assert data["terms"][0]["differences"] == [{"field": "rate", "approved": "5.250", "executed": "5.260"}]
    assert [b["code"] for b in data["groups"]["terms"]] == ["G05_TERMS_DIFFER"]


@pytest.mark.operation("closing.get")
def test_get_refusals(api):
    assert api.get("/applications/nothing/closing", OFFICER).status_code == 404
    assert api.get("/applications/s01-app-1/closing").status_code == 401


# -- closing.record_executed_terms -------------------------------------------------------------------


@pytest.mark.operation("closing.record_executed_terms")
def test_record_executed_terms(closing):
    response = closing.post(f"/credit-requests/{REQUEST}/executed-terms", {"terms": TERMS}, CLOSER)
    assert response.status_code == 200, response.text
    assert response.json()["credit_request_id"] == REQUEST


@pytest.mark.operation("closing.record_executed_terms")
def test_record_executed_terms_refusals(closing):
    path = f"/credit-requests/{REQUEST}/executed-terms"
    role = closing.post(path, {"terms": TERMS}, OFFICER)
    assert role.status_code == 403
    assert role.json()["error"]["code"] == "role"
    bad = closing.post(path, {"terms": {**TERMS, "amount": "lots"}}, CLOSER)
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "invalid_fact"
    assert closing.post("/credit-requests/nothing/executed-terms", {"terms": TERMS}, CLOSER).status_code == 404


# -- closing.consummate ------------------------------------------------------------------------------


@pytest.mark.operation("closing.consummate")
def test_consummate_creates_the_loan(closing):
    response = closing.post(f"/applications/{APP}/consummate", {"consummation_date": DAY}, CLOSER)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "consummated"
    assert len(data["loan_ids"]) == 1
    after = closing.get(f"/applications/{APP}/closing", OFFICER).json()
    assert after["loans"][0]["loan_id"] == data["loan_ids"][0]


@pytest.mark.operation("closing.consummate")
def test_consummate_while_a_waiting_period_runs_is_gate_blocked(closing, db_path):
    rt = open_runtime(db_path, clock=FixedClock(NOW), reference_dir=REFERENCE_DIR)
    try:
        rt.conn.execute(
            "UPDATE determination SET superseded_at = 'x' WHERE rule_id = 'AR-07' AND subject_id = ?", (REQUEST,)
        )
        _determine(rt, "AR-07", REQUEST, "required", appraisal_copies_required=True)
        record_event(rt, APP, "EV-08", by="setup", payload={"valuation_id": "V1"})
        record_event(
            rt, APP, "appraisal_copy_delivered", by="setup", payload={"valuation_id": "V1", "method": "in_person"}
        )
        rt.conn.commit()
    finally:
        close_runtime(rt)
    # Both the closing view and the act show the same waiting period.
    view = closing.get(f"/applications/{APP}/closing", OFFICER, consummation_date=DAY).json()
    assert view["groups"]["waiting_periods"], view["blockers"]
    response = closing.post(f"/applications/{APP}/consummate", {"consummation_date": DAY}, CLOSER)
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "gate_blocked"
    assert "G05_BEFORE_EARLIEST_CONSUMMATION_DATE" in [b["code"] for b in error["blockers"]]


@pytest.mark.operation("closing.consummate")
def test_consummate_refusals(closing):
    body = {"consummation_date": DAY}
    role = closing.post(f"/applications/{APP}/consummate", body, OFFICER)
    assert role.status_code == 403
    assert role.json()["error"]["code"] == "role"
    assert closing.post("/applications/nothing/consummate", body, CLOSER).status_code == 404
    consummate(closing)
    again = closing.post(f"/applications/{APP}/consummate", body, CLOSER)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "workflow"


# -- disbursements -----------------------------------------------------------------------------------


@pytest.mark.operation("disbursements.authorize", "disbursements.list", "disbursements.release")
def test_authorize_list_and_release(closing):
    loan_id = consummate(closing)
    disbursement_id = authorize(closing, loan_id)
    listed = closing.get(f"/applications/{APP}/disbursements", REL).json()["items"]
    assert [i["disbursement_id"] for i in listed] == [disbursement_id]
    assert listed[0]["amount"] == "400000.00"
    assert listed[0]["authorized_by"] == AUTH
    assert listed[0]["state"] == "authorized"
    assert listed[0]["blockers"] == []
    released = closing.post(f"/disbursements/{disbursement_id}/release", {}, REL)
    assert released.status_code == 200, released.text
    assert released.json()["status"] == "funded"
    item = closing.get(f"/applications/{APP}/disbursements", REL).json()["items"][0]
    assert item["state"] == "released"
    assert item["released_by"] == REL


@pytest.mark.operation("disbursements.list")
def test_list_shows_the_blockers_before_the_release(closing):
    disbursement_id = authorize(closing, consummate(closing), verification=None)
    item = closing.get(f"/applications/{APP}/disbursements", REL).json()["items"][0]
    assert item["disbursement_id"] == disbursement_id
    assert "G06_PAYEE_NOT_VERIFIED" in [b["code"] for b in item["blockers"]]
    response = closing.post(f"/disbursements/{disbursement_id}/release", {}, REL)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "gate_blocked"
    assert closing.get("/applications/nothing/disbursements", REL).status_code == 404


@pytest.mark.operation("disbursements.authorize")
def test_authorize_refusals(closing):
    loan_id = consummate(closing)
    path = f"/applications/{APP}/disbursements"
    body = {"loan_id": loan_id, "amount": "10.00", "payee": "Ada"}
    assert closing.post(path, body, OFFICER).json()["error"]["code"] == "role"
    zero = closing.post(path, {**body, "amount": "0.00"}, AUTH)
    assert zero.status_code == 422
    assert zero.json()["error"]["code"] == "invalid_fact"
    assert closing.post(path, {**body, "loan_id": "nothing"}, AUTH).status_code == 404


@pytest.mark.operation("disbursements.change_payee", "disbursements.release")
def test_change_payee_and_the_released_payee_is_fixed(closing):
    disbursement_id = authorize(closing, consummate(closing))
    path = f"/disbursements/{disbursement_id}/payee"
    body = {"payee": "Ada Farm Supply", "payee_verification": "invoice check", "reason": "new invoice"}
    assert closing.post(path, body, AUTH).status_code == 200
    item = closing.get(f"/applications/{APP}/disbursements", REL).json()["items"][0]
    assert item["payee"] == "Ada Farm Supply"
    assert item["payee_changed_by"] == AUTH
    assert closing.post(f"/disbursements/{disbursement_id}/release", {}, REL).status_code == 200
    late = closing.post(path, body, AUTH)
    assert late.status_code == 409
    assert late.json()["error"]["code"] == "workflow"


@pytest.mark.operation("disbursements.change_payee")
def test_change_payee_refusals(closing):
    disbursement_id = authorize(closing, consummate(closing))
    path = f"/disbursements/{disbursement_id}/payee"
    body = {"payee": "X", "payee_verification": "y", "reason": "z"}
    assert closing.post(path, body, REL).json()["error"]["code"] == "role"
    assert closing.post("/disbursements/nothing/payee", body, AUTH).status_code == 404


@pytest.mark.operation("disbursements.release")
def test_one_user_with_both_roles_can_not_authorize_and_release(closing):
    disbursement_id = authorize(closing, consummate(closing), user=BOTH)
    response = closing.post(f"/disbursements/{disbursement_id}/release", {}, BOTH)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "control"
    assert closing.post(f"/disbursements/{disbursement_id}/release", {}, AUTH).json()["error"]["code"] == "role"
    assert closing.post("/disbursements/nothing/release", {}, REL).status_code == 404


# -- loans -------------------------------------------------------------------------------------------


@pytest.mark.operation("loans.book")
def test_a_booked_rate_that_differs_from_the_executed_rate_is_gate_blocked(closing):
    loan_id = funded(closing)
    response = closing.post(
        f"/loans/{loan_id}/book",
        {"booked_terms": {**TERMS, "rate": "5.260"}, "classification": CLASSIFICATION},
        CLOSER,
    )
    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "gate_blocked"
    assert [b["code"] for b in error["blockers"]] == ["G07_TERMS_DIFFER"]
    assert error["blockers"][0]["spec_id"] == "G-07"
    assert closing.get(f"/loans/{loan_id}/snapshot", OFFICER).status_code == 404


@pytest.mark.operation("loans.book")
def test_book_refusals(closing):
    body = {"booked_terms": TERMS, "classification": CLASSIFICATION}
    assert closing.post("/loans/nothing/book", body, CLOSER).status_code == 404
    loan_id = consummate(closing)
    early = closing.post(f"/loans/{loan_id}/book", body, CLOSER)
    assert early.status_code == 409
    assert early.json()["error"]["code"] == "workflow"
    assert closing.post(f"/loans/{loan_id}/book", {"classification": {}}, CLOSER).status_code == 400


@pytest.mark.operation("loans.book", "loans.snapshot")
def test_booking_stores_a_snapshot_that_reads_the_same_twice(closing):
    loan_id = funded(closing)
    booked = closing.post(f"/loans/{loan_id}/book", {"booked_terms": TERMS, "classification": CLASSIFICATION}, CLOSER)
    assert booked.status_code == 200, booked.text
    assert booked.json()["status"] == "booked"
    first = closing.get(f"/loans/{loan_id}/snapshot", OFFICER)
    second = closing.get(f"/loans/{loan_id}/snapshot", OFFICER)
    assert first.status_code == 200, first.text
    assert first.json() == second.json()
    content = first.json()["content"]
    assert content["terms"][REQUEST]["booked"]["rate"] == "5.250"
    assert content["terms"][REQUEST]["approved"]["amount"] == "400000.00"
    assert first.json()["written_by"] == CLOSER
    again = closing.post(f"/loans/{loan_id}/book", {"booked_terms": TERMS, "classification": CLASSIFICATION}, CLOSER)
    assert again.status_code == 409


@pytest.mark.operation("loans.snapshot")
def test_snapshot_refusals(closing):
    assert closing.get("/loans/nothing/snapshot", OFFICER).status_code == 404
    assert closing.get("/loans/nothing/snapshot").status_code == 401
    assert date.fromisoformat(DAY)
