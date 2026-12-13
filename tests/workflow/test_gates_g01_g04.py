"""The gates G-01 to G-04 and the gate frame (G-01, G-02, G-03, G-04, DT-1)."""

import json
from datetime import timedelta

import pytest

from los.errors import WorkflowError
from los.workflow.events import record_event
from los.workflow.gates import GATES, Blocker, GateResult, check, condition_blocker, determination_blockers
from los.workflow.states import status_of
from tests.organization_support import assign_office

APP = "APP1"
REQUEST = "CR1"
LINK = "CL1"
PARTY = "P1"
DECISION = "D1"


def _row(rt, table, row_id, **parents):
    names = ["id", *parents, "created_at", "created_by"]
    values = [row_id, *parents.values(), rt.clock.now().isoformat(), "setup"]
    rt.conn.execute(
        f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})",
        values,
    )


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


def _codes(result):
    return sorted(b.code for b in result.blockers)


@pytest.fixture
def grt(rt):
    """A runtime with one application in underwriting, one credit request and one party."""
    _row(rt, "party", PARTY)
    _row(rt, "application", APP)
    _row(rt, "application_party", "AP1", application_id=APP, party_id=PARTY)
    _row(rt, "credit_request", REQUEST, application_id=APP)
    _fact(rt, "application", APP, "status", "underwriting", source="system_derived")
    return rt


def test_the_gates_are_registered():
    for gate_id in ("G-01", "G-02", "G-03", "G-04"):
        assert gate_id in GATES


def test_an_unknown_gate_is_an_error(grt):
    with pytest.raises(WorkflowError):
        check(grt, "G-99", APP)


def test_gate_result_shape():
    assert GateResult(True, ()).passed
    assert Blocker("X", "text", "G-01").spec_id == "G-01"


# -- DT-1 helpers ---------------------------------------------------------------------------------


@pytest.mark.spec("DT-1")
def test_absent_and_indeterminate_determinations_block(grt):
    _determine(grt, "AR-10", APP, "indeterminate")
    found = determination_blockers(grt, APP, ["AR-10", "AR-11"])
    assert [b.code for b in found] == ["AR-10_INDETERMINATE", "AR-11_MISSING"]


@pytest.mark.spec("DT-1")
def test_an_approved_override_passes_the_determination_helper(grt):
    _determine(grt, "AR-10", APP, "indeterminate")
    row = grt.conn.execute("SELECT determination_id FROM determination WHERE rule_id = 'AR-10'").fetchone()
    grt.conn.execute(
        "INSERT INTO determination_override (determination_id, outcome, reason, requested_by, approved_by, authority)"
        " VALUES (?, 'farmer_rancher_aquatic', 'r', 'a', 'b', 'x')",
        (row[0],),
    )
    assert determination_blockers(grt, APP, ["AR-10"]) == []


def _deadline(rt, rule_id, status):
    event = record_event(rt, APP, "EV-01", by="setup")
    rt.conn.execute(
        "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status, class,"
        " note, created_at) VALUES (?, ?, ?, ?, NULL, ?, 'M', '', ?)",
        (APP, rule_id, event.event_id, APP, status, rt.clock.now().isoformat()),
    )


@pytest.mark.parametrize(
    ("status", "blocked"), [("met", False), ("waived", False), ("not_applicable", False), ("open", True)]
)
def test_condition_blocker_reads_the_deadline_rows(grt, status, blocked):
    _deadline(grt, "DL-26", status)
    assert (condition_blocker(grt, APP, "DL-26") is not None) is blocked


# -- G-01, G-02 and 058 ---------------------------------------------------------------------------


@pytest.mark.spec("G-01", "058")
def test_trid_loan_blocks_an_appraisal_fee_and_allows_a_credit_report_fee(grt):
    _determine(grt, "AR-04", REQUEST, "covered")
    blocked = check(grt, "G-01", APP, credit_request_id=REQUEST, fee_type="appraisal")
    assert _codes(blocked) == ["G01_NO_INTENT_TO_PROCEED", "G01_NO_LOAN_ESTIMATE_RECEIPT"]
    assert check(grt, "G-01", APP, credit_request_id=REQUEST, fee_type="credit_report").passed


@pytest.mark.spec("G-01", "058")
def test_trid_loan_allows_the_fee_after_the_receipt_and_the_intent_to_proceed(grt):
    _determine(grt, "AR-04", REQUEST, "covered")
    record_event(grt, APP, "EV-05", by="u", payload={"received_at": "2027-03-01", "receipt_basis": "actual"})
    assert _codes(check(grt, "G-01", APP, credit_request_id=REQUEST, fee_type="appraisal")) == [
        "G01_NO_INTENT_TO_PROCEED"
    ]
    record_event(grt, APP, "EV-06", by="u")
    assert check(grt, "G-01", APP, credit_request_id=REQUEST, fee_type="appraisal").passed


