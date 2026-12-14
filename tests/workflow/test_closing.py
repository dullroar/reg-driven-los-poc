"""Closing, disbursement and booking, with the origination snapshot (G-05 to G-07, IC-3, 201, 202, 203)."""

import json
import sqlite3
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

import los.calc.apor  # noqa: F401 (registers the APOR table loader)
from los.errors import ControlError, FactError, WorkflowError
from los.services.decision import accept_commitment
from los.workflow.closing import (
    authorize_disbursement,
    book,
    change_payee,
    consummate,
    record_executed_terms,
    release_disbursement,
    write_snapshot,
)
from los.workflow.events import events_of, record_event
from los.workflow.states import status_of
from los.workflow.terms import record_terms

APP = "APP1"
REQUEST = "CR1"
LINK = "CL1"
COLLATERAL = "COL1"
DAY = date(2027, 3, 1)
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
        "UPDATE determination SET superseded_at = 'x' WHERE rule_id = ? AND subject_id = ?", (rule_id, subject_id)
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, missing_facts,"
        " facts_read, params_read, outcomes_read, rationale, cites, evaluated_at)"
        " VALUES (?, '1', 'x', ?, ?, ?, '[]', '{}', '{}', '{}', '', '[]', ?)",
        (rule_id, subject_id, outcome, json.dumps(details), rt.clock.now().isoformat()),
    )


@pytest.fixture
def crt(rt):
    """A runtime with an approved application: one request, one collateral without a structure, equal terms."""
    for user_id, role in [("u-closer", "closer"), ("u-auth", "funding_authorizer"), ("u-rel", "funding_releaser")]:
        rt.conn.execute(
            "INSERT INTO app_user (user_id, display_name, roles) VALUES (?, ?, ?)",
            (user_id, user_id, json.dumps([role])),
        )
    _row(rt, "party", "P1")
    _row(rt, "application", APP)
    _row(rt, "application_party", "AP1", application_id=APP, party_id="P1")
    _row(rt, "credit_request", REQUEST, application_id=APP)
    _row(rt, "collateral", COLLATERAL)
    _row(rt, "collateral_link", LINK, credit_request_id=REQUEST, collateral_id=COLLATERAL)
    _fact(rt, "application_party", "AP1", "role", "applicant")
    _fact(rt, "party", "P1", "entity_type", "sole_proprietorship")
    _fact(rt, "collateral", COLLATERAL, "has_structure", "N")
    _fact(rt, "collateral_link", LINK, "lien_position_confirmed", True)
    _fact(rt, "application", APP, "status", "approved", source="system_derived")
    _determine(rt, "AR-04", REQUEST, "not_covered")
    from tests.workflow.test_gates_g05_g07 import _real_non_hpml

    _real_non_hpml(rt)
    _determine(rt, "AR-07", REQUEST, "not_required", appraisal_copies_required=False)
    _determine(rt, "AR-09", REQUEST, "not_required")
    _determine(rt, "AR-12", APP, "in_territory")
    _determine(rt, "AR-16", LINK, "no_structure")
    _determine(rt, "AR-18", REQUEST, "not_applicable", reason="no_consumer_report_used_in_pricing")
    _determine(rt, "AR-19", REQUEST, "not_hvcre", exclusion="small_loan")
    _determine(rt, "AR-14", REQUEST, "ybs", scope_status="included", young=True, beginning=False, small=True)
    record_event(rt, APP, "determinations_changed", by="setup")
    record_event(rt, APP, "notice_sent:N-05", by="setup")  # DL-25 (the institution offers differential rates)
    record_event(rt, APP, "EV-01", by="setup")
    record_event(rt, APP, "lending_limit_checked", by="setup")
    record_terms(rt, REQUEST, "approved", TERMS, by="u-appr")
    record_executed_terms(rt, REQUEST, TERMS, by="u-closer")
    return rt


def _loan(rt):
    accept_commitment(rt, APP, by="u-closer")
    return consummate(rt, APP, by="u-closer", consummation_date=DAY)[0]


