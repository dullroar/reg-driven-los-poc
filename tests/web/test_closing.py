"""The closing screens: G-05 blockers, executed terms, consummation, disbursement (G-06) and booking (G-07)."""

import json
import re

import pytest

from los.clock import FixedClock
from los.runtime import close_runtime, open_runtime
from los.workflow.closing import record_executed_terms
from los.workflow.events import record_event
from los.workflow.terms import record_terms
from tests.api.test_closing import (
    APP,
    CLOSER,
    DAY,
    REQUEST,
    TERMS,
    _determine,
    _fact,
    _row,
)
from tests.web.conftest import NOW, REFERENCE_DIR, sign_in

AUTH, REL, BOTH, OFFICER = "u-fauth", "u-frel", "u-both", "u-officer"
CLOSING = f"/applications/{APP}/closing"
DISBURSEMENTS = f"/applications/{APP}/disbursements"
BOOKING = f"/applications/{APP}/booking"
CLASSIFICATION = {
    "gl_loan": "1100",
    "call_report_category": "RC-C 4",
    "cecl_segment": "farm_real_estate",
    "risk_weight": "100",
}


@pytest.fixture
def approved(db_path):
    """One approved application with equal approved and executed terms."""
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
    return db_path


def consummate(client) -> str:
    sign_in(client, CLOSER)
    done = client.post(f"{CLOSING}/consummate", data={"consummation_date": DAY})
    assert done.status_code == 303, done.text
    page = client.get(BOOKING)
    return re.search(r"aria-label=\"Loan (\w+)\"", page.text).group(1)


def authorize(client, loan_id: str, user: str = AUTH) -> None:
    sign_in(client, user)
    sent = client.post(
        DISBURSEMENTS,
        data={"loan_id": loan_id, "amount": "400000.00", "payee": "Ada Farm LLC", "payee_verification": "call-back"},
    )
    assert sent.status_code == 303, sent.text


def disbursement_id(client) -> str:
    return client.get(DISBURSEMENTS).text.split("/disbursements/")[1].split("/")[0]


@pytest.mark.spec("G-05")
def test_the_closer_sees_the_g05_blockers_in_groups(client):
    sign_in(client, CLOSER)
    page = client.get("/applications/s01-app-1/closing")
    assert page.status_code == 200
    assert "/trace/G-05" in page.text and "terms of Rural home loan" in page.text
    assert "G05_TERMS_MISSING" not in page.text
    assert "<h3>Terms</h3>" in page.text


def test_only_the_closer_opens_the_closing_page(client):
    sign_in(client, OFFICER)
    assert client.get("/applications/s01-app-1/closing").status_code == 403


@pytest.mark.spec("201")
def test_executed_terms_beside_approved_terms_with_differences_marked(client, approved):
    sign_in(client, CLOSER)
    fields = dict(TERMS, rate="5.500")
    saved = client.post(f"{CLOSING}/executed-terms/{REQUEST}", data=fields)
    assert saved.status_code == 303
    page = client.get(CLOSING)
    assert "differ from the approved terms in: Rate." in page.text
    assert 'class="differs"' in page.text


@pytest.mark.spec("203")
def test_one_user_can_not_authorize_and_release_the_same_disbursement(client, approved):
    loan_id = consummate(client)
    authorize(client, loan_id, BOTH)
    did = disbursement_id(client)
    refused = client.post(f"{DISBURSEMENTS}/{did}/release")
    assert refused.status_code == 403
    assert 'role="alert"' in refused.text
    assert "<dt>Status</dt><dd>Authorized</dd>" in client.get(DISBURSEMENTS).text
    sign_in(client, REL)
    assert client.post(f"{DISBURSEMENTS}/{did}/release").status_code == 303


@pytest.mark.spec("G-07")
def test_a_booked_rate_that_differs_shows_the_difference_and_blocks(client, approved):
    loan_id = consummate(client)
    authorize(client, loan_id)
    sign_in(client, REL)
    assert client.post(f"{DISBURSEMENTS}/{disbursement_id(client)}/release").status_code == 303
    fields = {f"term_{name}": value for name, value in TERMS.items()} | CLASSIFICATION
    sign_in(client, "u-closer")  # only the closer books a loan
    wrong = client.post(f"{BOOKING}/{loan_id}", data=dict(fields, term_rate="5.500"))
    assert wrong.status_code == 409
    assert 'class="blockers"' in wrong.text and "G-07" in wrong.text
    assert "differ from the executed terms in: Rate." in wrong.text
    booked = client.post(f"{BOOKING}/{loan_id}", data=fields)
    assert booked.status_code == 303, booked.text
    page = client.get(BOOKING)
    assert f"/loans/{loan_id}/snapshot" in page.text
    snapshot = client.get(f"/applications/{APP}/loans/{loan_id}/snapshot")
    assert snapshot.status_code == 200 and "Origination snapshot" in snapshot.text


def test_the_overview_shows_the_panels_only_where_they_apply(client, approved):
    sign_in(client, OFFICER)
    page = client.get(f"/applications/{APP}")
    assert f"/applications/{APP}/closing" in page.text
    seeded = client.get("/applications/s01-app-1")
    assert "/applications/s01-app-1/closing" not in seeded.text
    assert "/applications/s01-app-1/decision" not in seeded.text
