"""Tests of the compliance mark of each regime of an application (decision D-5 of plan role-pilot)."""

import json
from datetime import date
from decimal import Decimal

import pytest

from los.reports import regimes
from los.rules import determinations
from los.rules.base import RULES
from los.workflow.events import record_event

APP = "APP1"
CR = "CR1"
LINK = "CL1"

HOME = {
    ("AR-03", CR): "covered",
    ("AR-04", CR): "covered",
    ("AR-05", CR): "not_hpml",
    ("AR-06", APP): "regime_a",
    ("AR-07", CR): "applies",
    ("AR-08", CR): "reportable",
    ("AR-09", CR): "not_required",
    ("AR-10", APP): "rural_home",
    ("AR-11", APP): "not_applicable",
    ("AR-12", APP): "in_territory",
    ("AR-13", LINK): "valuation",
    ("AR-14", CR): "not_applicable",
    ("AR-15", APP): "within_limit",
    ("AR-16", LINK): "not_in_sfha",
    ("AR-17", APP): "not_required",
    ("AR-18", CR): "score_disclosure_exception",
    ("AR-19", CR): "not_hvcre",
    ("AR-22", CR): "non_qm",
    ("G-03", APP): "not_joint",
}


def _row(rt, table, row_id, **parents):
    names = ["id", *parents, "created_at", "created_by"]
    values = [row_id, *parents.values(), rt.clock.now().isoformat(), "setup"]
    rt.conn.execute(f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})", values)


def _determine(rt, rule_id, subject_id, outcome):
    rt.conn.execute(
        "UPDATE determination SET superseded_at = 'x' WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
        (rule_id, subject_id),
    )
    details = (
        {"scope": "covered", "general_atr_complete": True, "repayment_conclusion": "can_repay"}
        if rule_id == "AR-22" and outcome == "non_qm"
        else {}
    )
    cursor = rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, missing_facts,"
        " facts_read, params_read, outcomes_read, rationale, cites, evaluated_at)"
        " VALUES (?, '1', 'x', ?, ?, ?, '[]', '{}', '{}', '{}', '', ?, ?)",
        (
            rule_id,
            subject_id,
            outcome,
            json.dumps(details),
            json.dumps([f"cite of {rule_id}"]),
            rt.clock.now().isoformat(),
        ),
    )
    return cursor.lastrowid


def _deadline(rt, rule_id, status, due_at=None, subject_id=APP, cls="M"):
    event = rt.conn.execute("SELECT event_id FROM event WHERE application_id = ? LIMIT 1", (APP,)).fetchone()
    rt.conn.execute(
        "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status,"
        " satisfied_by_event_id, class, note, created_at) VALUES (?,?,?,?,?,?,NULL,?,'',?)",
        (APP, rule_id, event[0], subject_id, due_at, status, cls, rt.clock.now().isoformat()),
    )


@pytest.fixture
def home(rt):
    """A home loan with one credit request, one collateral link and a decided result of each rule."""
    _row(rt, "application", APP)
    _row(rt, "credit_request", CR, application_id=APP)
    _row(rt, "collateral", "COL1")
    _row(rt, "collateral_link", LINK, credit_request_id=CR, collateral_id="COL1")
    record_event(rt, APP, "state_changed", by="setup", payload={})
    for (rule_id, subject_id), outcome in HOME.items():
        _determine(rt, rule_id, subject_id, outcome)
    return rt


def marks(rt):
    return {item.regime_id: item for item in regimes.regime_statuses(rt, APP)}


def test_the_regimes_of_the_file_are_in_order_and_complete(rt):
    found = regimes.load_regimes(rt.reference_dir)
    assert [item.sort_order for item in found] == list(range(1, 16))
    assert found[-2].regime_id == "respa"
    assert found[-1].regime_id == "mla"
    rules = [rule_id for item in found for rule_id in item.rules]
    assert sorted(rules) == sorted(set(RULES) - {"AR-01", "AR-02"})
    assert all(item.label and item.short_label and item.regulator and item.citation for item in found)


def test_each_outcome_of_each_rule_of_a_regime_has_a_row(rt):
    table = regimes.load_outcomes(rt.reference_dir)
    wanted = {
        (rule_id, outcome)
        for item in regimes.load_regimes(rt.reference_dir)
        for rule_id in item.rules
        for outcome in RULES[rule_id].outcomes
    }
    assert set(table) == wanted
    assert set(table.values()) <= {"Y", "N", "Unknown"}
    assert all((value == "Unknown") == (key[1] == "indeterminate") for key, value in table.items())