def _disbursement(rt, loan_id, **kwargs):
    kwargs.setdefault("payee_verification", "call-back to the payee")
    return authorize_disbursement(rt, loan_id, "400000.00", "Ada Farm LLC", by="u-auth", **kwargs)


def _funded(rt):
    loan_id = _loan(rt)
    release_disbursement(rt, _disbursement(rt, loan_id), by="u-rel")
    return loan_id


# -- consummation ---------------------------------------------------------------------------------


@pytest.mark.spec("WF-1", "G-05")
def test_consummation_requires_acceptance_of_the_commitment(crt):
    with pytest.raises(WorkflowError, match="closing_prep"):
        consummate(crt, APP, by="u-closer", consummation_date=DAY)
    assert events_of(crt, APP, "EV-16") == []
    assert status_of(crt, APP) == "approved"


@pytest.mark.spec("EV-16")
def test_consummation_cannot_record_a_future_event(crt):
    accept_commitment(crt, APP, by="u-closer")
    with pytest.raises(WorkflowError, match="future"):
        consummate(crt, APP, by="u-closer", consummation_date=crt.clock.today() + timedelta(days=1))
    assert events_of(crt, APP, "EV-16") == []


@pytest.mark.spec("G-05", "201")
def test_consummation_creates_the_loans_and_writes_ev16(crt):
    loan_id = _loan(crt)
    assert status_of(crt, APP) == "consummated"
    assert [e.payload["consummation_date"] for e in events_of(crt, APP, "EV-16")] == ["2027-03-01"]
    assert crt.conn.execute("SELECT credit_request_id FROM loan").fetchall()[0][0] == REQUEST
    assert crt.store.get("loan", loan_id, "consummated_at") is not None


@pytest.mark.spec("G-05", "201")
def test_a_blocked_consummation_writes_nothing(crt):
    accept_commitment(crt, APP, by="u-closer")
    record_terms(crt, REQUEST, "executed", {**TERMS, "rate": "5.260"}, by="u-closer")
    with pytest.raises(ControlError, match="G05_TERMS_DIFFER"):
        consummate(crt, APP, by="u-closer", consummation_date=DAY)
    assert status_of(crt, APP) == "closing_prep"
    assert events_of(crt, APP, "EV-16") == []
    assert crt.conn.execute("SELECT count(*) FROM loan").fetchone()[0] == 0


@pytest.mark.spec("G-05")
def test_consummation_needs_an_approved_application(crt):
    _fact(crt, "application", APP, "status", "underwriting", source="system_derived")
    with pytest.raises(WorkflowError):
        consummate(crt, APP, by="u-closer", consummation_date=DAY)


@pytest.mark.spec("G-05", "AR-16")
def test_a_designated_flood_loan_waits_for_the_policy_and_the_notice_receipt(crt):
    accept_commitment(crt, APP, by="u-closer")
    _row(crt, "structure", "FLOOD-B1", collateral_id=COLLATERAL)
    _determine(
        crt,
        "AR-16",
        LINK,
        "designated_loan",
        notice_required=True,
        escrow_required=False,
        escrow_notice_required=False,
        escrow_notice_conditional=False,
        required_coverage="250000.00",
        buildings=[
            {
                "building_id": "FLOOD-B1",
                "structure_id": "FLOOD-B1",
                "collateral_id": COLLATERAL,
                "status": "designated_loan",
                "cap": "250000.00",
            }
        ],
    )
    record_event(crt, APP, "determinations_changed", by="setup")
    with pytest.raises(ControlError) as blocked:
        consummate(crt, APP, by="u-closer", consummation_date=DAY)
    for code in ("DL-26_NOT_MET", "DL-27_NOT_MET", "DL-28_NOT_MET"):
        assert code in blocked.value.message
    for event_type in (
        "flood_determination_completed",
        "flood_insurance_in_force",
        "notice_received:N-06",
        "notice_sent:N-05",
    ):
        record_event(crt, APP, event_type, by="setup")
    _row(crt, "insurance_policy", "FLOOD", collateral_id=COLLATERAL)
    _fact(crt, "insurance_policy", "FLOOD", "building_coverage", Decimal("150000.00"))
    _fact(crt, "insurance_policy", "FLOOD", "effective_date", DAY)
    _fact(crt, "insurance_policy", "FLOOD", "expiry_date", date(2028, 3, 1))
    # The event meets DL-28. The policy is short, so G-05 and the consummation still stop (SYS-D02).
    with pytest.raises(ControlError, match="G05_FLOOD_COVERAGE_SHORT"):
        consummate(crt, APP, by="u-closer", consummation_date=DAY)
    assert events_of(crt, APP, "EV-16") == []
    _fact(crt, "insurance_policy", "FLOOD", "building_coverage", Decimal("250000.00"))
    assert consummate(crt, APP, by="u-closer", consummation_date=DAY)