@pytest.mark.spec("G-01")
def test_a_receipt_that_is_not_reached_does_not_count(grt):
    _determine(grt, "AR-04", REQUEST, "covered")
    record_event(grt, APP, "EV-05", by="u", payload={"received_at": "2027-03-10", "receipt_basis": "actual"})
    record_event(grt, APP, "EV-06", by="u")
    assert _codes(check(grt, "G-01", APP, credit_request_id=REQUEST, fee_type="appraisal")) == [
        "G01_NO_LOAN_ESTIMATE_RECEIPT"
    ]


@pytest.mark.spec("G-01", "058")
def test_g01_reads_the_recorded_actual_receipt_of_a_sent_loan_estimate(grt):
    """Walk finding: the send records EV-05, and the receipt records its own event."""
    from los.workflow.events import register_event_type

    register_event_type("notice_received:N-08-LE", "The consumer received the Loan Estimate.")
    now = grt.clock.now()
    _determine(grt, "AR-04", REQUEST, "covered")
    record_event(grt, APP, "EV-05", by="u")
    fee = {"credit_request_id": REQUEST, "fee_type": "appraisal"}
    assert "G01_NO_LOAN_ESTIMATE_RECEIPT" in _codes(check(grt, "G-01", APP, **fee))
    payload = {"received_at": now.isoformat(), "receipt_basis": "actual"}
    record_event(grt, APP, "notice_received:N-08-LE", by="u", payload=payload)
    assert "G01_NO_LOAN_ESTIMATE_RECEIPT" not in _codes(check(grt, "G-01", APP, **fee))


def test_g01_intent_before_receipt_does_not_allow_a_fee(grt):
    _determine(grt, "AR-04", REQUEST, "covered")
    now = grt.clock.now()
    record_event(grt, APP, "EV-06", by="u", occurred_at=now - timedelta(hours=1))
    record_event(grt, APP, "EV-05", by="u", payload={"received_at": now.isoformat(), "receipt_basis": "actual"})
    assert _codes(check(grt, "G-01", APP, credit_request_id=REQUEST, fee_type="appraisal")) == [
        "G01_NO_INTENT_TO_PROCEED"
    ]


@pytest.mark.spec("G-01")
def test_a_loan_that_is_not_trid_has_no_fee_blocker(grt):
    _determine(grt, "AR-04", REQUEST, "not_covered")
    assert check(grt, "G-01", APP, credit_request_id=REQUEST, fee_type="appraisal").passed


@pytest.mark.spec("G-01", "DT-1")
def test_an_unknown_coverage_blocks_the_fee(grt):
    assert _codes(check(grt, "G-01", APP, credit_request_id=REQUEST, fee_type="appraisal")) == ["AR-04_MISSING"]
    _determine(grt, "AR-04", REQUEST, "indeterminate")
    assert _codes(check(grt, "G-01", APP, credit_request_id=REQUEST, fee_type="appraisal")) == ["AR-04_INDETERMINATE"]


@pytest.mark.spec("G-01")
def test_a_request_of_another_application_blocks(grt):
    assert _codes(check(grt, "G-01", "OTHER", credit_request_id=REQUEST, fee_type="appraisal")) == [
        "G01_REQUEST_NOT_IN_APPLICATION"
    ]


@pytest.mark.spec("G-02")
def test_verification_documents_need_the_loan_estimate_on_a_trid_loan(grt):
    _determine(grt, "AR-04", REQUEST, "covered")
    assert _codes(check(grt, "G-02", APP)) == ["G02_NO_LOAN_ESTIMATE"]
    record_event(grt, APP, "EV-05", by="u")
    assert check(grt, "G-02", APP).passed


@pytest.mark.spec("G-02")
def test_verification_documents_on_a_loan_that_is_not_trid_pass(grt):
    _determine(grt, "AR-04", REQUEST, "not_covered")
    assert check(grt, "G-02", APP, credit_request_id=REQUEST).passed
    _determine(grt, "AR-04", REQUEST, "indeterminate")
    assert _codes(check(grt, "G-02", APP)) == ["AR-04_INDETERMINATE"]


