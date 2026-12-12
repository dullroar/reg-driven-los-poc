"""The credit decision: authority, exceptions, separation of duties, terms (CD-1, CD-2, IC-1, IC-2)."""

import json
import sys
import types
from datetime import date
from decimal import Decimal

import pytest

from los.controls import (
    AUTHORIZE_VS_RELEASE,
    CHANGE_PAYEE_VS_RELEASE,
    DUTY_PAIRS,
    ENTER_FACTS_VS_APPROVE,
    ORDER_VALUATION_VS_DECIDE,
    check_duty_pair,
    record_compensating_control,
    who_entered,
)
from los.errors import ControlError, FactError, WorkflowError
from los.workflow.decision import decisions_without_delegation, record_decision
from los.workflow.events import events_of
from los.workflow.states import status_of
from los.workflow.terms import reconcile, record_terms
from tests.organization_support import assign_office

pytestmark = pytest.mark.spec("CD-1", "CD-2", "IC-1", "IC-2")

APP = "APP1"
REQUEST = "CR1"
PAYMENT = {"payment_amount": "2500.00"}
APPROVED = {REQUEST: PAYMENT}


def _row(rt, table, row_id, **parents):
    names = ["id", *parents, "created_at", "created_by"]
    values = [row_id, *parents.values(), rt.clock.now().isoformat(), "setup"]
    rt.conn.execute(
        f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})",
        values,
    )


def _fact(rt, entity, entity_id, attribute, value, by="setup", source="applicant_stated"):
    rt.store.set(entity, entity_id, attribute, value, source=source, collected_by=by)


def _determine(rt, rule_id, subject_id, outcome, **details):
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, missing_facts,"
        " facts_read, params_read, outcomes_read, rationale, cites, evaluated_at)"
        " VALUES (?, '1', 'x', ?, ?, ?, '[]', '{}', '{}', '{}', '', '[]', ?)",
        (rule_id, subject_id, outcome, json.dumps(details), rt.clock.now().isoformat()),
    )


@pytest.fixture
def drt(rt):
    """A runtime with four users and an application in underwriting with one credit request of 400,000."""
    for user_id, role in [
        ("u-officer", "loan_officer"),
        ("u-uw1", "underwriter"),
        ("u-appr1", "approver"),
        ("u-appr2", "approver"),
    ]:
        rt.conn.execute(
            "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
            (user_id, user_id, json.dumps([role])),
        )
    _row(rt, "party", "P1")
    _row(rt, "application", APP)
    _row(rt, "application_party", "AP1", application_id=APP, party_id="P1")
    _row(rt, "credit_request", REQUEST, application_id=APP)
    _row(rt, "pricing_terms", "PT1", credit_request_id=REQUEST)
    _fact(rt, "credit_request", REQUEST, "requested_amount", Decimal("400000.00"))
    _fact(rt, "credit_request", REQUEST, "maturity_date", date(2037, 3, 1))
    _fact(rt, "credit_request", REQUEST, "first_payment_date", date(2027, 4, 1))
    _fact(rt, "credit_request", REQUEST, "payment_frequency", "monthly")
    _fact(rt, "pricing_terms", "PT1", "note_rate", Decimal("5.250"))
    _fact(rt, "pricing_terms", "PT1", "accrual_basis", "actual_365")
    _fact(rt, "application", APP, "status", "underwriting", source="system_derived")
    # what the decision gate G-03 reads
    _determine(rt, "AR-10", APP, "farmer_rancher_aquatic")
    _determine(rt, "AR-11", APP, "full_time")
    _determine(rt, "AR-12", APP, "in_territory", record_on_file=True)
    _determine(rt, "AR-15", APP, "within_limit")
    _fact(rt, "application_party", "AP1", "role", "applicant")
    _fact(rt, "application_party", "AP1", "liability", "primary")
    _fact(rt, "party", "P1", "identity_verification", {"method": "id", "result": "verified"})
    _fact(rt, "party", "P1", "alert_status", "none")
    assign_office(rt, APP)
    return rt