def test_a_home_loan_with_each_duty_met_is_in_compliance(home):
    _deadline(home, "DL-01", "met", "2027-02-01")
    found = marks(home)
    for regime_id in ("reg_z_trid", "ecoa", "hmda", "fcra", "flood", "fca_eligibility", "territory"):
        assert found[regime_id].mark == regimes.IN_COMPLIANCE, regime_id
        assert all(reason.rule and reason.citation and reason.text for reason in found[regime_id].reasons)
    assert found["hpml"].mark == regimes.NOT_APPLICABLE
    assert found["hvcre"].mark == regimes.NOT_APPLICABLE


def test_an_agricultural_loan_does_not_apply_for_regulation_z(home):
    _determine(home, "AR-03", CR, "exempt_business_or_agricultural_purpose")
    _determine(home, "AR-04", CR, "not_covered")
    found = marks(home)["reg_z_trid"]
    assert found.mark == regimes.NOT_APPLICABLE
    assert {reason.rule for reason in found.reasons} == {"AR-03", "AR-04"}


@pytest.mark.spec("DT-1")
def test_an_indeterminate_outcome_needs_attention(home):
    _determine(home, "AR-05", CR, "indeterminate")
    found = marks(home)["hpml"]
    assert found.mark == regimes.ATTENTION
    (reason,) = found.reasons
    assert (reason.rule, reason.subject_id, reason.citation) == ("AR-05", CR, "cite of AR-05")


def test_a_rule_with_no_determination_needs_attention(home):
    home.conn.execute("UPDATE determination SET superseded_at = 'x' WHERE rule_id = 'AR-19'")
    assert marks(home)["hvcre"].mark == regimes.ATTENTION


def test_a_missed_legal_deadline_is_out_of_compliance(home):
    _deadline(home, "DL-08", "missed", "2027-02-01")
    _determine(home, "AR-06", APP, "indeterminate")
    found = marks(home)["ecoa"]
    assert found.mark == regimes.OUT_OF_COMPLIANCE  # the worst mark wins
    reason = found.reasons[0]
    assert reason.rule == "DL-08"
    assert reason.mark == regimes.OUT_OF_COMPLIANCE
    assert "1002.9" in reason.citation


def test_a_missed_internal_warning_does_not_count(home):
    _deadline(home, "DL-08", "missed", "2027-02-01", cls="O")
    assert marks(home)["ecoa"].mark == regimes.IN_COMPLIANCE


@pytest.mark.parametrize(("due_at", "mark"), [("2027-03-06", regimes.ATTENTION), ("2027-03-07", regimes.IN_COMPLIANCE)])
def test_an_open_deadline_that_is_near_needs_attention(home, due_at, mark):
    assert home.clock.today() == date(2027, 3, 1)  # the lead is 5 days
    _deadline(home, "DL-01", "open", due_at)
    assert marks(home)["reg_z_trid"].mark == mark


def test_an_open_waiting_date_is_not_a_deadline_that_is_near(home):
    _deadline(home, "DL-02", "open", "2027-03-03")
    assert marks(home)["reg_z_trid"].mark == regimes.IN_COMPLIANCE


def test_an_override_that_waits_needs_attention_and_an_approved_override_counts(home):
    determination_id = _determine(home, "AR-05", CR, "indeterminate")
    home.conn.execute(
        "INSERT INTO determination_override (determination_id, outcome, reason, requested_by)"
        " VALUES (?, 'not_hpml', 'why', 'u1')",
        (determination_id,),
    )
    assert marks(home)["hpml"].mark == regimes.ATTENTION
    home.conn.execute("UPDATE determination_override SET approved_by = 'u2', authority = 'a', approved_at = 'x'")
    assert marks(home)["hpml"].mark == regimes.NOT_APPLICABLE


@pytest.mark.spec("G-03", "055")
def test_joint_intent_demo_exception_does_not_give_a_green_reg_b_mark(home):
    determination_id = _determine(home, "G-03", APP, "late_joint_intent")
    override_id = determinations.request_override(
        home.conn, determination_id, "late_demo_exception", "Review late evidence.", "u1"
    )
    determinations.approve_override(home.conn, override_id, "u2", "Demo policy", home.clock)
    found = marks(home)["ecoa"]
    assert found.mark == regimes.ATTENTION
    assert any(r.rule == "G-03" and "does not prove joint intent" in r.text for r in found.reasons)


def test_the_worst_subject_gives_the_mark(home):
    _row(home, "credit_request", "CR2", application_id=APP)
    for (rule_id, subject_id), outcome in HOME.items():
        if subject_id == CR:
            _determine(home, rule_id, "CR2", outcome)
    _determine(home, "AR-08", "CR2", "indeterminate")
    assert marks(home)["hmda"].mark == regimes.ATTENTION