@pytest.mark.spec("G-02")
def test_g02_cannot_use_an_uncovered_request_from_another_application(grt):
    _determine(grt, "AR-04", REQUEST, "not_covered")
    assert _codes(check(grt, "G-02", "OTHER", credit_request_id=REQUEST)) == ["G02_REQUEST_NOT_IN_APPLICATION"]


@pytest.mark.spec("058")
def test_impose_fee_writes_the_fee_when_the_gate_passes(grt):
    from los.workflow.fees import impose_fee

    _determine(grt, "AR-04", REQUEST, "covered")
    fee_id = impose_fee(grt, REQUEST, "credit_report", "35.00", by="u")
    assert str(grt.store.get("fee", fee_id, "amount").value) == "35.00"
    assert grt.store.get("fee", fee_id, "imposed_at") is not None


@pytest.mark.spec("058", "G-01")
def test_impose_fee_refuses_a_blocked_fee_and_writes_nothing(grt):
    from los.errors import ControlError
    from los.workflow.fees import impose_fee

    _determine(grt, "AR-04", REQUEST, "covered")
    with pytest.raises(ControlError, match="G01_NO_LOAN_ESTIMATE_RECEIPT"):
        impose_fee(grt, REQUEST, "appraisal", "600.00", by="u")
    assert grt.conn.execute("SELECT count(*) FROM fee").fetchone()[0] == 0


# -- G-03 -----------------------------------------------------------------------------------------


@pytest.fixture
def full(grt):
    """Everything that G-03 reads is in order."""
    assign_office(grt, APP)
    _determine(grt, "AR-10", APP, "farmer_rancher_aquatic")
    _determine(grt, "AR-11", APP, "full_time")
    _determine(grt, "AR-12", APP, "in_territory", record_on_file=True)
    _determine(grt, "AR-15", APP, "within_limit")
    _fact(grt, "application_party", "AP1", "role", "applicant")
    _fact(grt, "application_party", "AP1", "liability", "primary")
    _fact(grt, "party", PARTY, "identity_verification", {"method": "id", "result": "verified"})
    _fact(grt, "party", PARTY, "alert_status", "none")
    _row(grt, "collateral", "C1")
    _fact(grt, "collateral", "C1", "residential_units", 0)
    _row(grt, "collateral_link", LINK, credit_request_id=REQUEST, collateral_id="C1")
    _determine(grt, "AR-13", LINK, "appraisal_certified", interior_visit_required=True)
    _row(grt, "valuation", "V1", collateral_id="C1")
    _fact(grt, "valuation", "V1", "relied_on_for_decision", True)
    _fact(grt, "valuation", "V1", "credential", "state_certified")
    _fact(grt, "valuation", "V1", "interior_inspection", "Y")
    return grt


@pytest.mark.spec("G-03")
def test_g03_passes_when_all_items_are_in_order(full):
    assert check(full, "G-03", APP, decision="approve").passed


@pytest.mark.spec("G-03")
def test_g03_status_blocks_and_a_denial_needs_only_the_status(full):
    _fact(full, "application", APP, "status", "received", source="system_derived")
    assert _codes(check(full, "G-03", APP)) == ["G03_STATUS"]
    _determine(full, "AR-10", APP, "ineligible")
    assert _codes(check(full, "G-03", APP, decision="deny")) == ["G03_STATUS"]


@pytest.mark.spec("G-03")
def test_g03_denial_passes_from_underwriting_with_no_other_item(grt):
    assert check(grt, "G-03", APP, decision="deny").passed


@pytest.mark.spec("G-03", "DT-1")
def test_g03_blocks_on_missing_determinations(grt):
    codes = _codes(check(grt, "G-03", APP, decision="approve"))
    for rule in ("AR-10", "AR-11", "AR-12", "AR-15"):
        assert f"{rule}_MISSING" in codes


@pytest.mark.spec("G-03")
@pytest.mark.parametrize(
    ("rule", "outcome", "code"),
    [
        ("AR-10", "ineligible", "G03_AR10_INELIGIBLE"),
        ("AR-11", "prohibited_speculation", "G03_AR11_PROHIBITED_SPECULATION"),
        ("AR-11", "portfolio_cap_exceeded", "G03_AR11_PORTFOLIO_CAP_EXCEEDED"),
        ("AR-15", "over_limit", "G03_AR15_NOT_WITHIN_LIMIT"),
        ("AR-12", "indeterminate", "AR-12_INDETERMINATE"),
    ],
)
def test_g03_rule_outcome_blockers(full, rule, outcome, code):
    _determine(full, rule, APP, outcome, record_on_file=True)
    assert _codes(check(full, "G-03", APP, decision="approve")) == [code]