# -- disbursement ---------------------------------------------------------------------------------


@pytest.mark.spec("G-06", "203")
def test_release_writes_ev17_and_funds_the_application(crt):
    loan_id = _loan(crt)
    disbursement_id = _disbursement(crt, loan_id)
    release_disbursement(crt, disbursement_id, by="u-rel")
    assert status_of(crt, APP) == "funded"
    assert [e.payload["disbursement_id"] for e in events_of(crt, APP, "EV-17")] == [disbursement_id]
    assert crt.store.get("disbursement", disbursement_id, "released_by").value == "u-rel"
    with pytest.raises(WorkflowError):
        release_disbursement(crt, disbursement_id, by="u-rel")


@pytest.mark.spec("G-06", "203")
def test_the_authorizer_can_not_release(crt):
    disbursement_id = _disbursement(crt, _loan(crt))
    with pytest.raises(ControlError, match="G06_AUTHORIZER_IS_RELEASER"):
        release_disbursement(crt, disbursement_id, by="u-auth")
    assert status_of(crt, APP) == "consummated"
    assert events_of(crt, APP, "EV-17") == []
    assert crt.store.get("disbursement", disbursement_id, "released_by") is None


@pytest.mark.spec("G-06", "203")
def test_the_user_who_changed_the_payee_can_not_release(crt):
    disbursement_id = _disbursement(crt, _loan(crt))
    change_payee(
        crt, disbursement_id, "Ada Farm Supply", by="u-rel", payee_verification="invoice check", reason="new invoice"
    )
    with pytest.raises(ControlError, match="G06_PAYEE_CHANGER_IS_RELEASER"):
        release_disbursement(crt, disbursement_id, by="u-rel")


@pytest.mark.spec("G-06")
def test_an_unverified_payee_blocks_the_release(crt):
    disbursement_id = _disbursement(crt, _loan(crt), payee_verification=None)
    with pytest.raises(ControlError, match="G06_PAYEE_NOT_VERIFIED"):
        release_disbursement(crt, disbursement_id, by="u-rel")


@pytest.mark.spec("G-06")
def test_a_released_payee_can_not_change(crt):
    loan_id = _loan(crt)
    disbursement_id = _disbursement(crt, loan_id)
    release_disbursement(crt, disbursement_id, by="u-rel")
    with pytest.raises(WorkflowError):
        change_payee(crt, disbursement_id, "Other", by="u-auth", payee_verification="x", reason="x")


@pytest.mark.spec("203")
def test_an_authorization_needs_a_payee_and_an_amount_above_zero(crt):
    loan_id = _loan(crt)
    with pytest.raises(FactError):
        authorize_disbursement(crt, loan_id, "0.00", "Ada", by="u-auth")
    with pytest.raises(FactError):
        authorize_disbursement(crt, loan_id, "10.00", " ", by="u-auth")


# -- booking, IC-3 and the snapshot ---------------------------------------------------------------


