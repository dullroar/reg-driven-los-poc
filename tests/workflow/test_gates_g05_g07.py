"""The gates G-05 to G-07: each condition of the specification gives one blocker code."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

import los.calc.apor  # noqa: F401 (registers the APOR table loader)
import los.operations.documents  # noqa: F401 (registers document-link events)
from los.controls import AUTHORIZE_VS_RELEASE, record_compensating_control
from los.deadlines.conditions import condition_state
from los.services.disclosures import send_credit_score_disclosure
from los.services.score_notice_basis import record_basis
from los.workflow import closing  # noqa: F401  (registers G-05 to G-07)
from los.workflow.events import record_event
from los.workflow.gates import GATES, check
from los.workflow.terms import record_terms

APP = "APP1"
REQUEST = "CR1"
LINK = "CL1"
COLLATERAL = "COL1"
LOAN = "LN1"
DISBURSEMENT = "DB1"
TERMS = {
    "amount": "400000.00",
    "rate": "5.250",
    "maturity_date": "2037-03-01",
    "first_payment_date": "2027-04-01",
    "accrual_basis": "actual_365",
    "payment_frequency": "monthly",
    "payment_amount": "2500.00",
}


def _row(rt, table, row_id, **parents):
    names = ["id", *parents, "created_at", "created_by"]
    values = [row_id, *parents.values(), rt.clock.now().isoformat(), "setup"]
    rt.conn.execute(f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' * len(names))})", values)


def _fact(rt, entity, entity_id, attribute, value, by="setup", source="applicant_stated"):
    rt.store.set(entity, entity_id, attribute, value, source=source, collected_by=by, change_reason="test")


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


def _real_non_hpml(rt, request_id=REQUEST, link_id=LINK, collateral_id=COLLATERAL):
    """Evaluate AR-05 with a sourced 400,000 principal and comparable pricing."""
    from los.rules import determinations
    from los.rules.engine import run_rules
    from los.services.pricing import derive_pricing

    _fact(rt, "credit_request", request_id, "credit_form", "closed_end")
    _fact(rt, "credit_request", request_id, "requested_amount", Decimal("400000.00"))
    _fact(rt, "credit_request", request_id, "term_months", 360)
    _fact(rt, "collateral_link", link_id, "lien_position", 1)
    pricing_id = f"PT-HPML-{request_id}"
    if rt.conn.execute("SELECT 1 FROM pricing_terms WHERE id=?", (pricing_id,)).fetchone() is None:
        _row(rt, "pricing_terms", pricing_id, credit_request_id=request_id)
    for field, value in {
        "rate_set_date": min(rt.clock.now().date(), date(2027, 3, 1)),
        "rate_type": "fixed",
        "note_rate": Decimal("5.250"),
    }.items():
        _fact(rt, "pricing_terms", pricing_id, field, value)
    _determine(rt, "AR-03", request_id, "covered")
    _determine(rt, "AR-02", collateral_id, "evaluated", principal_dwelling_reg_z=True)
    derive_pricing(rt, request_id, by="setup")
    run_rules(rt, APP, only=("AR-05", request_id))
    actual = determinations.current(rt.conn, "AR-05", request_id)
    assert actual is not None and actual.outcome == "not_hpml"
    assert actual.facts_read.get(f"credit_request:{request_id}:requested_amount")


def _codes(result):
    return sorted(b.code for b in result.blockers)


@pytest.fixture
def grt(rt, request):
    """An approved application with one request that passes G-05; a loan and a disbursement that pass G-06."""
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
    _real_non_hpml(rt)
    _determine(rt, "AR-07", REQUEST, "not_required", appraisal_copies_required=False)
    _determine(rt, "AR-09", REQUEST, "not_required")
    _determine(rt, "AR-12", APP, "in_territory")
    _determine(rt, "AR-16", LINK, "no_structure")
    _determine(rt, "AR-18", REQUEST, "not_applicable", reason="no_consumer_report_used_in_pricing")
    _determine(rt, "AR-19", REQUEST, "not_hvcre", exclusion="small_loan")
    record_event(rt, APP, "determinations_changed", by="setup")
    record_event(rt, APP, "notice_sent:N-05", by="setup")
    record_event(rt, APP, "EV-01", by="setup")
    if getattr(request, "param", True):
        record_event(rt, APP, "lending_limit_checked", by="setup")
    record_terms(rt, REQUEST, "approved", TERMS, by="u-appr")
    record_terms(rt, REQUEST, "executed", TERMS, by="u-closer")
    _row(rt, "loan", LOAN, credit_request_id=REQUEST)
    _row(rt, "disbursement", DISBURSEMENT, loan_id=LOAN)
    _fact(rt, "disbursement", DISBURSEMENT, "payee", "Ada Farm LLC", by="u-clerk")
    _fact(rt, "disbursement", DISBURSEMENT, "payee_verification", "call-back", by="u-auth")
    _fact(rt, "disbursement", DISBURSEMENT, "authorized_by", "u-auth", by="u-auth")
    return rt


def _g05(rt, **context):
    return check(rt, "G-05", APP, consummation_date=date(2027, 3, 1), **context)


def _g06(rt, releaser="u-rel"):
    return check(rt, "G-06", APP, disbursement_id=DISBURSEMENT, released_by=releaser)


def _g07(rt):
    return check(rt, "G-07", APP, loan_id=LOAN)


def test_the_gates_are_registered():
    for gate_id in ("G-05", "G-06", "G-07"):
        assert gate_id in GATES


# -- G-05 -----------------------------------------------------------------------------------------


@pytest.mark.spec("G-05")
def test_g05_passes(grt):
    assert _g05(grt).passed


@pytest.mark.spec("G-05", "DL-33")
def test_g05_requires_territory_evidence_when_outside_territory(grt):
    _determine(grt, "AR-12", APP, "out_of_territory")
    record_event(grt, APP, "lending_limit_checked", by="setup")
    record_event(grt, APP, "determinations_changed", by="setup")
    assert condition_state(grt, APP, "DL-33") == "open"
    assert _codes(_g05(grt)) == ["DL-33_NOT_MET"]
    record_event(grt, APP, "territory_requirement_met", by="setup")
    assert _g05(grt).passed


def test_g05_does_not_accept_unscoped_territory_stop_for_actual_notice_outcome(grt):
    _determine(grt, "AR-12", APP, "notice_required", operations_counties=["17031", "19153"], record_on_file=True)
    record_event(grt, APP, "determinations_changed", by="setup")
    record_event(grt, APP, "territory_requirement_met", by="setup")
    assert "G05_TERRITORY_REVIEW" in _codes(_g05(grt))


def test_g05_rechecks_persisted_legacy_in_territory_after_geography_changes(grt):
    _row(grt, "address", "A1", party_id="P1")
    _fact(grt, "address", "A1", "address_type", "operations")
    _fact(grt, "address", "A1", "county_fips", "17031")
    _determine(grt, "AR-12", APP, "in_territory", operations_counties=["19151"], record_on_file=True)
    grt.conn.execute(
        "UPDATE determination SET subject_entity = 'application' WHERE rule_id = 'AR-12' AND superseded_at IS NULL"
    )
    assert "G05_TERRITORY_REVIEW" in _codes(_g05(grt))


def test_g05_accepts_documented_scoped_concurrence_and_rejects_a_changed_scope(grt):
    from los.operations.registry import call_operation
    from los.services.facts import record_facts

    for address, kind, county in (
        ("HQ", "headquarters", "17031"),
        ("OP1", "operations", "19153"),
        ("OP2", "operations", "17031"),
    ):
        _row(grt, "address", address, party_id="P1")
        _fact(grt, "address", address, "address_type", kind)
        _fact(grt, "address", address, "county_fips", county)
    _row(grt, "party", "FCS1")
    _row(grt, "application_party", "T1", application_id=APP, party_id="FCS1")
    _row(grt, "document", "DOC1")
    record_event(grt, APP, "application_document_recorded", by="setup", payload={"document_id": "DOC1"})
    _fact(grt, "application_party", "T1", "role", "territory_notice_institution")
    _fact(grt, "credit_request", REQUEST, "credit_form", "closed_end")
    _fact(grt, "credit_request", REQUEST, "product_id", "term_real_estate")
    grt.conn.execute(
        "INSERT OR IGNORE INTO app_user (user_id, display_name, roles) "
        "VALUES ('reviewer', 'Reviewer', '[\"compliance\"]')"
    )
    _determine(grt, "AR-12", APP, "concurrence_required", operations_counties=["17031", "19153"], record_on_file=True)
    grt.conn.execute(
        "UPDATE determination SET subject_entity = 'application' WHERE rule_id = 'AR-12' AND superseded_at IS NULL"
    )
    record_event(grt, APP, "determinations_changed", by="setup")
    record_event(grt, APP, "territory_requirement_met", by="setup")
    review = {
        "application_id": APP,
        "credit_request_id": REQUEST,
        "borrower_party_id": "P1",
        "credit_form": "closed_end",
        "product_id": "term_real_estate",
        "counties": ["19153", "17031"],
        "institution_ids": ["FCS1"],
        "institutions_complete": True,
        "reviewed_by": "reviewer",
        "reviewed_at": "2027-02-28T12:00:00+00:00",
        "concurrences": {"FCS1": "2027-02-28T11:00:00+00:00"},
    }
    outcome = call_operation(
        grt,
        "reviewer",
        "facts.record",
        path={"entity": "application", "entity_id": APP},
        body={
            "values": {"territory_review": json.dumps(review)},
            "source": "document",
            "supporting_document_id": "DOC1",
        },
    )
    assert outcome.ok, outcome.data
    assert "G05_TERRITORY_REVIEW" not in _codes(_g05(grt))
    before_review = check(
        grt, "G-05", APP, consummation_date=date(2027, 2, 28), consummation_at=datetime(2027, 2, 28, 11, 30, tzinfo=UTC)
    )
    after_review = check(
        grt, "G-05", APP, consummation_date=date(2027, 2, 28), consummation_at=datetime(2027, 2, 28, 12, 30, tzinfo=UTC)
    )
    assert "G05_TERRITORY_REVIEW" in _codes(before_review)
    assert "G05_TERRITORY_REVIEW" not in _codes(after_review)
    review["concurrences"] = {"FCS1": grt.clock.now().isoformat()}
    record_facts(
        grt,
        "application",
        APP,
        {"territory_review": review},
        by="reviewer",
        source="document",
        supporting_document_id="DOC1",
        change_reason="Record the time",
    )
    assert "G05_TERRITORY_REVIEW" in _codes(_g05(grt))
    review["concurrences"] = {"FCS1": "2027-02-28T11:00:00+00:00"}
    _fact(grt, "address", "OP1", "county_fips", "17031")
    _determine(grt, "AR-12", APP, "board_policy_required", operations_counties=["17031"], record_on_file=True)
    grt.conn.execute(
        "UPDATE determination SET subject_entity = 'application' WHERE rule_id = 'AR-12' AND superseded_at IS NULL"
    )
    assert "G05_TERRITORY_REVIEW" in _codes(_g05(grt))
    review.update(counties=["17031"], no_significant_volume_shift=True, loan_designated=True, monitoring_arranged=True)
    record_facts(
        grt,
        "application",
        APP,
        {"territory_review": review},
        by="reviewer",
        source="document",
        supporting_document_id="DOC1",
        change_reason="Complete the review",
    )
    assert "G05_TERRITORY_REVIEW" not in _codes(_g05(grt))
    record_event(grt, APP, "EV-16", by="setup", occurred_at=datetime(2027, 2, 28, 11, tzinfo=UTC), payload={})
    assert "G05_TERRITORY_REVIEW" in _codes(_g05(grt))
    _fact(grt, "credit_request", REQUEST, "product_id", "other")
    assert "G05_TERRITORY_REVIEW" in _codes(_g05(grt))


def test_g05_requires_each_identified_notice_recipient(grt):
    from los.services.disclosures import send_territory_notice
    from los.services.facts import record_facts

    for address, kind, county in (
        ("HQ", "headquarters", "19153"),
        ("OP1", "operations", "19153"),
        ("OP2", "operations", "17031"),
    ):
        _row(grt, "address", address, party_id="P1")
        _fact(grt, "address", address, "address_type", kind)
        _fact(grt, "address", address, "county_fips", county)
    _fact(grt, "party", "P1", "party_kind", "legal_entity")
    for number in (1, 2):
        _row(grt, "party", f"FCS{number}")
        _row(grt, "application_party", f"T{number}", application_id=APP, party_id=f"FCS{number}")
        _fact(grt, "party", f"FCS{number}", "party_kind", "legal_entity")
        _fact(grt, "application_party", f"T{number}", "role", "territory_notice_institution")
    _row(grt, "document", "DOC1")
    record_event(grt, APP, "application_document_recorded", by="setup", payload={"document_id": "DOC1"})
    _fact(grt, "party", "P1", "legal_name", "Example Farm")
    _fact(grt, "credit_request", REQUEST, "credit_form", "closed_end")
    _fact(grt, "credit_request", REQUEST, "product_id", "term_real_estate")
    grt.conn.execute(
        "INSERT OR IGNORE INTO app_user (user_id, display_name, roles) "
        "VALUES ('reviewer', 'Reviewer', '[\"compliance\"]')"
    )
    _determine(grt, "AR-12", APP, "notice_required", operations_counties=["17031", "19153"], record_on_file=True)
    review = {
        "application_id": APP,
        "credit_request_id": REQUEST,
        "borrower_party_id": "P1",
        "credit_form": "closed_end",
        "product_id": "term_real_estate",
        "counties": ["19153", "17031"],
        "institution_ids": ["FCS1", "FCS2"],
        "institutions_complete": True,
        "reviewed_by": "reviewer",
        "reviewed_at": "2027-02-28T12:00:00+00:00",
    }
    record_facts(
        grt,
        "application",
        APP,
        {"territory_review": review},
        by="reviewer",
        source="document",
        supporting_document_id="DOC1",
    )
    record_event(grt, APP, "determinations_changed", by="setup")
    record_event(grt, APP, "territory_requirement_met", by="setup")
    assert "G05_TERRITORY_REVIEW" in _codes(_g05(grt))
    send_territory_notice(grt, APP, by="setup", method="us_mail", sent_at=datetime(2027, 2, 28, tzinfo=UTC))
    from los.rules.determinations import current

    assert current(grt.conn, "AR-12", APP).outcome == "notice_required"
    assert "G05_TERRITORY_REVIEW" not in _codes(_g05(grt))
    _row(grt, "party", "FCS3")
    _row(grt, "application_party", "T3", application_id=APP, party_id="FCS3")
    _fact(grt, "application_party", "T3", "role", "territory_notice_institution")
    review["institution_ids"].append("FCS3")
    record_facts(
        grt,
        "application",
        APP,
        {"territory_review": review},
        by="reviewer",
        source="document",
        supporting_document_id="DOC1",
        change_reason="Add institution",
    )
    assert "G05_TERRITORY_REVIEW" in _codes(_g05(grt))


def _consumer_home_loan_with_a_used_score(rt):
    """The pricing used a score, and AR-18 gives the credit score disclosure exception."""
    _fact(rt, "party", "P1", "party_kind", "individual")
    _row(rt, "pricing_terms", "PT1", credit_request_id=REQUEST)
    _row(rt, "credit_report", "RPT1", party_id="P1")
    _row(rt, "credit_score", "SC1", credit_report_id="RPT1")
    _fact(rt, "party", "P1", "legal_name", "Pat Sample")
    _fact(rt, "pricing_terms", "PT1", "used_credit_report_id", "RPT1")
    _fact(rt, "pricing_terms", "PT1", "used_credit_score_id", "SC1")
    for attribute, value in (
        ("cra_name", "Sample Bureau"),
        ("cra_address", "1 Example Way"),
        ("cra_phone", "555-0100"),
    ):
        _fact(rt, "credit_report", "RPT1", attribute, value)
    for attribute, value in (
        ("score", 700),
        ("range_low", 300),
        ("range_high", 850),
        ("score_date", date(2027, 2, 1)),
        ("key_factors", ["A short credit history"]),
    ):
        _fact(rt, "credit_score", "SC1", attribute, value)
    _determine(rt, "AR-18", REQUEST, "score_disclosure_exception", credit_report_ids=["RPT1"])
    record_basis(
        rt,
        APP,
        REQUEST,
        "P1",
        {"route": "d", "report_id": "RPT1", "score_id": "SC1", "provider": "Sample Bureau"},
        by="setup",
    )
    record_event(rt, APP, "determinations_changed", by="setup")


@pytest.mark.spec("G-05", "DL-30")
def test_g05_waits_for_the_credit_score_disclosure(grt):
    _consumer_home_loan_with_a_used_score(grt)
    record_event(grt, APP, "EV-11", by="setup", payload={"decision": "approve"})
    assert _codes(_g05(grt)) == ["DL-30_NOT_MET"]
    send_credit_score_disclosure(grt, APP, method="us_mail", by="u1")
    assert _g05(grt).passed


@pytest.mark.spec("G-05", "DL-30")
def test_g05_counts_a_combined_disclosure_before_approval_was_communicated(grt):
    _consumer_home_loan_with_a_used_score(grt)
    send_credit_score_disclosure(grt, APP, method="us_mail", by="u1")
    record_event(grt, APP, "EV-11", by="setup", payload={"decision": "approve"})
    assert _g05(grt).passed


@pytest.mark.spec("G-05", "DL-30")
def test_g05_waits_for_the_risk_based_pricing_notice(grt):
    _determine(grt, "AR-18", REQUEST, "notice_required")
    record_event(grt, APP, "determinations_changed", by="setup")
    assert _codes(_g05(grt)) == ["DL-30_NOT_MET"]


@pytest.mark.spec("G-05", "DL-34")
@pytest.mark.parametrize("grt", [False], indirect=True, ids=["no_lending_limit_check"])
def test_g05_requires_the_lending_limit_check(grt):
    assert condition_state(grt, APP, "DL-34") == "open"
    assert _codes(_g05(grt)) == ["DL-34_NOT_MET"]
    record_event(grt, APP, "lending_limit_checked", by="setup")
    assert _g05(grt).passed


@pytest.mark.spec("G-05", "DT-1")
def test_g05_an_indeterminate_determination_blocks(grt):
    _determine(grt, "AR-10", APP, "indeterminate")
    assert _codes(_g05(grt)) == ["G05_INDETERMINATE_DETERMINATION"]


@pytest.mark.spec("G-05", "DL-R2")
def test_g05_blocks_before_the_earliest_consummation_date(grt):
    event = record_event(grt, APP, "EV-05", by="setup")
    grt.conn.execute(
        "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status, class,"
        " created_at) VALUES (?, 'DL-02', ?, ?, '2027-03-10', 'open', 'M', 'x')",
        (APP, event.event_id, REQUEST),
    )
    assert _codes(_g05(grt)) == ["G05_BEFORE_EARLIEST_CONSUMMATION_DATE"]
    assert check(grt, "G-05", APP, consummation_date="2027-03-10").passed


@pytest.mark.spec("G-05")
def test_g05_a_duty_with_no_record_blocks(grt):
    _determine(grt, "AR-07", REQUEST, "required", appraisal_copies_required=True)
    assert "DL-13_NOT_MET" in _codes(_g05(grt))


@pytest.mark.spec("G-05", "DL-02", "DL-05")
def test_g05_requires_waiting_period_trigger_events(grt):
    _determine(grt, "AR-04", REQUEST, "covered")
    assert {"DL-02_NOT_MET", "DL-05_NOT_MET"} <= set(_codes(_g05(grt)))
    record_event(grt, APP, "EV-05", by="setup")
    assert "DL-02_NOT_MET" not in _codes(_g05(grt))
    assert "DL-05_NOT_MET" in _codes(_g05(grt))


@pytest.mark.spec("G-05")
def test_g05_a_condition_that_is_open_blocks(grt):
    _determine(grt, "AR-09", REQUEST, "required")
    record_event(grt, APP, "determinations_changed", by="setup")
    assert "DL-24_NOT_MET" in _codes(_g05(grt))
    record_event(grt, APP, "notice_sent:N-04", by="setup")
    record_event(grt, APP, "notice_sent:N-05", by="setup")
    assert _g05(grt).passed


@pytest.mark.spec("G-05", "DL-24")
def test_g05_a_condition_that_is_open_blocks_when_its_row_is_old(grt):
    # The determination changed and no event ran the deadline rows again. The row still says `not_applicable`.
    record_event(grt, APP, "determinations_changed", by="setup")
    grt.conn.execute(
        "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, status, class,"
        " created_at) SELECT ?, 'DL-24', MAX(event_id), ?, 'not_applicable', 'M', 'x' FROM event",
        (APP, APP),
    )
    _determine(grt, "AR-09", REQUEST, "required")
    assert condition_state(grt, APP, "DL-24") == "open"
    assert "DL-24_NOT_MET" in _codes(_g05(grt))


@pytest.mark.spec("G-05")
def test_g05_a_stock_purchase_needs_the_at_risk_disclosure(grt):
    _row(grt, "stock_purchase", "SP1", credit_request_id=REQUEST)
    assert _codes(_g05(grt)) == ["G05_AT_RISK_DISCLOSURE_MISSING"]
    _fact(grt, "stock_purchase", "SP1", "at_risk_disclosure_id", "DOC-1")
    assert _g05(grt).passed


@pytest.mark.spec("G-05")
def test_g05_two_applicants_need_the_joint_intent_evidence(grt):
    _row(grt, "party", "P2")
    _row(grt, "application_party", "AP2", application_id=APP, party_id="P2")
    _fact(grt, "application_party", "AP2", "role", "co_applicant")
    _fact(grt, "application", APP, "received_at", datetime(2027, 1, 5, 15, tzinfo=UTC))
    assert _codes(_g05(grt)) == ["G05_JOINT_INTENT_EVIDENCE_MISSING"]
    _file_signed_joint_intent(grt)
    assert _g05(grt).passed


def _file_signed_joint_intent(rt):
    _fact(
        rt,
        "application",
        APP,
        "joint_intent_evidence",
        {
            "method": "signed_joint_application_form",
            "date": "2027-01-05",
            "applicant_party_ids": ["P1", "P2"],
            "reference": "Joint application form DOC-1",
        },
        source="document",
    )


@pytest.mark.spec("G-05")
def test_g05_an_entity_borrower_needs_the_signing_authority_evidence(grt):
    _fact(grt, "party", "P1", "entity_type", "llc")
    assert _codes(_g05(grt)) == ["G05_SIGNING_AUTHORITY_MISSING"]
    _fact(grt, "application_party", "AP1", "signing_authority_evidence", "DOC-2")
    assert _g05(grt).passed


@pytest.mark.spec("G-05", "004")
def test_g05_legal_entity_needs_signing_evidence_even_without_entity_type(grt):
    _row(grt, "party", "P2")
    _row(grt, "application_party", "AP2", application_id=APP, party_id="P2")
    _fact(grt, "application_party", "AP2", "role", "co_applicant")
    _fact(grt, "party", "P2", "party_kind", "legal_entity")
    _fact(grt, "application", APP, "received_at", datetime(2027, 1, 5, 15, tzinfo=UTC))
    _file_signed_joint_intent(grt)
    assert _codes(_g05(grt)) == ["G05_SIGNING_AUTHORITY_MISSING"]


@pytest.mark.spec("G-05", "201", "IC-3")
def test_g05_the_executed_terms_must_equal_the_approved_terms(grt):
    record_terms(grt, REQUEST, "executed", {**TERMS, "rate": "5.251"}, by="u-closer")
    assert _codes(_g05(grt)) == ["G05_TERMS_DIFFER"]


@pytest.mark.spec("G-05", "201")
def test_g05_missing_executed_terms_block(grt):
    _row(grt, "credit_request", "CR2", application_id=APP)
    _determine(grt, "AR-18", "CR2", "not_applicable", reason="no_consumer_report_used_in_pricing")
    record_terms(grt, "CR2", "approved", TERMS, by="u-appr")
    assert _codes(_g05(grt)) == ["G05_TERMS_MISSING"]


# -- G-06 -----------------------------------------------------------------------------------------


@pytest.mark.spec("G-06", "203")
def test_g06_passes(grt):
    _fact(grt, "application", APP, "status", "consummated", source="system_derived")
    assert _g06(grt).passed


@pytest.mark.spec("G-06")
def test_g06_unknown_disbursement_and_status(grt):
    assert _codes(_g06(grt)) == ["G06_STATUS"]
    assert _codes(check(grt, "G-06", APP, disbursement_id="nope")) == ["G06_DISBURSEMENT_UNKNOWN"]


@pytest.fixture
def consummated(grt):
    _fact(grt, "application", APP, "status", "consummated", source="system_derived")
    return grt


@pytest.mark.spec("G-06")
def test_g06_lien_position_must_be_confirmed(consummated):
    _fact(consummated, "collateral_link", LINK, "lien_position_confirmed", False)
    assert _codes(_g06(consummated)) == ["G06_LIEN_POSITION_NOT_CONFIRMED"]


@pytest.mark.spec("G-06")
def test_g06_a_structure_needs_a_hazard_policy(consummated):
    _fact(consummated, "collateral", COLLATERAL, "has_structure", "Y")
    assert _codes(_g06(consummated)) == ["G06_HAZARD_INSURANCE_MISSING"]
    _row(consummated, "insurance_policy", "IP1", collateral_id=COLLATERAL)
    _fact(consummated, "insurance_policy", "IP1", "coverage_type", "hazard")
    _fact(consummated, "insurance_policy", "IP1", "effective_date", date(2027, 1, 1))
    _fact(consummated, "insurance_policy", "IP1", "expiry_date", date(2027, 2, 28))
    assert _codes(_g06(consummated)) == ["G06_HAZARD_INSURANCE_MISSING"]
    _fact(consummated, "insurance_policy", "IP1", "expiry_date", date(2027, 3, 1))
    assert _g06(consummated).passed


@pytest.mark.spec("G-06", "AR-16")
def test_g06_a_designated_loan_needs_the_flood_policy_in_force(consummated):
    _designate(consummated)
    record_event(consummated, APP, "determinations_changed", by="setup")
    assert "G06_FLOOD_POLICY_NOT_IN_FORCE" in _codes(_g06(consummated))
    for event_type in ("flood_determination_completed", "flood_insurance_in_force", "notice_sent:N-05"):
        record_event(consummated, APP, event_type, by="setup")
    _flood_policy(consummated, "FLOOD", "250000.00", expiry=date(2027, 2, 28))
    _flood_policy(consummated, "HAZARD", "250000.00")
    _fact(consummated, "insurance_policy", "HAZARD", "coverage_type", "hazard")
    assert "G06_FLOOD_POLICY_NOT_IN_FORCE" in _codes(_g06(consummated))
    _fact(consummated, "insurance_policy", "FLOOD", "expiry_date", date(2027, 3, 1))
    assert _g06(consummated).passed


# -- flood coverage at G-05 and G-06 ---------------------------------------------------------------


def _designate(rt, **details):
    rt.conn.execute(
        "INSERT OR IGNORE INTO structure (id, collateral_id, created_at, created_by)"
        " VALUES ('FLOOD-B1', ?, ?, 'setup')",
        (COLLATERAL, rt.clock.now().isoformat()),
    )
    values = {
        "notice_required": False,
        "escrow_required": False,
        "required_coverage": "250000.00",
        "buildings": [
            {
                "building_id": "FLOOD-B1",
                "structure_id": "FLOOD-B1",
                "collateral_id": COLLATERAL,
                "status": "designated_loan",
                "cap": "250000.00",
            }
        ],
        **details,
    }
    _determine(rt, "AR-16", LINK, "designated_loan", **values)


def _flood_policy(rt, policy_id, coverage, *, effective=date(2027, 1, 1), expiry=date(2028, 1, 1)):
    _row(rt, "insurance_policy", policy_id, collateral_id=COLLATERAL)
    if coverage is not None:
        _fact(rt, "insurance_policy", policy_id, "building_coverage", Decimal(coverage))
    _fact(rt, "insurance_policy", policy_id, "effective_date", effective)
    _fact(rt, "insurance_policy", policy_id, "expiry_date", expiry)


def _short(result):
    return [b for b in result.blockers if b.code.endswith("_FLOOD_COVERAGE_SHORT")]


@pytest.fixture(params=["G-05", "G-06"])
def flood_gate(request, consummated):
    """A designated loan with 250,000 required coverage, and the check of one of the two gates."""
    _designate(consummated)
    run = _g05 if request.param == "G-05" else _g06
    return consummated, lambda: _short(run(consummated)), f"{request.param.replace('-', '')}_FLOOD_COVERAGE_SHORT"


@pytest.mark.spec("G-05", "G-06", "AR-16")
def test_a_short_flood_policy_blocks_and_names_both_amounts(flood_gate):
    rt, short, code = flood_gate
    _flood_policy(rt, "F1", "150000.00")
    (found,) = short()
    assert (found.code, found.spec_id) == (code, "AR-16")
    assert "250000.00" in found.text
    assert "150000.00" in found.text


@pytest.mark.spec("G-05", "G-06", "AR-16")
def test_a_full_flood_policy_does_not_block(flood_gate):
    rt, short, _ = flood_gate
    _flood_policy(rt, "F1", "250000.00")
    assert short() == []


@pytest.mark.spec("G-05", "G-06", "AR-16")
def test_the_flood_policies_in_force_add_up(flood_gate):
    rt, short, _ = flood_gate
    _flood_policy(rt, "F1", "150000.00")
    _flood_policy(rt, "F2", "100000.00")
    assert short() == []


@pytest.mark.parametrize(
    "dates",
    [{"expiry": date(2027, 2, 28)}, {"effective": date(2027, 3, 2)}],
    ids=["expired", "not_yet_effective"],
)
@pytest.mark.spec("G-05", "G-06", "AR-16")
def test_a_flood_policy_that_is_not_in_force_does_not_count(flood_gate, dates):
    rt, short, _ = flood_gate
    _flood_policy(rt, "F1", "250000.00", **dates)
    (found,) = short()
    assert "0.00" in found.text


@pytest.mark.spec("G-05", "G-06", "AR-16")
def test_a_hazard_policy_and_a_policy_with_no_amount_do_not_count(flood_gate):
    rt, short, _ = flood_gate
    _flood_policy(rt, "H1", "250000.00")
    _fact(rt, "insurance_policy", "H1", "coverage_type", "hazard")
    _flood_policy(rt, "F1", None)
    assert len(short()) == 1


@pytest.mark.spec("G-05", "G-06", "AR-16", "DT-1")
def test_a_designated_loan_with_no_required_amount_blocks(flood_gate):
    rt, short, _ = flood_gate
    _designate(rt, required_coverage="")
    _flood_policy(rt, "F1", "250000.00")
    assert len(short()) == 1


def _supported_capital_determination(rt):
    from los.rules.base import RuleContext, evaluate
    from los.rules.sources import DatabaseSource

    _row(rt, "valuation", "V1", collateral_id=COLLATERAL)
    _row(rt, "document", "D1")
    record_event(rt, APP, "application_document_recorded", by="setup", payload={"document_id": "D1"})
    for key, value in {
        "collateral_type": "commercial_real_estate",
        "residential_units": 0,
        "agricultural_land": "N",
        "income_producing": "N",
    }.items():
        _fact(rt, "collateral", COLLATERAL, key, value)
    for key, value in {
        "valuation_kind": "appraisal",
        "value_basis": "as_completed",
        "relied_on_for_decision": True,
        "credential": "state_certified",
        "completed_at": rt.clock.now(),
        "value": Decimal("4000000"),
    }.items():
        _fact(rt, "valuation", "V1", key, value)
    for key, value in {
        "requested_amount": Decimal("2000000"),
        "adc_for_income_producing_property": "Y",
        "as_completed_value": Decimal("4000000"),
        "borrower_contributed_capital": Decimal("600000"),
        "ltv_within_supervisory_limit": "Y",
        "contribution_before_first_advance": "Y",
        "capital_retention_required_by_contract": "Y",
    }.items():
        _fact(rt, "credit_request", REQUEST, key, value)
    today = rt.clock.today().isoformat()
    evidence = {
        "application_id": APP,
        "credit_request_id": REQUEST,
        "collateral_id": COLLATERAL,
        "valuation_id": "V1",
        "appraisal_for_extension": True,
        "project_category": "commercial_construction",
        "lien_basis": "all_senior_and_subject_liens",
        "loan_amount": "2000000",
        "total_liens": "2000000",
        "appraised_value": "4000000",
        "as_of_date": today,
        "attested_by": "setup",
        "document_id": "D1",
    }
    rt.store.set(
        "credit_request",
        REQUEST,
        "hvcre_capital_evidence",
        evidence,
        source="document",
        collected_by="setup",
        as_of_date=today,
        supporting_document_id="D1",
        change_reason="test",
    )
    _determine(rt, "AR-01", REQUEST, "business_commercial")
    result = evaluate("AR-19", RuleContext(DatabaseSource(rt.conn, rt.catalog, rt.params), rt.clock.today()), REQUEST)
    assert result.outcome == "not_hvcre", result
    assert result.details["exclusion"] == "contributed_capital"
    _determine(rt, "AR-19", REQUEST, result.outcome, **result.details)
    rt.conn.execute("UPDATE determination SET rule_version = '2' WHERE rule_id = 'AR-19' AND superseded_at IS NULL")


@pytest.mark.parametrize("exclusion", ["agricultural_land", "contributed_capital"])
def test_g06_legacy_exclusions_require_reevaluation(consummated, exclusion):
    _determine(consummated, "AR-19", REQUEST, "not_hvcre", exclusion=exclusion)
    _fact(consummated, "credit_request", REQUEST, "contribution_before_first_advance", "Y")
    assert "G06_AR19_REEVALUATION_REQUIRED" in _codes(_g06(consummated))


@pytest.mark.spec("G-06", "AR-19")
def test_g06_contributed_capital_must_be_verified_before_a_non_nominal_advance(consummated):
    _supported_capital_determination(consummated)
    _fact(consummated, "credit_request", REQUEST, "contribution_before_first_advance", "N")
    assert _codes(_g06(consummated)) == ["G06_CONTRIBUTED_CAPITAL_NOT_VERIFIED"]
    _fact(consummated, "credit_request", REQUEST, "contribution_before_first_advance", "Y")
    assert _g06(consummated).passed


@pytest.mark.spec("G-06", "AR-19")
def test_g06_a_nominal_advance_needs_no_verified_capital(consummated):
    _supported_capital_determination(consummated)
    _fact(consummated, "credit_request", REQUEST, "contribution_before_first_advance", "N")
    _fact(consummated, "disbursement", DISBURSEMENT, "nominal", True)
    assert _g06(consummated).passed


@pytest.mark.spec("G-06", "DT-1")
def test_g06_a_missing_ar19_determination_blocks(consummated):
    consummated.conn.execute("UPDATE determination SET superseded_at = 'x' WHERE rule_id = 'AR-19'")
    assert _codes(_g06(consummated)) == ["AR-19_MISSING"]


@pytest.mark.spec("G-06", "203")
def test_g06_the_payee_must_be_verified_and_the_disbursement_authorized(consummated):
    _row(consummated, "disbursement", "DB2", loan_id=LOAN)
    result = check(consummated, "G-06", APP, disbursement_id="DB2", released_by="u-rel")
    assert _codes(result) == ["G06_NOT_AUTHORIZED", "G06_PAYEE_NOT_VERIFIED"]


@pytest.mark.spec("G-06", "203", "IC-2")
def test_g06_the_authorizer_can_not_release_even_with_a_control(consummated):
    assert _codes(_g06(consummated, releaser="u-auth")) == ["G06_AUTHORIZER_IS_RELEASER"]
    consummated.conn.execute("INSERT INTO app_user (user_id, display_name, roles) VALUES ('u-boss', 'u-boss', '[]')")
    record_compensating_control(
        consummated,
        APP,
        AUTHORIZE_VS_RELEASE,
        reason="small office",
        approved_by="u-boss",
        first_users=["u-auth"],
        second_user="u-auth",
    )
    assert _codes(_g06(consummated, releaser="u-auth")) == ["G06_AUTHORIZER_IS_RELEASER"]


@pytest.mark.spec("G-06", "203")
def test_g06_the_user_who_last_changed_the_payee_can_not_release(consummated):
    _fact(consummated, "disbursement", DISBURSEMENT, "payee", "Other Payee", by="u-rel")
    assert _codes(_g06(consummated)) == ["G06_PAYEE_CHANGER_IS_RELEASER"]


# -- G-07 -----------------------------------------------------------------------------------------


def _ready_to_book(rt):
    _determine(rt, "AR-14", REQUEST, "not_ybs", scope_status="included", young=False, beginning=False, small=False)
    record_terms(rt, REQUEST, "booked", TERMS, by="u-closer")
    _fact(rt, "loan", LOAN, "gl_account_map", {"loan": "1100"})
    _fact(rt, "loan", LOAN, "call_report_category", "RC-C 4")
    _fact(rt, "loan", LOAN, "risk_weight", "100")
    _fact(rt, "loan", LOAN, "cecl_segment", "farm_real_estate")
    for flag in ("ybs_young", "ybs_beginning", "ybs_small"):
        _fact(rt, "loan", LOAN, flag, False)


@pytest.mark.spec("G-07", "202")
def test_g07_passes(grt):
    _ready_to_book(grt)
    assert _g07(grt).passed


@pytest.mark.spec("G-07")
def test_g07_unknown_loan(grt):
    assert _codes(check(grt, "G-07", APP, loan_id="nope")) == ["G07_LOAN_UNKNOWN"]


@pytest.mark.spec("G-07", "202", "IC-3")
def test_g07_one_basis_point_of_rate_blocks(grt):
    _ready_to_book(grt)
    record_terms(grt, REQUEST, "booked", {**TERMS, "rate": "5.260"}, by="u-closer")
    assert _codes(_g07(grt)) == ["G07_TERMS_DIFFER"]


@pytest.mark.spec("G-07", "202")
def test_g07_each_field_of_the_terms_counts(grt):
    _ready_to_book(grt)
    for field, value in [
        ("amount", "399999.99"),
        ("maturity_date", "2037-03-02"),
        ("first_payment_date", "2027-04-02"),
        ("accrual_basis", "actual_360"),
        ("payment_amount", "2500.01"),
        ("payment_frequency", "quarterly"),
    ]:
        record_terms(grt, REQUEST, "booked", {**TERMS, field: value}, by="u-closer")
        assert _codes(_g07(grt)) == ["G07_TERMS_DIFFER"], field
    record_terms(grt, REQUEST, "booked", TERMS, by="u-closer")
    assert _g07(grt).passed


@pytest.mark.spec("G-07")
def test_g07_missing_terms_and_facts_block(grt):
    assert _codes(_g07(grt)) == [
        "G07_CALL_REPORT_CATEGORY_MISSING",
        "G07_CECL_SEGMENT_MISSING",
        "G07_GL_ACCOUNT_MAP_MISSING",
        "G07_RISK_WEIGHT_MISSING",
        "G07_TERMS_MISSING",
        "G07_YBS_FLAGS_MISSING",
    ]


@pytest.mark.spec("G-07", "103")
def test_g07_blocks_when_a_snapshot_exists(grt):
    _ready_to_book(grt)
    grt.conn.execute(
        "INSERT INTO origination_snapshot (loan_id, written_at, written_by, content) VALUES (?, 'x', 'u', '{}')",
        (LOAN,),
    )
    assert _codes(_g07(grt)) == ["G07_SNAPSHOT_EXISTS"]


@pytest.mark.spec("G-05", "DL-14")
def test_valuation_copy_waiver_is_date_and_evidence_specific(grt):
    from datetime import datetime

    from los.workflow.gates.valuation_copy import valuation_copy_status

    def event(kind, day, **payload):
        return record_event(grt, APP, kind, by="setup", occurred_at=datetime(2027, 3, day, tzinfo=UTC), payload=payload)

    version = event("EV-08", 1, valuation_id="V1")
    from los.notices.send import record_electronic_evidence

    def electronic(kind, day, **evidence):
        record_electronic_evidence(
            grt, APP, "P1", kind, datetime(2027, 2, day, tzinfo=UTC), {"reference": "Synthetic", **evidence}, by="setup"
        )

    electronic("agreement", 20)
    electronic(
        "delivery",
        21,
        notice_id="appraisal_copy",
        retainable=True,
        form="pdf",
        valuation_id="V1",
        version_event_id=version.event_id,
    )
    electronic(
        "consumer_consent",
        23,
        disclosures_at="2027-02-21T00:00:00+00:00",
        hardware_statement_at="2027-02-22T00:00:00+00:00",
        confirmation_at="2027-02-24T00:00:00+00:00",
        affirmative=True,
        electronic_confirmation=True,
        access_demonstrated=True,
        required_statement_complete=True,
        hardware_statement_complete=True,
        notice_ids=["appraisal_copy"],
        form="pdf",
    )
    event(
        "appraisal_copy_delivered",
        9,
        valuation_id="V1",
        version_event_id=version.event_id,
        recipient_party_id="P1",
        method="electronic",
        received_at="2027-03-09",
        receipt_evidence="receipt",
    )
    event("appraisal_copy_waiver", 9, applicant_party_id="P1", form="written", affirmative=True, evidence="signed")
    assert not valuation_copy_status(grt, APP, date(2027, 3, 10))[0]
    event("appraisal_copy_waiver", 2, applicant_party_id="other", form="written", affirmative=True, evidence="signed")
    event("appraisal_copy_waiver", 2, applicant_party_id="P1", form="written", affirmative=True, evidence="")
    assert not valuation_copy_status(grt, APP, date(2027, 3, 10))[0]
    event("appraisal_copy_waiver", 2, applicant_party_id="P1", form="written", affirmative=True, evidence="signed")
    assert valuation_copy_status(grt, APP, date(2027, 3, 10))[0]
    assert not valuation_copy_status(grt, APP, date(2027, 3, 8))[0]


@pytest.mark.spec("G-05", "DL-14")
def test_valuation_copy_clerical_revision_and_mail_presumption(grt):
    from datetime import datetime

    from los.workflow.gates.valuation_copy import valuation_copy_status

    def event(kind, day, **payload):
        return record_event(
            grt, APP, kind, by="setup", occurred_at=datetime(2027, 3, day, 12, tzinfo=UTC), payload=payload
        )

    old = event("EV-08", 1, valuation_id="V1")
    event(
        "appraisal_copy_delivered",
        1,
        valuation_id="V1",
        version_event_id=old.event_id,
        recipient_party_id="P1",
        method="us_mail",
    )
    new = event("EV-08", 8, valuation_id="V1")
    event(
        "appraisal_copy_waiver",
        9,
        applicant_party_id="P1",
        form="oral",
        affirmative=True,
        evidence="recorded",
        version_event_id=new.event_id,
    )
    event(
        "appraisal_copy_delivered",
        9,
        valuation_id="V1",
        version_event_id=new.event_id,
        recipient_party_id="P1",
        method="in_person",
        prior_version_event_id=old.event_id,
        revision_description="Corrected typo",
        no_value_calculation_method_impact=True,
    )
    assert valuation_copy_status(grt, APP, date(2027, 3, 10))[0]
    assert not valuation_copy_status(grt, APP, date(2027, 3, 8))[0]


@pytest.mark.spec("G-05", "DL-14", "DL-16")
def test_valuation_waiver_does_not_remove_hpml_wait(grt):
    from datetime import datetime

    _determine(grt, "AR-07", REQUEST, "required", appraisal_copies_required=True)
    _determine(grt, "AR-05", REQUEST, "hpml", appraisal_required=True, escrow_required=False)
    record_event(grt, APP, "determinations_changed", by="setup")
    version = record_event(
        grt, APP, "EV-08", by="setup", occurred_at=datetime(2027, 3, 1, 12, tzinfo=UTC), payload={"valuation_id": "V1"}
    )
    record_event(
        grt,
        APP,
        "appraisal_copy_waiver",
        by="setup",
        occurred_at=datetime(2027, 3, 2, 12, tzinfo=UTC),
        payload={"applicant_party_id": "P1", "form": "written", "affirmative": True, "evidence": "signed"},
    )
    record_event(
        grt,
        APP,
        "appraisal_copy_delivered",
        by="setup",
        occurred_at=datetime(2027, 3, 9, 12, tzinfo=UTC),
        payload={
            "valuation_id": "V1",
            "version_event_id": version.event_id,
            "recipient_party_id": "P1",
            "method": "in_person",
        },
    )
    codes = _codes(check(grt, "G-05", APP, consummation_date=date(2027, 3, 10)))
    assert "DL-14_NOT_MET" not in codes
    assert "DL-16_NOT_MET" in codes


@pytest.mark.spec("G-05", "DL-14")
@pytest.mark.parametrize("prior_method,impact", [("electronic", True), ("in_person", False)])
def test_valuation_late_waiver_needs_timely_prior_receipt_and_clerical_change(grt, prior_method, impact):
    from datetime import datetime

    from los.workflow.gates.valuation_copy import valuation_copy_status

    def event(kind, day, **payload):
        return record_event(
            grt, APP, kind, by="setup", occurred_at=datetime(2027, 3, day, 12, tzinfo=UTC), payload=payload
        )

    old = event("EV-08", 1, valuation_id="V1")
    event(
        "appraisal_copy_delivered",
        1,
        valuation_id="V1",
        version_event_id=old.event_id,
        recipient_party_id="P1",
        method=prior_method,
    )
    new = event("EV-08", 8, valuation_id="V1")
    event(
        "appraisal_copy_waiver",
        9,
        applicant_party_id="P1",
        form="oral",
        affirmative=True,
        evidence="recorded",
        version_event_id=new.event_id,
    )
    event(
        "appraisal_copy_delivered",
        9,
        valuation_id="V1",
        version_event_id=new.event_id,
        recipient_party_id="P1",
        method="in_person",
        prior_version_event_id=old.event_id,
        revision_description="Revision",
        no_value_calculation_method_impact=impact,
    )
    assert not valuation_copy_status(grt, APP, date(2027, 3, 10))[0]


@pytest.mark.spec("G-05", "DL-14")
def test_late_waiver_must_name_clerical_version(grt):
    from datetime import datetime

    from los.workflow.gates.valuation_copy import valuation_copy_status

    def event(kind, day, **payload):
        return record_event(
            grt, APP, kind, by="setup", occurred_at=datetime(2027, 3, day, 12, tzinfo=UTC), payload=payload
        )

    old = event("EV-08", 1, valuation_id="V1")
    event(
        "appraisal_copy_delivered",
        1,
        valuation_id="V1",
        version_event_id=old.event_id,
        recipient_party_id="P1",
        method="in_person",
    )
    new = event("EV-08", 8, valuation_id="V1")
    event(
        "appraisal_copy_delivered",
        9,
        valuation_id="V1",
        version_event_id=new.event_id,
        recipient_party_id="P1",
        method="in_person",
        prior_version_event_id=old.event_id,
        revision_description="Typo",
        no_value_calculation_method_impact=True,
    )
    event("appraisal_copy_waiver", 9, applicant_party_id="P1", form="written", affirmative=True, evidence="signed")
    assert not valuation_copy_status(grt, APP, date(2027, 3, 10))[0]
    event(
        "appraisal_copy_waiver",
        9,
        applicant_party_id="P1",
        form="written",
        affirmative=True,
        evidence="signed",
        version_event_id=new.event_id,
    )
    assert valuation_copy_status(grt, APP, date(2027, 3, 10))[0]


@pytest.mark.spec("G-05", "DL-14")
def test_valuation_primary_overrides_designated_secondary(grt):
    from datetime import datetime

    from los.workflow.gates.valuation_copy import valuation_copy_status

    _row(grt, "party", "P2")
    _row(grt, "application_party", "AP2", application_id=APP, party_id="P2")
    _fact(grt, "application_party", "AP2", "role", "co_applicant")
    _fact(grt, "application", APP, "notice_recipient_party_id", "P2")
    version = record_event(
        grt, APP, "EV-08", by="setup", occurred_at=datetime(2027, 3, 1, 12, tzinfo=UTC), payload={"valuation_id": "V1"}
    )
    record_event(
        grt,
        APP,
        "appraisal_copy_waiver",
        by="setup",
        occurred_at=datetime(2027, 3, 2, 12, tzinfo=UTC),
        payload={"applicant_party_id": "P2", "form": "written", "affirmative": True, "evidence": "signed"},
    )
    record_event(
        grt,
        APP,
        "appraisal_copy_delivered",
        by="setup",
        occurred_at=datetime(2027, 3, 9, 12, tzinfo=UTC),
        payload={
            "valuation_id": "V1",
            "version_event_id": version.event_id,
            "recipient_party_id": "P2",
            "method": "in_person",
        },
    )
    assert not valuation_copy_status(grt, APP, date(2027, 3, 10))[0]


@pytest.mark.spec("G-05", "DL-14")
def test_valuation_wait_blocker_uses_receipt_and_waiver_can_clear_it(grt):
    from datetime import datetime

    _determine(grt, "AR-07", REQUEST, "required", appraisal_copies_required=True)
    record_event(grt, APP, "determinations_changed", by="setup")
    version = record_event(
        grt, APP, "EV-08", by="setup", occurred_at=datetime(2027, 3, 1, 12, tzinfo=UTC), payload={"valuation_id": "V1"}
    )
    record_event(
        grt,
        APP,
        "appraisal_copy_delivered",
        by="setup",
        occurred_at=datetime(2027, 3, 5, 12, tzinfo=UTC),
        payload={
            "valuation_id": "V1",
            "version_event_id": version.event_id,
            "recipient_party_id": "P1",
            "method": "us_mail",
        },
    )
    result = check(grt, "G-05", APP, consummation_date=date(2027, 3, 10))
    waits = [b for b in result.blockers if b.code == "G05_BEFORE_EARLIEST_CONSUMMATION_DATE"]
    assert len(waits) == 1 and "2027-03-15" in waits[0].text
    assert "DL-14_NOT_MET" not in _codes(result)
    record_event(
        grt,
        APP,
        "appraisal_copy_waiver",
        by="setup",
        occurred_at=datetime(2027, 3, 2, 12, tzinfo=UTC),
        payload={"applicant_party_id": "P1", "form": "written", "affirmative": True, "evidence": "signed"},
    )
    assert "G05_BEFORE_EARLIEST_CONSUMMATION_DATE" not in _codes(
        check(grt, "G-05", APP, consummation_date=date(2027, 3, 10))
    )


@pytest.mark.spec("G-07", "AR-14")
def test_ybs_g07_unresolved_blocks_even_with_stale_loan_flags(grt):
    _ready_to_book(grt)
    _determine(grt, "AR-14", REQUEST, "indeterminate", young=True, beginning=False, small=True)
    result = _g07(grt)
    assert not result.passed
    assert any("YBS" in item.text or "AR-14" in item.text for item in result.blockers)


@pytest.mark.spec("G-07", "AR-14")
def test_ybs_g07_unresolved_scope_cannot_be_overridden_by_a_generic_decision(grt):
    _ready_to_book(grt)
    _determine(grt, "AR-14", REQUEST, "indeterminate", young=True, beginning=False, small=True)
    row = grt.conn.execute(
        "SELECT determination_id FROM determination WHERE rule_id = 'AR-14' AND subject_id = ? "
        "AND superseded_at IS NULL",
        (REQUEST,),
    ).fetchone()
    grt.conn.execute(
        "INSERT INTO determination_override (determination_id, outcome, reason, requested_by, approved_by, authority, "
        "approved_at) VALUES (?, 'not_applicable', 'Review', 'requester', 'approver', 'policy', '2027-03-01')",
        (row[0],),
    )
    result = _g07(grt)
    assert not result.passed
    assert any("YBS" in item.text or "AR-14" in item.text for item in result.blockers)


@pytest.mark.spec("G-05", "AR-14")
def test_ybs_g05_unresolved_actual_scope_not_cured_by_override(grt):
    _determine(grt, "AR-14", REQUEST, "indeterminate", scope_status="unresolved")
    row = grt.conn.execute(
        "SELECT determination_id FROM determination WHERE rule_id = 'AR-14' AND subject_id = ? "
        "AND superseded_at IS NULL",
        (REQUEST,),
    ).fetchone()
    grt.conn.execute(
        "INSERT INTO determination_override (determination_id, outcome, reason, requested_by, approved_by, authority, "
        "approved_at) VALUES (?, 'not_applicable', 'Review', 'requester', 'approver', 'policy', '2027-03-01')",
        (row[0],),
    )
    result = _g05(grt)
    assert any(item.code == "G05_INDETERMINATE_DETERMINATION" and item.spec_id == "AR-14" for item in result.blockers)


@pytest.mark.spec("G-05", "AR-11")
def test_g05_holds_processing_scope_that_changed_after_offer(grt):
    from tests.rules.test_ar11 import context, run

    case = (("agricultural", "processing_marketing", "100000.00"),)
    failed = run(context(allocations=case, processing_throughput="N"))
    _determine(grt, "AR-11", APP, failed.outcome, **failed.details)
    assert "G05_AR11_OUTSIDE_SCOPE" in _codes(_g05(grt))
    valid = run(context(allocations=case, processing_throughput="Y"))
    _determine(grt, "AR-11", APP, valid.outcome, **valid.details)
    assert _g05(grt).passed


@pytest.mark.spec("G-05", "AR-11")
def test_g05_reads_changed_processing_fact_without_rerunning_rule(grt):
    _row(grt, "purpose_allocation", "PA-PM", credit_request_id=REQUEST)
    _fact(grt, "purpose_allocation", "PA-PM", "use_of_proceeds", "processing_marketing")
    _fact(grt, "purpose_allocation", "PA-PM", "borrower_regularly_produces_throughput", "Y")
    _determine(grt, "AR-11", APP, "full_time", purpose_allocation_ids_outside_scope=[])
    assert _g05(grt).passed
    _fact(grt, "purpose_allocation", "PA-PM", "borrower_regularly_produces_throughput", "N")
    assert "G05_AR11_OUTSIDE_SCOPE" in _codes(_g05(grt))