def test_an_application_with_no_collateral_has_no_flood_duty(home):
    home.conn.execute("DELETE FROM collateral_link")
    found = marks(home)
    assert found["flood"].mark == regimes.NOT_APPLICABLE
    assert found["flood"].reasons[0].citation


def test_an_application_with_no_credit_request_needs_attention(rt):
    _row(rt, "application", APP)
    assert all(item.mark == regimes.ATTENTION for item in marks(rt).values())


@pytest.mark.spec("G-05", "DT-1")
def test_a_consummated_loan_with_a_condition_not_met_is_out_of_compliance(home):
    _determine(home, "AR-16", LINK, "designated_loan")
    assert marks(home)["flood"].mark == regimes.IN_COMPLIANCE
    record_event(home, APP, "EV-16", by="setup", payload={})
    found = marks(home)["flood"]
    assert found.mark == regimes.OUT_OF_COMPLIANCE
    assert "DL-28" in {reason.rule for reason in found.reasons}


@pytest.mark.spec("G-03")
def test_a_decision_to_offer_credit_over_the_limit_is_out_of_compliance(home):
    _determine(home, "AR-15", APP, "over_limit")
    assert marks(home)["lending_limit"].mark == regimes.IN_COMPLIANCE  # no decision yet
    _row(home, "credit_decision", "D1", application_id=APP)
    home.store.set("credit_decision", "D1", "decision", "approve", source="applicant_stated", collected_by="setup")
    found = marks(home)["lending_limit"]
    assert found.mark == regimes.OUT_OF_COMPLIANCE
    assert "AR-15" in {reason.rule for reason in found.reasons}


def test_territory_missing_file_evidence_is_review_before_and_after_closing(home):
    _determine(home, "AR-12", APP, "notice_required")
    home.conn.execute(
        "UPDATE determination SET details = ? WHERE rule_id = 'AR-12' AND superseded_at IS NULL",
        (json.dumps({"operations_counties": ["17031"], "record_on_file": False}),),
    )
    _row(home, "credit_decision", "D1", application_id=APP)
    home.store.set("credit_decision", "D1", "decision", "approve", source="applicant_stated", collected_by="setup")
    assert marks(home)["territory"].mark == regimes.ATTENTION
    record_event(home, APP, "EV-16", by="setup", payload={})
    assert marks(home)["territory"].mark == regimes.ATTENTION


def test_the_marks_write_nothing(home):
    _deadline(home, "DL-08", "missed", "2027-02-01")
    record_event(home, APP, "EV-16", by="setup", payload={})
    home.store.set("credit_request", CR, "requested_amount", Decimal("1.00"), source="applicant_stated",
                   collected_by="setup")  # fmt: skip
    before = home.conn.total_changes
    regimes.regime_statuses(home, APP)
    assert home.conn.total_changes == before


@pytest.mark.spec("DL-14")
def test_missed_valuation_policy_target_does_not_mark_ecoa_out_of_compliance(home):
    from los.deadlines.engine import deadlines_of, mark_missed

    home.conn.execute(
        "UPDATE determination SET details = ? WHERE rule_id = 'AR-07'",
        (json.dumps({"appraisal_copies_required": True}),),
    )
    record_event(home, APP, "EV-08", by="setup", payload={"valuation_id": "V1"})
    mark_missed(home, date(2027, 3, 2))
    target = next(d for d in deadlines_of(home, APP) if d.deadline_rule_id == "DL-14" and d.cls == "O")
    assert target.status == "missed"
    assert marks(home)["ecoa"].mark == regimes.IN_COMPLIANCE


def test_indeterminate_reason_preserves_recorded_fact_and_missing_evidence(home):
    determination_id = _determine(home, "AR-05", CR, "indeterminate")
    home.conn.execute(
        "UPDATE determination SET rationale = ?, missing_facts = ? WHERE determination_id = ?",
        (
            "The recorded appraisal was late; coverage is unknown.",
            json.dumps(["credit_request:CR1:coverage"]),
            determination_id,
        ),
    )
    reason = next(r for r in marks(home)["hpml"].reasons if r.rule == "AR-05")
    assert reason.mark == regimes.ATTENTION
    assert "recorded appraisal was late" in reason.text
    from los.reports.compliance_file import _determinations

    hpml = next(r for r in regimes.load_regimes(home.reference_dir) if r.regime_id == "hpml")
    rows, _ = _determinations(home, APP, hpml)
    assert rows[0]["missing_facts"] == ["credit_request:CR1:coverage"]