@pytest.mark.spec("G-07", "202", "IC-3")
def test_booking_with_equal_terms_writes_the_snapshot_and_ev18(crt):
    loan_id = _funded(crt)
    book(crt, loan_id, TERMS, CLASSIFICATION, by="u-closer")
    assert status_of(crt, APP) == "booked"
    assert [e.payload["loan_id"] for e in events_of(crt, APP, "EV-18")] == [loan_id]
    assert crt.store.get("loan", loan_id, "risk_weight").value == Decimal("100")
    assert crt.store.get("loan", loan_id, "ybs_young").value is True
    assert crt.store.get("loan", loan_id, "ybs_beginning").value is False
    content = json.loads(
        crt.conn.execute("SELECT content FROM origination_snapshot WHERE loan_id = ?", (loan_id,)).fetchone()[0]
    )
    assert content["terms"][REQUEST]["booked"]["rate"] == "5.250"
    assert content["terms"][REQUEST]["approved"]["amount"] == "400000.00"
    assert {"AR-14", "AR-16", "AR-19"} <= {d["rule_id"] for d in content["determinations"]}
    assert crt.store.get("application", APP, "action_taken").value == "originated"


def test_ybs_uses_actual_loan_day_and_frozen_booking_snapshot(crt):
    from los.reports.ybs import ybs_report
    from los.rules import determinations
    from los.rules.engine import install_listener, run_rules

    _fact(crt, "application_party", "AP1", "liability", "primary")
    _fact(crt, "application_party", "AP1", "signs_note", True)
    _fact(crt, "party", "P1", "party_kind", "individual")
    _fact(crt, "party", "P1", "owns_agricultural_land", "Y")
    _fact(crt, "party", "P1", "produces_agricultural_products", "N")
    _fact(crt, "party", "P1", "date_of_birth", date(1991, 3, 1))
    _fact(crt, "party", "P1", "year_began_farming", 1990)
    _row(crt, "financial_statement", "FS1", party_id="P1")
    _fact(crt, "financial_statement", "FS1", "statement_type", "income_statement")
    _fact(crt, "financial_statement", "FS1", "gross_cash_farm_income", Decimal("500000"), source="system_derived")
    _fact(crt, "credit_request", REQUEST, "fca_lending_authority", "producer")
    _fact(crt, "credit_request", REQUEST, "expected_closing_date", date(2027, 2, 28))
    _fact(
        crt,
        "credit_request",
        REQUEST,
        "ybs_reporting_basis",
        {
            "filing_year": 2027,
            "lending_title": "title_i",
            "loan_type": "real_estate_mortgage",
            "record_type": "loan",
            "filing_treatment": "included",
            "supporting_document": "DEMO-YBS",
        },
    )
    run_rules(crt, APP)
    planned = determinations.current(crt.conn, "AR-14", REQUEST)
    assert planned.details["young"] is True
    # Restore the fixture's unrelated determinations after the real rule run.
    crt.conn.execute(
        "UPDATE determination SET superseded_at = 'x' WHERE outcome = 'indeterminate' "
        "AND rule_id <> 'AR-14' AND superseded_at IS NULL"
    )
    for rule, subject, outcome, details in (
        ("AR-04", REQUEST, "not_covered", {}),
        ("AR-07", REQUEST, "not_required", {"appraisal_copies_required": False}),
        ("AR-09", REQUEST, "not_required", {}),
        ("AR-12", APP, "in_territory", {}),
        ("AR-16", LINK, "no_structure", {}),
        ("AR-18", REQUEST, "not_applicable", {"reason": "no_consumer_report_used_in_pricing"}),
        ("AR-19", REQUEST, "not_hvcre", {"exclusion": "small_loan"}),
    ):
        _determine(crt, rule, subject, outcome, **details)
    from tests.workflow.test_gates_g05_g07 import _real_non_hpml

    _real_non_hpml(crt)
    install_listener(crt)  # `open_runtime` installs this production listener at startup.
    loan_id = _loan(crt)
    actual = determinations.current(crt.conn, "AR-14", REQUEST)
    assert actual.details["transaction_date"] == "2027-03-01"
    assert actual.details["young"] is False
    _determine(crt, "AR-16", LINK, "no_structure")
    _determine(crt, "AR-19", REQUEST, "not_hvcre", exclusion="small_loan")
    release_disbursement(crt, _disbursement(crt, loan_id), by="u-rel")
    # Recreate an unbooked legacy file with its previously persisted planned-date result.
    crt.conn.execute(
        "UPDATE determination SET superseded_at = 'x' WHERE rule_id='AR-14' AND subject_id=? AND superseded_at IS NULL",
        (REQUEST,),
    )
    crt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, "
        "missing_facts, facts_read, params_read, outcomes_read, rationale, cites, evaluated_at) "
        "SELECT rule_id, '3', subject_entity, subject_id, outcome, details, missing_facts, facts_read, "
        "params_read, outcomes_read, rationale, cites, evaluated_at FROM determination WHERE determination_id=?",
        (planned.determination_id,),
    )
    assert determinations.current(crt.conn, "AR-14", REQUEST).details["young"] is True
    with pytest.raises(ControlError):
        book(crt, loan_id, {**TERMS, "rate": "5.260"}, CLASSIFICATION, by="u-closer")
    assert determinations.current(crt.conn, "AR-14", REQUEST).details["young"] is True
    assert crt.conn.execute("SELECT 1 FROM origination_snapshot WHERE loan_id = ?", (loan_id,)).fetchone() is None
    book(crt, loan_id, TERMS, CLASSIFICATION, by="u-closer")
    assert determinations.current(crt.conn, "AR-14", REQUEST).details["young"] is False
    before = ybs_report(crt, date(2027, 1, 1), date(2027, 12, 31))
    assert before["no_flag"]["count"] == 1
    _fact(crt, "party", "P1", "date_of_birth", date(2000, 1, 1))
    assert ybs_report(crt, date(2027, 1, 1), date(2027, 12, 31)) == before