def _approve(rt, by="u-appr1", rating=5, **kwargs):
    kwargs.setdefault("approved_terms", APPROVED)
    return record_decision(rt, APP, "approve", by=by, risk_rating=rating, **kwargs)


def _income_by(rt, user):
    _row(rt, "financial_statement", "FS1", party_id="P1")
    _row(rt, "income_line", "IL1", financial_statement_id="FS1")
    _fact(rt, "income_line", "IL1", "amount", Decimal("90000.00"), by=user)


# -- IC-1: authority ------------------------------------------------------------------------------


def test_approval_inside_the_authority(drt):
    decision_id = _approve(drt)
    assert status_of(drt, APP) == "approved"
    assert drt.store.get("credit_decision", decision_id, "authority_basis").value == "DEL-AP1"
    assert drt.store.get("credit_decision", decision_id, "decided_by").value == ["u-appr1"]
    assert [e.payload["decision_id"] for e in events_of(drt, APP, "EV-10")] == [decision_id]
    approved = drt.conn.execute("SELECT * FROM term_set WHERE credit_request_id = ?", (REQUEST,)).fetchall()
    assert [(r["stage"], r["amount"], r["rate"]) for r in approved] == [("approved", "400000.00", "5.250")]
    assert drt.store.get("credit_request", REQUEST, "approved_amount").value == Decimal("400000.00")


@pytest.mark.spec("G-03")
def test_a_decision_that_gate_g03_blocks_is_refused_with_the_blocker_text(drt):
    drt.conn.execute("UPDATE determination SET superseded_at = 'x' WHERE rule_id = 'AR-10'")
    with pytest.raises(ControlError, match="G-03 blocks"):
        _approve(drt)
    assert status_of(drt, APP) == "underwriting"
    assert drt.conn.execute("SELECT count(*) FROM credit_decision").fetchone()[0] == 0


def test_over_the_exposure_limit_is_refused(drt):
    with pytest.raises(ControlError):
        _approve(drt, by="u-officer", rating=3)  # the officer limit is 250,000
    assert status_of(drt, APP) == "underwriting"
    assert drt.conn.execute("SELECT count(*) FROM credit_decision").fetchone()[0] == 0


def test_weak_risk_rating_needs_a_higher_delegation(drt):
    with pytest.raises(ControlError):
        _approve(drt, by="u-appr1", rating=12)  # the weakest rating of this approver is 10
    assert _approve(drt, by="u-appr2", rating=12)


def test_unknown_user_has_no_authority(drt):
    with pytest.raises(ControlError):
        _approve(drt, by="u-nobody")


def test_decisions_without_delegation_is_empty_then_finds_a_lost_limit(drt):
    _approve(drt)
    assert decisions_without_delegation(drt) == []
    drt.conn.execute("UPDATE delegation SET max_exposure = '1.00' WHERE delegation_id = 'DEL-AP1'")
    assert len(decisions_without_delegation(drt)) == 1


@pytest.mark.spec("IC-1")
def test_delegation_audit_uses_the_decision_date(drt):
    decision_id = _approve(drt)
    drt.conn.execute("UPDATE delegation SET effective_from = '2027-03-02' WHERE delegation_id = 'DEL-AP1'")
    assert decisions_without_delegation(drt) == [decision_id]


@pytest.mark.spec("IC-1", "063")
def test_delegation_must_cover_counteroffer_amount(drt):
    with pytest.raises(ControlError, match="no delegated authority"):
        record_decision(
            drt,
            APP,
            "counteroffer",
            by="u-appr1",
            risk_rating=5,
            adverse_reasons=["collateral_value"],
            counteroffer_terms={REQUEST: {"amount": "4000000.00", "payment_amount": "21000.00"}},
            counteroffer_expires_at=date(2027, 4, 1),
        )
    assert events_of(drt, APP, "EV-10") == []


def test_a_decision_with_no_authority_basis_is_listed(drt):
    _row(drt, "credit_decision", "D-LOOSE", application_id=APP)
    assert decisions_without_delegation(drt) == ["D-LOOSE"]


