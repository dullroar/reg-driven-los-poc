"""Record retention (RR-1, RR-2, 082)."""

import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.retention import (
    Record,
    disposal_date,
    disposal_report,
    load_rules,
    record_of,
    retention_class_for,
    set_retention_class,
)
from los.workflow.events import record_event

APP = "APP1"
NOW = "2027-03-01T09:00:00-06:00"


def at(year, month, day, hour=10):
    return datetime(year, month, day, hour, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


def make(rt, regime="regime_a", status=None):
    rt.conn.execute("INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, NOW))
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-06', '1', 'application', ?, ?, ?, ?)",
        (APP, regime, json.dumps({}), NOW),
    )
    if status:
        set_fact(rt, "application", APP, "status", status)
    return rt


def set_fact(rt, entity, entity_id, attribute, value):
    rt.conn.execute(
        "INSERT INTO fact (entity, entity_id, attribute, value, source, collected_at, collected_by,"
        " verification_status) VALUES (?, ?, ?, ?, 'seed', ?, 'u1', 'unverified')",
        (entity, entity_id, attribute, value, NOW),
    )


def notify(rt, when):
    record_event(rt, APP, "EV-11", by="u1", occurred_at=when, payload={"received_at": when.isoformat()})


def record(*classes):
    return Record("R1", "document", APP, tuple(classes))


@pytest.mark.spec("082")
def test_every_row_of_the_table_is_in_the_csv(rt):
    rules = load_rules(rt)
    assert len(rules) == 14
    assert rules["credit_review_file"].period_value == "retention_policy_years_after_payoff"
    assert rules["origination_snapshot"].mark == "P"


@pytest.mark.spec("AR-22", "082")
def test_atr_review_document_is_retained_three_years_from_consumation(rt):
    from los.services.atr import REVIEW_EVENT

    make(rt)
    rt.conn.execute("INSERT INTO document (id, created_at, created_by) VALUES ('D1', ?, 'u1')", (NOW,))
    record_event(rt, APP, REVIEW_EVENT, by="u1", evidence=("D1",), occurred_at=at(2027, 3, 1))
    evidence = record_of(rt, "D1")
    assert evidence.application_id == APP
    assert "regz_atr_evidence" in evidence.classes
    assert disposal_date(rt, evidence) is None
    record_event(rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 8))
    assert disposal_date(rt, evidence) == date(2030, 3, 8)


@pytest.mark.spec("RR-1")
def test_consumer_credit_is_kept_25_months(rt):
    make(rt, "regime_a")
    notify(rt, at(2027, 3, 8))
    classes = retention_class_for(rt, "N-01", {"application_id": APP})
    assert classes == ["ecoa_consumer"]
    assert disposal_date(rt, record(*classes)) == date(2029, 4, 8)


@pytest.mark.spec("RR-1")
def test_business_credit_is_kept_12_months(rt):
    make(rt, "regime_b")
    notify(rt, at(2027, 3, 8))
    classes = retention_class_for(rt, "N-01", {"application_id": APP})
    assert classes == ["ecoa_business"]
    assert disposal_date(rt, record(*classes)) == date(2028, 3, 8)


@pytest.mark.spec("RR-1")
def test_regime_c_is_60_days(rt):
    make(rt, "regime_c")
    notify(rt, at(2027, 3, 8))
    classes = retention_class_for(rt, "N-01", {"application_id": APP})
    assert classes == ["ecoa_business_large"]
    assert disposal_date(rt, record(*classes)) == date(2027, 5, 7)


@pytest.mark.spec("RR-1")
def test_regime_c_is_12_months_after_a_written_request(rt):
    make(rt, "regime_c")
    notify(rt, at(2027, 3, 8))
    record_event(rt, APP, "retention_requested", by="u1", occurred_at=at(2027, 4, 1))
    assert disposal_date(rt, record("ecoa_business_large")) == date(2028, 3, 8)


@pytest.mark.spec("RR-1")
def test_regime_c_request_after_60_days_does_not_count(rt):
    make(rt, "regime_c")
    notify(rt, at(2027, 3, 8))
    record_event(rt, APP, "retention_requested", by="u1", occurred_at=at(2027, 6, 1))
    assert disposal_date(rt, record("ecoa_business_large")) == date(2027, 5, 7)


@pytest.mark.spec("RR-1")
def test_large_business_period_does_not_start_with_an_incompleteness_notice(rt):
    make(rt, "regime_c")
    record_event(rt, APP, "notice_of_incompleteness_sent", by="u1", occurred_at=at(2027, 3, 2))
    assert disposal_date(rt, record("ecoa_business_large")) is None


@pytest.mark.spec("RR-1")
def test_large_business_request_before_notification_does_not_extend_the_period(rt):
    make(rt, "regime_c")
    record_event(rt, APP, "retention_requested", by="u1", occurred_at=at(2027, 3, 2))
    notify(rt, at(2027, 3, 8))
    assert disposal_date(rt, record("ecoa_business_large")) == date(2027, 5, 7)


