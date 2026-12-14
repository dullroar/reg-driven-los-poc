"""HPML closing must resolve the second appraisal for each credit request."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest

from los.deadlines.engine import _rules, applies
from los.workflow.events import record_event
from tests.workflow.test_gates_g05_g07 import (
    APP,
    COLLATERAL,
    REQUEST,
    TERMS,
    _codes,
    _determine,
    _fact,
    _g05,
    _real_non_hpml,
    _row,
    grt,  # noqa: F401
)


def test_actual_hpml_principal_version_matches_executed_terms(grt):  # noqa: F811
    from los.rules import determinations

    actual = determinations.current(grt.conn, "AR-05", REQUEST)
    fact = grt.store.get("credit_request", REQUEST, "requested_amount")
    assert actual.facts_read[f"credit_request:{REQUEST}:requested_amount"] == str(fact.fact_id)
    assert "G05_HPML_PRINCIPAL_REVIEW" not in _codes(_g05(grt))


def test_new_candidate_and_executed_amount_do_not_reuse_old_determination(grt):  # noqa: F811
    from los.rules.engine import run_rules
    from los.workflow.terms import record_terms

    _fact(grt, "credit_request", REQUEST, "requested_amount", Decimal("450000.00"))
    record_terms(grt, REQUEST, "executed", {**TERMS, "amount": "450000.00"}, by="u-closer")
    assert "G05_HPML_PRINCIPAL_REVIEW" in _codes(_g05(grt))
    run_rules(grt, APP, only=("AR-05", REQUEST))
    assert "G05_HPML_PRINCIPAL_REVIEW" not in _codes(_g05(grt))


def test_hpml_new_higher_priority_principal_needs_new_determination(grt):  # noqa: F811
    _fact(grt, "credit_request", REQUEST, "note_amount", Decimal("400000.00"))
    assert "G05_HPML_PRINCIPAL_REVIEW" in _codes(_g05(grt))


def test_hpml_returning_to_same_amount_does_not_reuse_old_fact_version(grt):  # noqa: F811
    _fact(grt, "credit_request", REQUEST, "requested_amount", Decimal("450000.00"))
    _fact(grt, "credit_request", REQUEST, "requested_amount", Decimal("400000.00"))
    assert "G05_HPML_PRINCIPAL_REVIEW" in _codes(_g05(grt))


def test_hpml_changed_executed_amount_is_not_the_determined_principal(grt):  # noqa: F811
    from los.workflow.terms import record_terms

    record_terms(grt, REQUEST, "executed", {**TERMS, "amount": "450000.00"}, by="u-closer")
    assert "G05_HPML_PRINCIPAL_REVIEW" in _codes(_g05(grt))


def test_legacy_label_without_principal_or_lien_proof_is_held(grt):  # noqa: F811
    _determine(grt, "AR-05", REQUEST, "not_hpml")
    assert "G05_HPML_PRINCIPAL_REVIEW" in _codes(_g05(grt))


def test_hpml_executed_terms_cannot_be_borrowed_from_another_request(grt):  # noqa: F811
    _row(grt, "credit_request", "CR2", application_id=APP)
    _row(grt, "collateral", "COL2")
    _row(grt, "collateral_link", "CL2", credit_request_id="CR2", collateral_id="COL2")
    _real_non_hpml(grt, "CR2", "CL2", "COL2")
    # CR1 has executed terms, but CR2 has no executed record of its own.
    assert "G05_HPML_PRINCIPAL_REVIEW" in _codes(_g05(grt))


def test_future_executed_terms_do_not_override_current_closing_evidence(grt):  # noqa: F811
    from los.workflow.terms import record_terms

    original = grt.clock.now()
    grt.clock.advance(hours=2)
    record_terms(grt, REQUEST, "executed", TERMS, by="u-closer")
    grt.clock.set(original)
    assert "G05_HPML_PRINCIPAL_REVIEW" in _codes(_g05(grt))


def test_later_same_day_terms_do_not_satisfy_an_earlier_actual_closing(grt):  # noqa: F811
    from los.workflow.terms import record_terms

    closing = grt.clock.now() + timedelta(hours=1)
    grt.clock.advance(hours=2)
    record_terms(grt, REQUEST, "executed", TERMS, by="u-closer")
    assert "G05_HPML_PRINCIPAL_REVIEW" in _codes(_g05(grt, consummation_at=closing))


def test_subordinate_result_proves_amount_does_not_control_classification(grt):  # noqa: F811
    from los.rules import determinations
    from los.rules.engine import run_rules

    _fact(grt, "collateral_link", "CL1", "lien_position", 2)
    run_rules(grt, APP, only=("AR-05", REQUEST))
    actual = determinations.current(grt.conn, "AR-05", REQUEST)
    assert actual.outcome == "not_hpml"
    assert f"credit_request:{REQUEST}:requested_amount" not in actual.facts_read
    assert "G05_HPML_PRINCIPAL_REVIEW" not in _codes(_g05(grt))
    _fact(grt, "collateral_link", "CL1", "lien_position", 1)
    assert "G05_HPML_PRINCIPAL_REVIEW" in _codes(_g05(grt))


def _hpml(rt, request=REQUEST, collateral=COLLATERAL, *, status="pending"):
    _determine(
        rt,
        "AR-05",
        request,
        "hpml",
        escrow_required=True,
        appraisal_required=True,
        principal_dwelling_collateral_id=collateral,
        second_appraisal_status=status,
        second_appraisal_required=None if status == "pending" else status == "required",
    )


@pytest.mark.parametrize("previous", ["not_hpml", "hpml"])
@pytest.mark.parametrize("new_duty", [True, None])
def test_later_disclosure_trigger_requires_proved_duty(grt, monkeypatch, previous, new_duty):  # noqa: F811
    import los.workflow.events as event_module
    from los.deadlines.notice_clocks import hpml_later_trigger

    _determine(grt, "AR-05", REQUEST, previous, appraisal_required=False)
    old_id = grt.conn.execute("SELECT max(determination_id) FROM determination").fetchone()[0]
    when = grt.clock.now()
    trigger = SimpleNamespace(occurred_at=when + timedelta(hours=1))
    _determine(grt, "AR-05", REQUEST, "hpml", appraisal_required=new_duty)
    new_id = grt.conn.execute("SELECT max(determination_id) FROM determination").fetchone()[0]
    later_at = when + timedelta(hours=2)
    grt.conn.execute(
        "UPDATE determination SET evaluated_at = ? WHERE determination_id = ?", (later_at.isoformat(), new_id)
    )
    event = SimpleNamespace(
        occurred_at=later_at,
        payload={
            "hpml_history": [
                {
                    "request_id": REQUEST,
                    "determination_id": new_id,
                    "previous_determination_id": old_id,
                    "previous_outcome": previous,
                    "outcome": "hpml",
                    "appraisal_required": new_duty,
                }
            ]
        },
    )
    monkeypatch.setattr(event_module, "events_of", lambda *args: [event])
    assert hpml_later_trigger(grt, APP, trigger) is (event if new_duty is True else None)


def test_actual_rule_runner_links_event_to_both_determinations(grt):  # noqa: F811
    from los.rules.engine import run_rules
    from los.workflow.events import events_of

    old_id = grt.conn.execute(
        "SELECT determination_id FROM determination WHERE rule_id='AR-05' AND subject_id=? AND superseded_at IS NULL",
        (REQUEST,),
    ).fetchone()[0]
    _fact(grt, "credit_request", REQUEST, "requested_amount", Decimal("400001.00"))
    changes = run_rules(grt, APP, only=("AR-05", REQUEST))
    assert changes and changes[0][0:2] == ("AR-05", REQUEST)
    event = events_of(grt, APP, "determinations_changed")[-1]
    history = event.payload["hpml_history"][0]
    assert history["previous_determination_id"] == old_id
    assert history["request_id"] == REQUEST
    current_id = grt.conn.execute(
        "SELECT determination_id FROM determination WHERE rule_id='AR-05' AND subject_id=? AND superseded_at IS NULL",
        (REQUEST,),
    ).fetchone()[0]
    assert history["determination_id"] == current_id
    assert event.payload["changes"] == [
        {"rule_id": rule, "subject_id": subject, "old": old, "new": new} for rule, subject, old, new in changes
    ]


def test_comparable_apor_checks_actual_product_and_source_table(grt):  # noqa: F811
    from decimal import Decimal

    from los.rules.sources import DatabaseSource

    grt.conn.execute("DELETE FROM apor")
    grt.conn.execute(
        "INSERT INTO apor (table_date, rate_type, term_years, apor) VALUES ('2027-02-25', 'fixed', 30, '5.75')"
    )
    grt.conn.execute(
        "INSERT INTO apor (table_date, rate_type, term_years, apor) VALUES ('2027-02-25', 'fixed', 15, '5.50')"
    )
    source = DatabaseSource(grt.conn, grt.catalog, grt.params)
    args = ("fixed", 360, date(2027, 3, 1), 30, date(2027, 2, 25), Decimal("5.75"))
    assert source.hpml_apor_matches(*args)
    assert not source.hpml_apor_matches("fixed", 360, date(2027, 3, 1), 15, date(2027, 2, 25), Decimal("5.50"))
    assert not source.hpml_apor_matches("adjustable", *args[1:])


def _valuation(rt, valuation, appraiser, *, collateral=COLLATERAL, completed=datetime(2027, 2, 15, tzinfo=UTC)):
    if rt.conn.execute("SELECT 1 FROM party WHERE id = ?", (appraiser,)).fetchone() is None:
        _row(rt, "party", appraiser)
    _row(rt, "valuation", valuation, collateral_id=collateral)
    for attr, value in {
        "valuation_kind": "appraisal",
        "evaluator_party_id": appraiser,
        "credential": "state_licensed",
        "interior_inspection": "Y",
        "completed_at": completed,
    }.items():
        _fact(rt, "valuation", valuation, attr, value)
    record_event(rt, APP, "EV-08", by="setup", occurred_at=completed, payload={"valuation_id": valuation})


@pytest.mark.spec("AT-23", "AR-05", "G-05", "DL-17")
def test_hpml_pending_blocks_closing_even_after_non_hpml_override(grt):  # noqa: F811
    _hpml(grt)
    determination = grt.conn.execute(
        "SELECT determination_id FROM determination WHERE rule_id = 'AR-05' AND subject_id = ? "
        "AND superseded_at IS NULL",
        (REQUEST,),
    ).fetchone()["determination_id"]
    grt.conn.execute(
        "INSERT INTO determination_override (determination_id, outcome, reason, requested_by, "
        "approved_by, approved_at) "
        "VALUES (?, 'not_hpml', 'review', 'requester', 'reviewer', ?)",
        (determination, grt.clock.now().isoformat()),
    )
    result = _g05(grt)
    assert any(b.code == "G05_HPML_SECOND_APPRAISAL_PENDING" and REQUEST in b.text for b in result.blockers)
    rules = _rules(grt)
    assert applies(grt, APP, next(rule for rule in rules if rule.spec_id == "DL-17"))
    assert applies(grt, APP, next(rule for rule in rules if rule.spec_id == "DL-16"))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_required_two_distinct_qualified_appraisals_for_request_collateral(grt):  # noqa: F811
    _hpml(grt, status="required")
    _valuation(grt, "V1", "APPRAISER1")
    record_event(
        grt, APP, "EV-08", by="setup", occurred_at=datetime(2027, 2, 16, tzinfo=UTC), payload={"valuation_id": "V1"}
    )
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
    _valuation(grt, "V2", "APPRAISER1")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
    _row(grt, "party", "APPRAISER2")
    _fact(grt, "valuation", "V2", "evaluator_party_id", "APPRAISER2")
    _fact(grt, "valuation", "V2", "credential", "qualified_internal")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
    _fact(grt, "valuation", "V2", "credential", "state_certified")
    _fact(grt, "valuation", "V2", "credential_expiry", date(2027, 1, 1))
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))
    _fact(grt, "valuation", "V2", "credential_expiry", date(2028, 1, 1))
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" not in _codes(_g05(grt))
    record_event(
        grt, APP, "EV-08", by="setup", occurred_at=datetime(2027, 3, 2, 12, tzinfo=UTC), payload={"valuation_id": "V2"}
    )
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_second_appraisal_other_collateral_or_future_does_not_clear(grt):  # noqa: F811
    _hpml(grt, status="required")
    _valuation(grt, "V1", "APPRAISER1")
    _row(grt, "collateral", "OTHER")
    _valuation(grt, "V2", "APPRAISER2", collateral="OTHER")
    _valuation(grt, "V3", "APPRAISER3", completed=datetime(2027, 3, 2, 12, tzinfo=UTC))
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_shared_collateral_needs_request_scoped_appraisals(grt):  # noqa: F811
    _hpml(grt, status="required")
    _row(grt, "credit_request", "CR2", application_id=APP)
    _row(grt, "collateral_link", "CL2", credit_request_id="CR2", collateral_id=COLLATERAL)
    _valuation(grt, "V1", "APPRAISER1")
    _valuation(grt, "V2", "APPRAISER2")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_latest_appraisal_assigned_to_another_request_does_not_clear(grt):  # noqa: F811
    _hpml(grt, status="required")
    _row(grt, "credit_request", "CR2", application_id=APP)
    _valuation(grt, "V1", "APPRAISER1")
    _valuation(grt, "V2", "APPRAISER2")
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" not in _codes(_g05(grt))
    record_event(
        grt,
        APP,
        "EV-08",
        by="setup",
        occurred_at=datetime(2027, 2, 16, tzinfo=UTC),
        payload={"valuation_id": "V2", "credit_request_id": "CR2"},
    )
    assert "G05_HPML_SECOND_APPRAISAL_REQUIRED" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_unknown_first_appraisal_and_escrow_block_independently(grt):  # noqa: F811
    _determine(
        grt,
        "AR-05",
        REQUEST,
        "hpml",
        escrow_required=None,
        appraisal_required=None,
        principal_dwelling_collateral_id=COLLATERAL,
        second_appraisal_status="not_required",
    )
    blockers = [b for b in _g05(grt).blockers if b.code == "G05_HPML_DUTY_UNVERIFIED"]
    assert len(blockers) == 2
    assert any("escrow" in b.text for b in blockers)
    assert any("first appraisal" in b.text for b in blockers)
    assert "G05_HPML_SECOND_APPRAISAL_PENDING" not in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_legacy_no_second_appraisal_needs_current_written_review(grt):  # noqa: F811
    from decimal import Decimal

    _row(grt, "purpose_allocation", "PA-HPML", credit_request_id=REQUEST)
    _fact(grt, "purpose_allocation", "PA-HPML", "use_of_proceeds", "purchase_dwelling")
    for key, value in {
        "seller_acquisition_date": date(2027, 1, 1),
        "contract_date": date(2027, 2, 1),
        "seller_acquisition_price": Decimal("250000"),
        "contract_price": Decimal("255000"),
    }.items():
        _fact(grt, "collateral", COLLATERAL, key, value)
    _hpml(grt, status="not_required")
    assert "G05_HPML_SECOND_APPRAISAL_PENDING" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05", "DL-16")
def test_hpml_uncorroborated_electronic_copy_does_not_clear_closing(grt):  # noqa: F811
    from los.deadlines.valuation_evidence import completion_proof
    from los.workflow.events import events_of
    from los.workflow.gates.valuation_copy import valuation_copy_status

    _hpml(grt, status="required")
    _valuation(grt, "ELECTRONIC-V", "APPRAISER1")
    version = next(e for e in events_of(grt, APP, "EV-08") if e.payload.get("valuation_id") == "ELECTRONIC-V")
    copy = record_event(
        grt,
        APP,
        "appraisal_copy_delivered",
        by="setup",
        occurred_at=datetime(2027, 2, 20, tzinfo=UTC),
        payload={
            "valuation_id": "ELECTRONIC-V",
            "version_event_id": version.event_id,
            "recipient_party_id": "P1",
            "method": "electronic",
            "received_at": "2027-02-20T00:00:00+00:00",
            "receipt_evidence": "Synthetic receipt",
        },
    )
    assert not valuation_copy_status(grt, APP, date(2027, 3, 1), hpml=True)[0]
    assert (
        completion_proof(
            grt, APP, "DL-16", version_id=version.event_id, copy_event_ids=(copy.event_id,), electronic_consent=True
        )
        is None
    )
    assert "DL-16_NOT_MET" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05", "DL-16")
def test_hpml_copy_may_go_to_either_consumer_without_changing_reg_b_recipient(grt):  # noqa: F811
    from los.workflow.events import events_of
    from los.workflow.gates.valuation_copy import valuation_copy_status

    _row(grt, "party", "P2")
    _fact(grt, "party", "P2", "party_kind", "individual")
    _row(grt, "application_party", "AP2", application_id=APP, party_id="P2")
    _fact(grt, "application_party", "AP2", "role", "co_applicant")
    _valuation(grt, "SECOND-CONSUMER-V", "APPRAISER1")
    version = next(e for e in events_of(grt, APP, "EV-08") if e.payload.get("valuation_id") == "SECOND-CONSUMER-V")
    record_event(
        grt,
        APP,
        "appraisal_copy_delivered",
        by="setup",
        occurred_at=datetime(2027, 2, 20, tzinfo=UTC),
        payload={
            "valuation_id": "SECOND-CONSUMER-V",
            "version_event_id": version.event_id,
            "recipient_party_id": "P2",
            "method": "in_person",
        },
    )
    assert valuation_copy_status(grt, APP, date(2027, 3, 1), hpml=True)[0]
    assert not valuation_copy_status(grt, APP, date(2027, 3, 1), hpml=False)[0]


@pytest.mark.spec("AR-05", "DL-15")
def test_hpml_appraisal_statement_uses_creditor_open_days(grt):  # noqa: F811
    from los.deadlines.engine import deadlines_of

    _hpml(grt)
    record_event(grt, APP, "EV-03", by="setup", occurred_at=datetime(2027, 3, 5, 12, tzinfo=UTC))
    row = next(d for d in deadlines_of(grt, APP) if d.deadline_rule_id == "DL-15" and d.cls == "M")
    assert row.due_at == date(2027, 3, 10)


@pytest.mark.spec("AR-05", "G-05")
@pytest.mark.parametrize("exemption", ["streamlined_refinance", "mobile_home_boat_trailer"])
def test_hpml_legacy_unproved_appraisal_exemption_does_not_clear(grt, exemption):  # noqa: F811
    _fact(grt, "collateral", COLLATERAL, "collateral_type", "manufactured_home")
    _determine(
        grt,
        "AR-05",
        REQUEST,
        "hpml",
        escrow_required=True,
        appraisal_required=False,
        appraisal_exemption=exemption,
        second_appraisal_status="not_required",
        second_appraisal_required=False,
        principal_dwelling_collateral_id=COLLATERAL,
    )
    assert "G05_HPML_DUTY_UNVERIFIED" in _codes(_g05(grt))


@pytest.mark.spec("AR-05", "G-05")
def test_hpml_small_loan_exemption_is_rechecked_at_actual_consumation(grt):  # noqa: F811
    from decimal import Decimal

    from los.workflow.gates import check

    _fact(grt, "credit_request", REQUEST, "requested_amount", Decimal("35000"))
    _determine(
        grt,
        "AR-05",
        REQUEST,
        "hpml",
        escrow_required=True,
        appraisal_required=False,
        appraisal_exemption="small_loan",
        second_appraisal_status="not_required",
        second_appraisal_required=False,
        principal_dwelling_collateral_id=COLLATERAL,
    )
    early = check(grt, "G-05", APP, consummation_date=date(2026, 12, 30))
    later = check(grt, "G-05", APP, consummation_date=date(2027, 1, 4))
    assert "G05_HPML_DUTY_UNVERIFIED" in _codes(early)
    assert "G05_HPML_DUTY_UNVERIFIED" not in _codes(later)


@pytest.mark.spec("AR-05", "DL-16")
@pytest.mark.parametrize("actual", [False, True])
def test_hpml_mail_copy_uses_earlier_proved_receipt_and_creditor_open_days(grt, actual):  # noqa: F811
    from los.workflow.events import events_of
    from los.workflow.gates.valuation_copy import valuation_copy_status

    _fact(grt, "party", "P1", "party_kind", "individual")
    _valuation(grt, "MAIL-V", "APPRAISER1")
    version = next(e for e in events_of(grt, APP, "EV-08") if e.payload.get("valuation_id") == "MAIL-V")
    payload = {
        "valuation_id": "MAIL-V",
        "version_event_id": version.event_id,
        "recipient_party_id": "P1",
        "method": "us_mail",
    }
    if actual:
        payload.update(received_at="2027-02-19T10:00:00-07:00", receipt_evidence="Synthetic actual receipt")
    record_event(
        grt,
        APP,
        "appraisal_copy_delivered",
        by="setup",
        occurred_at=datetime(2027, 2, 19, 17, tzinfo=UTC),
        payload=payload,
    )
    assert valuation_copy_status(grt, APP, date(2027, 2, 26), hpml=True)[0] is actual
    assert valuation_copy_status(grt, APP, date(2027, 3, 1), hpml=True)[0]