@pytest.mark.spec("G-03")
def test_g03_blocks_when_the_territory_record_is_not_on_file(full):
    _determine(full, "AR-12", APP, "in_territory", record_on_file=False)
    assert _codes(check(full, "G-03", APP, decision="approve")) == ["G03_AR12_NO_RECORD"]


@pytest.mark.spec("G-03")
def test_g03_identity_blocker(full):
    _fact(full, "party", PARTY, "identity_verification", {"method": "id", "result": "failed"})
    assert _codes(check(full, "G-03", APP, decision="approve")) == ["G03_IDENTITY_NOT_VERIFIED"]


@pytest.mark.spec("G-03")
def test_g03_alert_needs_dispositions(full):
    _fact(full, "party", PARTY, "alert_status", "initial_fraud")
    assert _codes(check(full, "G-03", APP, decision="approve")) == ["G03_ALERT_NOT_DISPOSITIONED"]
    _fact(full, "party", PARTY, "red_flags", [{"flag_type": "address", "disposition": ""}])
    assert _codes(check(full, "G-03", APP, decision="approve")) == ["G03_ALERT_NOT_DISPOSITIONED"]
    _fact(full, "party", PARTY, "red_flags", [{"flag_type": "address", "disposition": "cleared"}])
    assert check(full, "G-03", APP, decision="approve").passed


@pytest.mark.spec("G-03", "AR-13")
def test_g03_valuation_blockers(full):
    _fact(full, "valuation", "V1", "credential", "state_licensed")
    assert _codes(check(full, "G-03", APP, decision="approve")) == ["G03_VALUATION_CREDENTIAL"]
    _determine(full, "AR-13", LINK, "appraisal_licensed_or_certified", interior_visit_required=True)
    assert check(full, "G-03", APP, decision="approve").passed
    _fact(full, "valuation", "V1", "interior_inspection", "N")
    assert _codes(check(full, "G-03", APP, decision="approve")) == ["G03_INTERIOR_INSPECTION"]
    _fact(full, "valuation", "V1", "relied_on_for_decision", False)
    assert _codes(check(full, "G-03", APP, decision="approve")) == ["G03_VALUATION_MISSING"]


@pytest.mark.spec("G-03", "DT-1")
def test_g03_a_missing_ar13_determination_blocks_and_a_non_real_estate_link_passes(full):
    _determine(full, "AR-13", LINK, "indeterminate")
    assert _codes(check(full, "G-03", APP, decision="approve")) == ["AR-13_INDETERMINATE"]
    _determine(full, "AR-13", LINK, "not_real_estate")
    assert check(full, "G-03", APP, decision="approve").passed


# -- G-04 -----------------------------------------------------------------------------------------


@pytest.fixture
def adverse(grt):
    """A denial with ranked reasons that another user reviewed. AR-17 needs no content."""
    grt.conn.execute(
        "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES (?, ?, ?, 'setup')",
        (DECISION, APP, grt.clock.now().isoformat()),
    )
    _fact(grt, "credit_decision", DECISION, "adverse_reasons", [{"rank": 1, "code": "credit_history"}])
    _fact(grt, "credit_decision", DECISION, "decided_by", ["u-appr1"])
    _fact(grt, "credit_decision", DECISION, "reasons_reviewed_by", ["u-uw1"])
    _determine(grt, "AR-17", APP, "not_required")
    return grt


@pytest.mark.spec("G-04")
def test_g04_passes_when_reasons_are_reviewed(adverse):
    assert check(adverse, "G-04", APP, decision_id=DECISION).passed


@pytest.mark.spec("G-04")
def test_g04_unknown_decision(adverse):
    assert _codes(check(adverse, "G-04", APP, decision_id="nope")) == ["G04_DECISION_UNKNOWN"]


@pytest.mark.spec("G-04")
def test_g04_reasons_blockers(adverse):
    _fact(adverse, "credit_decision", DECISION, "adverse_reasons", [{"rank": 1, "code": "bad_code"}])
    assert _codes(check(adverse, "G-04", APP, decision_id=DECISION)) == ["G04_REASON_NOT_IN_CODE_SET"]
    _fact(adverse, "credit_decision", DECISION, "adverse_reasons", [])
    assert _codes(check(adverse, "G-04", APP, decision_id=DECISION)) == ["G04_NO_REASONS"]


@pytest.mark.spec("G-04")
def test_g04_review_blockers(adverse):
    _fact(adverse, "credit_decision", DECISION, "reasons_reviewed_by", ["u-appr1"])
    assert _codes(check(adverse, "G-04", APP, decision_id=DECISION)) == ["G04_REVIEWER_IS_DECIDER"]
    _fact(adverse, "credit_decision", DECISION, "reasons_reviewed_by", [])
    assert _codes(check(adverse, "G-04", APP, decision_id=DECISION)) == ["G04_REASONS_NOT_REVIEWED"]