# -- CD-1: standards and exceptions ---------------------------------------------------------------

UNMET = [{"standard": "dscr", "measured": "1.05", "threshold": "1.25", "met": False}]
EXCEPTION = [{"standard": "dscr", "compensating_factors": "Large equity in the land", "approved_by": "u-appr1"}]


def test_unmet_standard_with_no_exception_is_refused(drt):
    with pytest.raises(ControlError):
        _approve(drt, standards=UNMET)
    assert status_of(drt, APP) == "underwriting"


def test_unmet_standard_with_an_exception_is_recorded(drt):
    decision_id = _approve(drt, standards=UNMET, exceptions=EXCEPTION)
    assert drt.store.get("credit_decision", decision_id, "exceptions").value[0]["standard"] == "dscr"


def test_exception_with_no_compensating_factors_is_refused(drt):
    weak = [{"standard": "dscr", "compensating_factors": " ", "approved_by": "u-appr1"}]
    with pytest.raises(ControlError):
        _approve(drt, standards=UNMET, exceptions=weak)


def test_exception_needs_an_approver_with_exception_authority(drt):
    by_officer = [{"standard": "dscr", "compensating_factors": "Equity", "approved_by": "u-officer"}]
    with pytest.raises(ControlError):
        _approve(drt, standards=UNMET, exceptions=by_officer)


def test_decider_without_exception_authority_is_refused(drt):
    drt.conn.execute("UPDATE delegation SET can_approve_exceptions = 0 WHERE delegation_id = 'DEL-AP2'")
    with pytest.raises(ControlError):
        _approve(drt, by="u-appr2", standards=UNMET, exceptions=EXCEPTION)


OFFER_TERMS = {REQUEST: {"amount": "300000.00", "payment_amount": "1900.00"}}
OFFERS = [
    ("approve", {"approved_terms": APPROVED}),
    (
        "approve_reduced",
        {
            "adverse_reasons": ["collateral_value"],
            "counteroffer_terms": OFFER_TERMS,
            "counteroffer_expires_at": date(2027, 4, 1),
        },
    ),
    ("approve_reduced", {"counteroffer_terms": OFFER_TERMS, "applicant_requested_lower_amount": True}),
    (
        "counteroffer",
        {
            "adverse_reasons": ["collateral_value"],
            "counteroffer_terms": OFFER_TERMS,
            "counteroffer_expires_at": date(2027, 4, 1),
        },
    ),
]


def _deny(rt, by="u-appr1", rating=5, **kwargs):
    kwargs.setdefault("adverse_reasons", ["repayment_capacity"])
    return record_decision(rt, APP, "deny", by=by, risk_rating=rating, **kwargs)


@pytest.mark.parametrize(("decision", "details"), OFFERS)
def test_each_offer_of_credit_with_an_unmet_standard_and_no_exception_is_refused(drt, decision, details):
    with pytest.raises(ControlError) as refused:
        record_decision(drt, APP, decision, by="u-appr1", risk_rating=5, standards=UNMET, **details)
    assert "CD-1" in refused.value.spec_ids
    assert status_of(drt, APP) == "underwriting"
    assert drt.conn.execute("SELECT count(*) FROM credit_decision").fetchone()[0] == 0


@pytest.mark.spec("G-03", "CD-1")
def test_a_denial_with_an_unmet_standard_needs_no_exception(drt):
    drt.conn.execute("UPDATE delegation SET can_approve_exceptions = 0")
    decision_id = _deny(drt, standards=UNMET)
    assert status_of(drt, APP) == "denied"
    assert drt.store.get("credit_decision", decision_id, "underwriting_standard_results").value == UNMET
    assert drt.store.get("credit_decision", decision_id, "exceptions") is None


@pytest.mark.spec("G-03", "022")
def test_a_denial_with_an_unmet_standard_still_needs_a_reason(drt):
    with pytest.raises(ControlError) as refused:
        _deny(drt, standards=UNMET, adverse_reasons=[])
    assert "022" in refused.value.spec_ids
    assert status_of(drt, APP) == "underwriting"