@pytest.mark.spec("G-07", "103", "IC-5")
def test_the_snapshot_has_the_booked_term_set_that_the_reports_read(crt):
    from los.reports.ybs import snapshot_amount

    loan_id = _funded(crt)
    book(crt, loan_id, TERMS, CLASSIFICATION, by="u-closer")
    content = json.loads(
        crt.conn.execute("SELECT content FROM origination_snapshot WHERE loan_id = ?", (loan_id,)).fetchone()[0]
    )
    assert content["term_sets"]["booked"]["rate"] == "5.250"
    assert snapshot_amount(content) == Decimal("400000.00")


@pytest.mark.spec("G-07", "202", "IC-3")
def test_a_booked_rate_that_differs_by_one_basis_point_blocks_booking(crt):
    loan_id = _funded(crt)
    with pytest.raises(ControlError, match="G07_TERMS_DIFFER"):
        book(crt, loan_id, {**TERMS, "rate": "5.260"}, CLASSIFICATION, by="u-closer")
    assert status_of(crt, APP) == "funded"
    assert events_of(crt, APP, "EV-18") == []
    assert crt.conn.execute("SELECT count(*) FROM origination_snapshot").fetchone()[0] == 0
    assert crt.conn.execute("SELECT count(*) FROM term_set WHERE stage = 'booked'").fetchone()[0] == 0
    book(crt, loan_id, TERMS, CLASSIFICATION, by="u-closer")
    assert status_of(crt, APP) == "booked"


@pytest.mark.spec("G-07", "IC-3")
def test_booking_rechecks_approved_terms_if_executed_terms_change(crt):
    loan_id = _funded(crt)
    changed = {**TERMS, "rate": "5.260"}
    record_executed_terms(crt, REQUEST, changed, by="u-closer")
    with pytest.raises(ControlError, match="G07_TERMS_DIFFER"):
        book(crt, loan_id, changed, CLASSIFICATION, by="u-closer")
    assert events_of(crt, APP, "EV-18") == []


@pytest.mark.spec("103", "197")
def test_snapshot_identifies_original_fact_and_determination_versions(crt):
    loan_id = _funded(crt)
    fact = crt.store.get("collateral", COLLATERAL, "has_structure")
    book(crt, loan_id, TERMS, CLASSIFICATION, by="u-closer")
    _fact(crt, "collateral", COLLATERAL, "has_structure", "Y")
    content = json.loads(crt.conn.execute("SELECT content FROM origination_snapshot").fetchone()[0])
    assert content["fact_versions"]["collateral"][COLLATERAL]["has_structure"] == fact.fact_id
    ybs = next(item for item in content["determinations"] if item["rule_id"] == "AR-14")
    assert (
        crt.conn.execute(
            "SELECT rule_id FROM determination WHERE determination_id = ?", (ybs["determination_id"],)
        ).fetchone()[0]
        == "AR-14"
    )