@pytest.mark.spec("G-04", "DT-1")
def test_g04_ar17_blockers(adverse):
    _determine(adverse, "AR-17", APP, "indeterminate")
    assert _codes(check(adverse, "G-04", APP, decision_id=DECISION)) == ["AR-17_INDETERMINATE"]
    _determine(adverse, "AR-17", APP, "content_required", credit_report_ids=["CRP1"], score_disclosure_ids=[])
    assert _codes(check(adverse, "G-04", APP, decision_id=DECISION)) == ["G04_CONSUMER_REPORT_CONTENT"]


@pytest.mark.spec("G-04")
def test_g04_review_rights_text_must_be_available(adverse):
    adverse.conn.execute("DELETE FROM parameter WHERE parameter = 'review_request_days'")
    assert _codes(check(adverse, "G-04", APP, decision_id=DECISION)) == ["G04_REVIEW_RIGHTS_MISSING"]


def test_status_helper_is_used(grt):
    assert status_of(grt, APP) == "underwriting"


@pytest.mark.spec("G-03", "AR-11")
def test_g03_blocks_recorded_outside_scope_purpose_but_allows_denial(full):
    from tests.rules.test_ar11 import MIXED_ALLOCATIONS, context, run

    result = run(context(posture="part_time", allocations=MIXED_ALLOCATIONS))
    _determine(full, "AR-11", APP, result.outcome, **result.details)
    gate = check(full, "G-03", APP, decision="approve")
    assert "G03_AR11_OUTSIDE_SCOPE" in _codes(gate)
    assert "PA2" in next(b.text for b in gate.blockers if b.code == "G03_AR11_OUTSIDE_SCOPE")
    assert check(full, "G-03", APP, decision="deny").passed
    eligible = run(context(posture="part_time"))
    _determine(full, "AR-11", APP, eligible.outcome, **eligible.details)
    assert check(full, "G-03", APP, decision="approve").passed


@pytest.mark.spec("G-03", "AR-11")
def test_g03_holds_legacy_restricted_posture_without_allocation_evidence(full):
    _determine(full, "AR-11", APP, "part_time")
    assert "G03_AR11_SCOPE_UNKNOWN" in _codes(check(full, "G-03", APP, decision="approve"))


@pytest.mark.spec("G-03", "AR-11")
def test_g03_blocks_known_processing_failure_for_full_time_farmer(full):
    from tests.rules.test_ar11 import context, run

    case = (("agricultural", "processing_marketing", "100000.00"),)
    result = run(context(allocations=case, processing_throughput="N"))
    _determine(full, "AR-11", APP, result.outcome, **result.details)
    assert "G03_AR11_OUTSIDE_SCOPE" in _codes(check(full, "G-03", APP, decision="approve"))
    valid = run(context(allocations=case, processing_throughput="Y"))
    _determine(full, "AR-11", APP, valid.outcome, **valid.details)
    assert check(full, "G-03", APP, decision="approve").passed


@pytest.mark.spec("G-03", "AR-11")
def test_g03_holds_legacy_full_time_result_for_recorded_processing_use(full):
    _row(full, "purpose_allocation", "PA-PM", credit_request_id=REQUEST)
    _fact(full, "purpose_allocation", "PA-PM", "use_of_proceeds", "processing_marketing")
    _determine(full, "AR-11", APP, "full_time")
    assert "G03_AR11_SCOPE_UNKNOWN" in _codes(check(full, "G-03", APP, decision="approve"))


@pytest.mark.spec("G-03", "AR-11")
def test_g03_rechecks_current_processing_evidence_after_a_saved_result(full):
    _row(full, "purpose_allocation", "PA-PM", credit_request_id=REQUEST)
    _fact(full, "purpose_allocation", "PA-PM", "use_of_proceeds", "processing_marketing")
    _fact(full, "purpose_allocation", "PA-PM", "borrower_regularly_produces_throughput", "N")
    _determine(full, "AR-11", APP, "full_time", purpose_allocation_ids_outside_scope=[])
    assert "G03_AR11_OUTSIDE_SCOPE" in _codes(check(full, "G-03", APP, decision="approve"))
    _fact(full, "purpose_allocation", "PA-PM", "borrower_regularly_produces_throughput", "Y")
    assert check(full, "G-03", APP, decision="approve").passed