@pytest.mark.spec("G-03", "IC-1")
def test_a_denial_with_an_unmet_standard_still_needs_authority(drt):
    with pytest.raises(ControlError) as refused:
        _deny(drt, by="u-officer", standards=UNMET)  # the officer limit is 250,000
    assert "IC-1" in refused.value.spec_ids
    assert status_of(drt, APP) == "underwriting"


@pytest.mark.spec("G-03", "IC-2")
def test_a_denial_with_an_unmet_standard_still_needs_separate_duties(drt):
    _income_by(drt, "u-appr1")
    with pytest.raises(ControlError) as refused:
        _deny(drt, standards=UNMET)
    assert "IC-2" in refused.value.spec_ids
    assert status_of(drt, APP) == "underwriting"


def test_a_denial_does_not_record_an_exception_of_an_approver_with_no_authority(drt):
    by_officer = [{"standard": "dscr", "compensating_factors": "Equity", "approved_by": "u-officer"}]
    with pytest.raises(ControlError):
        _deny(drt, standards=UNMET, exceptions=by_officer)
    assert status_of(drt, APP) == "underwriting"


def test_a_denial_still_checks_the_form_of_the_standard_results(drt):
    with pytest.raises(FactError):
        _deny(drt, standards=[{"standard": "dscr", "met": "no"}])


# -- IC-2: separation of duties -------------------------------------------------------------------


def test_decider_entered_the_income_is_refused_then_allowed_with_a_compensating_control(drt):
    _income_by(drt, "u-appr1")
    with pytest.raises(ControlError):
        _approve(drt)
    record_compensating_control(
        drt,
        APP,
        ENTER_FACTS_VS_APPROVE,
        reason="Small office. A second review was done.",
        approved_by="u-appr2",
        first_users={"u-appr1"},
        second_user="u-appr1",
    )
    assert _approve(drt)
    assert status_of(drt, APP) == "approved"


def test_decider_ordered_the_valuation_is_refused(drt):
    _row(drt, "collateral", "COL1")
    _fact(drt, "collateral", "COL1", "collateral_type", "equipment", by="setup")
    _row(drt, "collateral_link", "CL1", credit_request_id=REQUEST, collateral_id="COL1")
    _determine(drt, "AR-13", "CL1", "not_real_estate")  # G-03 reads one AR-13 outcome for each link
    _row(drt, "valuation", "V1", collateral_id="COL1")
    _fact(drt, "valuation", "V1", "value", Decimal("500000.00"), by="u-appr1")
    with pytest.raises(ControlError):
        _approve(drt)
    assert _approve(drt, by="u-appr2")


def test_compensating_control_approver_must_be_a_third_user(drt):
    for approver in ("u-appr1", "u-officer"):
        with pytest.raises(ControlError):
            record_compensating_control(
                drt,
                APP,
                ENTER_FACTS_VS_APPROVE,
                reason="Reason",
                approved_by=approver,
                first_users={"u-officer"},
                second_user="u-appr1",
            )
    with pytest.raises(ControlError):
        record_compensating_control(
            drt,
            APP,
            ENTER_FACTS_VS_APPROVE,
            reason="",
            approved_by="u-appr2",
            first_users={"u-officer"},
            second_user="u-appr1",
        )


@pytest.mark.parametrize("pair", DUTY_PAIRS)
def test_each_duty_pair_is_blocked_for_one_user_until_a_compensating_control_exists(drt, pair):
    check_duty_pair(drt, APP, pair, {"u-officer"}, "u-appr1")
    with pytest.raises(ControlError):
        check_duty_pair(drt, APP, pair, {"u-appr1"}, "u-appr1")
    record_compensating_control(
        drt, APP, pair, reason="Reason", approved_by="u-appr2", first_users={"u-appr1"}, second_user="u-appr1"
    )
    check_duty_pair(drt, APP, pair, {"u-appr1"}, "u-appr1")