@pytest.mark.spec("G-07", "AR-14")
def test_a_loan_with_ar14_not_applicable_books_with_no_ybs_flags(crt):
    _determine(crt, "AR-14", REQUEST, "not_applicable", scope_status="excluded")
    loan_id = _funded(crt)
    book(crt, loan_id, TERMS, CLASSIFICATION, by="u-closer")
    assert status_of(crt, APP) == "booked"
    for flag in ("ybs_young", "ybs_beginning", "ybs_small"):
        assert crt.store.get("loan", loan_id, flag) is None
    content = json.loads(crt.conn.execute("SELECT content FROM origination_snapshot").fetchone()[0])
    ybs = next(item for item in content["determinations"] if item["rule_id"] == "AR-14")
    assert ybs["effective_outcome"] == "not_applicable"


@pytest.mark.spec("G-07", "AR-14", "DT-1")
@pytest.mark.parametrize("outcome", ["indeterminate", None])
def test_an_undecided_or_absent_ar14_blocks_booking(crt, outcome):
    loan_id = _funded(crt)
    if outcome is None:
        crt.conn.execute("UPDATE determination SET superseded_at = 'x' WHERE rule_id = 'AR-14'")
    else:
        _determine(crt, "AR-14", REQUEST, outcome)
    with pytest.raises(ControlError, match="G07_YBS_FLAGS_MISSING"):
        book(crt, loan_id, TERMS, CLASSIFICATION, by="u-closer")
    assert status_of(crt, APP) == "funded"


@pytest.mark.spec("G-07")
def test_booking_needs_the_classification(crt):
    loan_id = _funded(crt)
    with pytest.raises(ControlError) as blocked:
        book(crt, loan_id, TERMS, {"risk_weight": "100"}, by="u-closer")
    for code in ("G07_GL_ACCOUNT_MAP_MISSING", "G07_CALL_REPORT_CATEGORY_MISSING", "G07_CECL_SEGMENT_MISSING"):
        assert code in blocked.value.message
    with pytest.raises(FactError):
        book(crt, loan_id, TERMS, {**CLASSIFICATION, "nonsense": 1}, by="u-closer")


@pytest.mark.spec("G-07", "AR-19")
def test_an_hvcre_loan_gets_the_risk_weight_of_the_parameter(crt):
    _determine(crt, "AR-19", REQUEST, "hvcre", exclusion="", risk_weight_pct="150")
    loan_id = _funded(crt)
    book(crt, loan_id, TERMS, {**CLASSIFICATION, "risk_weight": "100"}, by="u-closer")
    assert crt.store.get("loan", loan_id, "risk_weight").value == Decimal("150")


@pytest.mark.spec("G-07", "IC-3")
def test_booking_needs_a_funded_application(crt):
    loan_id = _loan(crt)
    with pytest.raises(WorkflowError):
        book(crt, loan_id, TERMS, CLASSIFICATION, by="u-closer")


@pytest.mark.spec("103", "197")
def test_the_snapshot_can_not_be_changed_deleted_or_written_twice(crt):
    loan_id = _funded(crt)
    book(crt, loan_id, TERMS, CLASSIFICATION, by="u-closer")
    with pytest.raises(sqlite3.DatabaseError):
        crt.conn.execute("UPDATE origination_snapshot SET content = '{}' WHERE loan_id = ?", (loan_id,))
    with pytest.raises(sqlite3.DatabaseError):
        crt.conn.execute("DELETE FROM origination_snapshot WHERE loan_id = ?", (loan_id,))
    with pytest.raises(sqlite3.IntegrityError):
        write_snapshot(crt, loan_id, by="u-closer")
    written = crt.conn.execute("SELECT written_at FROM origination_snapshot WHERE loan_id = ?", (loan_id,)).fetchone()[
        0
    ]
    assert datetime.fromisoformat(written)