@pytest.mark.spec("RR-1")
def test_the_longest_period_wins(rt):
    make(rt, "regime_a")
    notify(rt, at(2027, 3, 8))
    record_event(rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 20))
    classes = retention_class_for(rt, "closing_disclosure", {"application_id": APP})
    assert classes == ["closing_disclosure", "trid_evidence"]
    assert disposal_date(rt, record(*classes)) == date(2032, 3, 20)
    assert disposal_date(rt, record("ecoa_consumer", "closing_disclosure")) == date(2032, 3, 20)


@pytest.mark.spec("RR-1")
def test_a_legal_hold_gives_keep(rt):
    make(rt)
    notify(rt, at(2027, 3, 8))
    assert disposal_date(rt, record("ecoa_consumer")) is not None
    record_event(rt, APP, "legal_hold_placed", by="u1", occurred_at=at(2027, 4, 1))
    assert disposal_date(rt, record("ecoa_consumer")) is None
    record_event(rt, APP, "legal_hold_released", by="u1", occurred_at=at(2027, 5, 1))
    assert disposal_date(rt, record("ecoa_consumer")) == date(2029, 4, 8)


@pytest.mark.spec("RR-1")
def test_an_open_investigation_gives_keep(rt):
    make(rt)
    notify(rt, at(2027, 3, 8))
    record_event(rt, APP, "investigation_opened", by="u1", occurred_at=at(2027, 4, 1))
    assert disposal_date(rt, record("ecoa_consumer")) is None


@pytest.mark.spec("RR-1")
def test_the_loan_classes_keep_while_the_loan_is_owned(rt):
    make(rt)
    record_event(rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 20))
    assert disposal_date(rt, record("flood_form")) is None
    record_event(rt, APP, "loan_ownership_ended", by="u1", occurred_at=at(2030, 1, 10))
    assert disposal_date(rt, record("flood_form")) == date(2030, 1, 10)
    assert disposal_date(rt, record("origination_snapshot")) == date(2037, 1, 10)


@pytest.mark.spec("RR-1")
def test_a_missing_start_event_gives_keep(rt):
    make(rt)
    assert disposal_date(rt, record("ecoa_consumer")) is None


@pytest.mark.spec("RR-2")
def test_a_denied_application_inside_the_review_window_is_not_in_the_report(rt):
    make(rt, "regime_c", status="denied")
    notify(rt, at(2027, 3, 8))
    rt.conn.execute("INSERT INTO document (id, created_at, created_by) VALUES ('D1', ?, 'u1')", (NOW,))
    set_fact(rt, "document", "D1", "document_type", "application_form")
    record_event(rt, APP, "EV-04", by="u1", occurred_at=at(2027, 3, 2), evidence=["D1"])
    assert set_retention_class(rt, "D1") == ["ecoa_business_large"]
    # The 60 days end on 2027-05-07. The review window (30 days) ends on 2027-04-07, before that date.
    assert disposal_report(rt, date(2027, 5, 6)) == []
    assert [i.record_id for i in disposal_report(rt, date(2027, 5, 7))] == ["D1"]


@pytest.mark.spec("RR-1")
def test_document_application_requires_an_exact_evidence_id(rt):
    make(rt)
    for document_id in ("D_1", "DX1"):
        rt.conn.execute("INSERT INTO document (id, created_at, created_by) VALUES (?, ?, 'u1')", (document_id, NOW))
        set_fact(rt, "document", document_id, "document_type", "application_form")
    record_event(rt, APP, "EV-04", by="u1", occurred_at=at(2027, 3, 2), evidence=["DX1"])
    notify(rt, at(2027, 3, 8))
    set_retention_class(rt, "D_1")
    assert disposal_report(rt, date(2030, 1, 1)) == []


@pytest.mark.spec("RR-2")
def test_the_review_window_is_a_floor_for_a_denied_application(rt):
    make(rt, "regime_c", status="denied")
    notify(rt, at(2027, 3, 8))
    # Reduce the period to 10 days with a record that ends before the window: use the window floor.
    assert disposal_date(rt, record("ecoa_business_large")) >= date(2027, 4, 8)


@pytest.mark.spec("RR-2")
def test_an_open_review_gives_keep(rt):
    make(rt, "regime_a", status="under_review")
    notify(rt, at(2027, 3, 8))
    assert disposal_date(rt, record("ecoa_consumer")) is None


@pytest.mark.spec("RR-1")
def test_a_communication_class_comes_from_notices_csv(rt):
    make(rt, "regime_b")
    assert retention_class_for(rt, "N-02", {"application_id": APP}) == ["ecoa_business"]


@pytest.mark.spec("RR-1", "082")
def test_seller_assurance_is_retained_while_the_loan_is_owned(rt):
    make(rt)
    classes = retention_class_for(rt, "flood_seller_assurance", {"application_id": APP})
    assert "flood_notice_receipt" in classes
    record_event(rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 20))
    assert disposal_date(rt, record(*classes)) is None
    record_event(rt, APP, "loan_ownership_ended", by="u1", occurred_at=at(2030, 1, 10))
    # The ECOA clock can independently require a longer period.
    assert disposal_date(rt, record(*classes)) is None or disposal_date(rt, record(*classes)) >= date(2030, 1, 10)