def test_the_four_pairs_are_the_ones_of_the_specification():
    assert set(DUTY_PAIRS) == {
        ENTER_FACTS_VS_APPROVE,
        ORDER_VALUATION_VS_DECIDE,
        AUTHORIZE_VS_RELEASE,
        CHANGE_PAYEE_VS_RELEASE,
    }


def test_unknown_duty_pair_is_refused(drt):
    with pytest.raises(ControlError):
        check_duty_pair(drt, APP, "other", set(), "u-appr1")


def test_who_entered_reads_collected_by_and_changed_by(drt):
    _income_by(drt, "u-uw1")
    drt.store.set(
        "income_line",
        "IL1",
        "amount",
        Decimal("95000.00"),
        source="document",
        collected_by="u-officer",
        change_reason="x",
    )
    assert who_entered(drt, "income_line", ["IL1"]) == {"u-uw1", "u-officer"}
    assert who_entered(drt, "income_line", ["IL1"], attributes=["recurring"]) == set()
    assert who_entered(drt, "income_line", []) == set()


def test_compensating_control_rows_are_never_changed(drt):
    record_compensating_control(
        drt,
        APP,
        AUTHORIZE_VS_RELEASE,
        reason="Reason",
        approved_by="u-appr2",
        first_users={"u-appr1"},
        second_user="u-appr1",
    )
    with pytest.raises(Exception, match="never"):
        drt.conn.execute("UPDATE compensating_control SET reason = 'other'")
    with pytest.raises(Exception, match="never"):
        drt.conn.execute("DELETE FROM compensating_control")


# -- reasons, counteroffers and the state ---------------------------------------------------------


def test_denial_needs_a_reason(drt):
    with pytest.raises(ControlError):
        record_decision(drt, APP, "deny", by="u-appr1", risk_rating=5)
    with pytest.raises(FactError):
        record_decision(drt, APP, "deny", by="u-appr1", risk_rating=5, adverse_reasons=["not_a_code"])
    assert status_of(drt, APP) == "underwriting"


def test_denial_with_ranked_reasons(drt):
    decision_id = record_decision(
        drt, APP, "deny", by="u-appr1", risk_rating=9, adverse_reasons=["repayment_capacity", "credit_history"]
    )
    assert status_of(drt, APP) == "denied"
    reasons = drt.store.get("credit_decision", decision_id, "adverse_reasons").value
    assert [(r["rank"], r["code"]) for r in reasons] == [(1, "repayment_capacity"), (2, "credit_history")]
    assert drt.conn.execute("SELECT count(*) FROM term_set").fetchone()[0] == 0


def test_reduced_approval_goes_to_counter_offered(drt):
    offer = {REQUEST: {"amount": "300000.00", "payment_amount": "1900.00"}}
    decision_id = record_decision(
        drt,
        APP,
        "approve_reduced",
        by="u-appr1",
        risk_rating=5,
        adverse_reasons=["collateral_value"],
        counteroffer_terms=offer,
        counteroffer_expires_at=date(2027, 4, 1),
    )
    assert status_of(drt, APP) == "counter_offered"
    assert drt.store.get("credit_decision", decision_id, "counteroffer_expires_at").value == date(2027, 4, 1)
    assert drt.store.get("credit_decision", decision_id, "counteroffer_terms").value[REQUEST]["amount"] == "300000.00"
    assert drt.conn.execute("SELECT count(*) FROM term_set").fetchone()[0] == 0


def test_reduced_approval_that_the_applicant_asked_for_is_approved(drt):
    offer = {REQUEST: {"amount": "300000.00", "payment_amount": "1900.00"}}
    record_decision(
        drt,
        APP,
        "approve_reduced",
        by="u-appr1",
        risk_rating=5,
        counteroffer_terms=offer,
        applicant_requested_lower_amount=True,
    )
    assert status_of(drt, APP) == "approved"
    assert drt.conn.execute("SELECT amount FROM term_set").fetchone()[0] == "300000.00"