def test_compliance_deadline_preserves_scoped_and_unresolved_subjects(home):
    from los.reports.compliance_file import _deadlines

    _deadline(home, "DL-27", "open", "2027-03-05", subject_id=CR)
    _deadline(home, "DL-28", "open", "2027-03-06", subject_id="unknown-scope")
    flood = next(r for r in regimes.load_regimes(home.reference_dir) if r.regime_id == "flood")
    rows = _deadlines(home, APP, flood)
    scoped = next(r for r in rows if r["subject_id"] == CR)
    unknown = next(r for r in rows if r["subject_id"] == "unknown-scope")
    assert scoped["subject_ref"] == "credit_request:CR1"
    assert scoped["trigger"]["event_type"] == "state_changed"
    assert unknown["subject_ref"] is None


def test_missing_dated_authority_is_visible_without_a_false_pass(home):
    determination_id = _determine(home, "AR-05", CR, "indeterminate")
    home.conn.execute(
        "UPDATE determination SET rationale = ?, missing_facts = ? WHERE determination_id = ?",
        (
            "No current threshold authority is on file.",
            json.dumps(["parameter:hpml_threshold:value"]),
            determination_id,
        ),
    )
    found = marks(home)["hpml"]
    assert found.mark == regimes.ATTENTION
    assert "No current threshold authority" in found.reasons[0].text


def test_expired_threshold_makes_real_hpml_rule_indeterminate(home):
    from los.rules.base import evaluate
    from tests.rules.test_ar05 import context

    home.conn.execute(
        "UPDATE parameter SET effective_to = '2027-02-28' WHERE parameter = 'hpml_spread_first_lien_conforming'"
    )
    ctx = context()
    source_param = ctx._source.param
    ctx._source.param = lambda name, as_of: (
        home.params.get(name, as_of) if name == "hpml_spread_first_lien_conforming" else source_param(name, as_of)
    )
    result = evaluate("AR-05", ctx, CR)
    assert result.outcome == "indeterminate"
    assert result.missing_facts == ("parameter:hpml_spread_first_lien_conforming:value",)


def test_unknown_configured_rule_is_review_and_visible_in_compliance_file(home, monkeypatch):
    from dataclasses import replace

    from los.reports.compliance_file import compliance_file

    configured = regimes.load_regimes(home.reference_dir)
    configured[0] = replace(configured[0], rules=(*configured[0].rules, "AR-NOT-REGISTERED"))
    monkeypatch.setattr(regimes, "load_regimes", lambda _: configured)
    report = compliance_file(home, APP)
    assert any(
        entry.get("rule_id") == "AR-NOT-REGISTERED" and "not registered" in entry["reason"]
        for entry in report["head"]["audit"]["not_run"]
    )
    first = report["regimes"][0]
    assert first["mark"] == "attention"
    assert any(reason["rule"] == "AR-NOT-REGISTERED" for reason in first["reasons"])


def test_audit_names_missing_subject_without_calling_unsecured_or_exempt_atr_missing(rt):
    from los.reports.compliance_file import compliance_file

    _row(rt, "application", APP)
    first = compliance_file(rt, APP)["head"]["audit"]["not_run"]
    assert any(item.get("rule_id") == "AR-03" and "No credit request subject" in item["reason"] for item in first)
    _row(rt, "credit_request", CR, application_id=APP)
    _determine(rt, "AR-03", CR, "exempt_business_or_agricultural_purpose")
    second = compliance_file(rt, APP)["head"]["audit"]["not_run"]
    assert not any(
        item.get("rule_id") == "AR-22" and item.get("subject_ref") == f"credit_request:{CR}" for item in second
    )
    assert not any(item.get("rule_id") == "AR-13" and "subject" in item["reason"] for item in second)


def test_audit_unscoped_legacy_consummation_is_not_a_conflict(home):
    from los.reports.compliance_file import compliance_file

    _row(home, "loan", "AUD-LOAN", credit_request_id=CR)
    home.store.set(
        "loan", "AUD-LOAN", "consummated_at", home.clock.now(), source="system_derived", collected_by="setup"
    )
    record_event(home, APP, "EV-16", by="setup", occurred_at=home.clock.now())
    audit = compliance_file(home, APP)["head"]["audit"]
    assert any(
        item["check"] == "consummation_event_loan_time" and item["credit_request_id"] == CR for item in audit["not_run"]
    )
    assert not any(
        item["check"] == "consummation_event_loan_time" and item["credit_request_id"] == CR
        for item in audit["comparisons"]
    )