def test_counteroffer_needs_terms_and_an_expiry(drt):
    with pytest.raises(FactError):
        record_decision(drt, APP, "counteroffer", by="u-appr1", risk_rating=5, adverse_reasons=["collateral_value"])


def test_approval_needs_all_term_fields(drt):
    with pytest.raises(FactError):
        _approve(drt, approved_terms=None)  # the facts give no payment amount
    assert status_of(drt, APP) == "underwriting"


def test_decision_from_a_wrong_state_is_refused(drt):
    drt.store.set(
        "application", APP, "status", "approved", source="system_derived", collected_by="setup", change_reason="test"
    )
    with pytest.raises(WorkflowError):
        _approve(drt)


def test_gate_g03_blocks_when_it_is_registered(drt, monkeypatch):
    blocker = types.SimpleNamespace(code="X", text="Identity is not verified.", spec_id="G-03")
    module = types.ModuleType("los.workflow.gates")
    module.GATES = {
        "G-03": lambda rt, application_id, **context: types.SimpleNamespace(passed=False, blockers=[blocker])
    }
    monkeypatch.setitem(sys.modules, "los.workflow.gates", module)
    with pytest.raises(ControlError, match="Identity is not verified"):
        _approve(drt)
    assert status_of(drt, APP) == "underwriting"


def test_exposure_uses_the_larger_borrower_total_of_ar15(drt):
    drt.conn.execute("UPDATE determination SET superseded_at = 'x' WHERE rule_id = 'AR-15'")
    _determine(drt, "AR-15", APP, "within_limit", borrower_total="5000000.00")
    with pytest.raises(ControlError):
        _approve(drt, by="u-appr1")  # the limit of this approver is 3,000,000
    assert _approve(drt, by="u-appr2")


# -- terms ----------------------------------------------------------------------------------------

TERMS = {
    "amount": "400000.00",
    "rate": "5.250",
    "maturity_date": date(2037, 3, 1),
    "first_payment_date": date(2027, 4, 1),
    "accrual_basis": "actual_365",
    "payment_frequency": "monthly",
    "payment_amount": "2500.00",
}


def test_reconcile_finds_no_difference_for_equal_terms(drt):
    record_terms(drt, REQUEST, "approved", TERMS, by="u-appr1")
    record_terms(drt, REQUEST, "executed", {**TERMS, "rate": "5.2500"}, by="u-closer")
    assert reconcile(drt, REQUEST, "approved", "executed") == []


def test_reconcile_treats_one_basis_point_as_a_difference(drt):
    record_terms(drt, REQUEST, "approved", TERMS, by="u-appr1")
    record_terms(drt, REQUEST, "booked", {**TERMS, "rate": "5.260", "payment_amount": "2500.01"}, by="u-closer")
    found = reconcile(drt, REQUEST, "approved", "booked")
    assert [(d.field, d.value_a, d.value_b) for d in found] == [
        ("rate", Decimal("5.250"), Decimal("5.260")),
        ("payment_amount", Decimal("2500.00"), Decimal("2500.01")),
    ]


def test_reconcile_needs_both_stages_and_terms_are_append_only(drt):
    record_terms(drt, REQUEST, "approved", TERMS, by="u-appr1")
    with pytest.raises(WorkflowError):
        reconcile(drt, REQUEST, "approved", "executed")
    with pytest.raises(Exception, match="never"):
        drt.conn.execute("UPDATE term_set SET rate = '1.000'")
    with pytest.raises(Exception, match="never"):
        drt.conn.execute("DELETE FROM term_set")


def test_record_terms_refuses_bad_input(drt):
    with pytest.raises(WorkflowError):
        record_terms(drt, REQUEST, "closed", TERMS, by="x")
    with pytest.raises(FactError):
        record_terms(drt, REQUEST, "approved", {k: v for k, v in TERMS.items() if k != "rate"}, by="x")
    with pytest.raises(FactError):
        record_terms(drt, "NOPE", "approved", TERMS, by="x")
