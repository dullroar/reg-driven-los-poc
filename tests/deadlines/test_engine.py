"""The deadline engine: rows, idempotence, old events, applicability, stop events, missed (DL-01, DL-02, DL-R2)."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import (
    deadlines_of,
    earliest_consummation_date,
    load_rules,
    mark_missed,
    sync,
)
from los.workflow.events import first_event, record_event, record_trid_element

APP = "APP1"


def at(year: int, month: int, day: int, hour: int = 10) -> datetime:
    return datetime(year, month, day, hour, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


def set_ar04(rt, outcome: str) -> None:
    rt.conn.execute("UPDATE determination SET superseded_at = ? WHERE rule_id = 'AR-04'", (rt.clock.now().isoformat(),))
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, evaluated_at)"
        " VALUES ('AR-04', '1', 'application', ?, ?, ?)",
        (APP, outcome, rt.clock.now().isoformat()),
    )


@pytest.fixture
def app_rt(rt):
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, rt.clock.now().isoformat())
    )
    set_ar04(rt, "covered")
    return rt


def rule_rows(rt, rule_id):
    return [d for d in deadlines_of(rt, APP) if d.deadline_rule_id == rule_id]


def test_load_rules_reads_every_file(rt):
    ids = {r.spec_id for r in load_rules(rt.reference_dir)}
    assert {"DL-01", "DL-02", "DL-04", "DL-04 receipt", "DL-05", "DL-06", "DL-07a", "DL-07b"} <= ids


@pytest.mark.spec("DL-01")
def test_dl01_due_three_business_days_after_ev03(app_rt):
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    (row,) = rule_rows(app_rt, "DL-01")
    assert row.due_at == date(2027, 3, 4)
    assert row.status == "open"
    assert row.cls == "M"


@pytest.mark.spec("DL-01")
def test_ev05_meets_dl01(app_rt):
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    ev5 = record_event(app_rt, APP, "EV-05", by="u1", occurred_at=at(2027, 3, 3))
    (row,) = rule_rows(app_rt, "DL-01")
    assert row.status == "met"
    assert row.satisfied_by_event_id == ev5.event_id


@pytest.mark.spec("DL-01", "CAL-1")
def test_stop_event_order_uses_when_the_disclosure_was_sent(app_rt):
    sent = record_event(app_rt, APP, "EV-05", by="u1", occurred_at=at(2027, 3, 3))
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    record_event(app_rt, APP, "EV-05", by="u1", occurred_at=at(2027, 2, 26))
    (row,) = rule_rows(app_rt, "DL-01")
    assert row.status == "met"
    assert row.satisfied_by_event_id == sent.event_id


@pytest.mark.spec("DL-01")
def test_disclosure_before_application_does_not_stop_the_clock(app_rt):
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    record_event(app_rt, APP, "EV-05", by="u1", occurred_at=at(2027, 2, 26))
    assert rule_rows(app_rt, "DL-01")[0].status == "open"


@pytest.mark.spec("DL-09", "EV-12")
def test_withdrawal_closes_open_applicant_clocks(app_rt):
    record_event(app_rt, APP, "EV-01", by="u1", occurred_at=at(2027, 3, 1))
    record_event(app_rt, APP, "EV-12", by="u1", occurred_at=at(2027, 3, 3))
    assert rule_rows(app_rt, "DL-09")[0].status == "not_applicable"
    sync(app_rt, APP)
    assert rule_rows(app_rt, "DL-09")[0].status == "not_applicable"


@pytest.mark.spec("EV-02", "EV-03", "DL-01")
def test_trid_clock_uses_the_sixth_actual_receipt_not_the_last_entry(app_rt):
    record_trid_element(app_rt, APP, "name", by="u1", occurred_at=at(2027, 3, 5))
    for field in ("income", "ssn", "property_address", "estimated_value", "loan_amount"):
        record_trid_element(app_rt, APP, field, by="u1", occurred_at=at(2027, 3, 1))
    assert first_event(app_rt, APP, "EV-03").occurred_at == at(2027, 3, 5)
    assert rule_rows(app_rt, "DL-01")[0].due_at == date(2027, 3, 10)


@pytest.mark.spec("DL-02")
def test_dl02_earliest_consummation_after_estimate(app_rt):
    record_event(app_rt, APP, "EV-05", by="u1", occurred_at=at(2027, 3, 4))
    (row,) = rule_rows(app_rt, "DL-02")
    assert row.due_at == date(2027, 3, 12)
    assert earliest_consummation_date(app_rt, APP) == date(2027, 3, 12)


@pytest.mark.spec("DL-R2")
def test_earliest_consummation_is_the_latest_not_before_date(app_rt):
    assert earliest_consummation_date(app_rt, APP) is None
    record_event(app_rt, APP, "EV-05", by="u1", occurred_at=at(2027, 3, 4))
    record_event(app_rt, APP, "EV-14", by="u1", occurred_at=at(2027, 3, 9))
    assert earliest_consummation_date(app_rt, APP) == date(2027, 3, 12)
    record_event(app_rt, APP, "corrected_cd_received", by="u1", occurred_at=at(2027, 3, 11))
    assert earliest_consummation_date(app_rt, APP) == date(2027, 3, 15)


def test_sync_twice_writes_nothing_new(app_rt):
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    record_event(app_rt, APP, "EV-05", by="u1", occurred_at=at(2027, 3, 4))
    before = [tuple(r) for r in app_rt.conn.execute("SELECT * FROM deadline ORDER BY deadline_id")]
    events_before = app_rt.conn.execute("SELECT COUNT(*) FROM event").fetchone()[0]
    sync(app_rt, APP)
    sync(app_rt, APP)
    assert [tuple(r) for r in app_rt.conn.execute("SELECT * FROM deadline ORDER BY deadline_id")] == before
    assert app_rt.conn.execute("SELECT COUNT(*) FROM event").fetchone()[0] == events_before


@pytest.mark.spec("DL-01")
def test_deadline_from_an_old_event_uses_the_time_of_that_event(app_rt):
    set_ar04(app_rt, "not_covered")
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 2, 15))
    assert rule_rows(app_rt, "DL-01") == []
    set_ar04(app_rt, "covered")
    sync(app_rt, APP)
    (row,) = rule_rows(app_rt, "DL-01")
    assert row.due_at == date(2027, 2, 18)  # from the old event, not from the clock (2027-03-01)
    assert app_rt.clock.today() == date(2027, 3, 1)


def test_a_condition_that_stops_holding_gives_not_applicable(app_rt):
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    set_ar04(app_rt, "not_covered")
    sync(app_rt, APP)
    (row,) = rule_rows(app_rt, "DL-01")
    assert row.status == "not_applicable"
    set_ar04(app_rt, "covered")
    sync(app_rt, APP)
    assert rule_rows(app_rt, "DL-01")[0].status == "open"


def test_an_indeterminate_outcome_counts_as_applies(app_rt):
    set_ar04(app_rt, "indeterminate")
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    assert len(rule_rows(app_rt, "DL-01")) == 1


def test_mark_missed_marks_open_deadlines_only(app_rt):
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    record_event(app_rt, APP, "EV-05", by="u1", occurred_at=at(2027, 3, 4))
    record_event(app_rt, APP, "settlement_provider_list_sent", by="u1", occurred_at=at(2027, 3, 4))
    record_event(app_rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 20))
    assert mark_missed(app_rt, date(2027, 3, 4)) == 0
    # DL-01 is met; DL-02 is a not_before row; DL-07a is due 2027-05-19.
    assert mark_missed(app_rt, date(2027, 5, 20)) == 1
    assert rule_rows(app_rt, "DL-07a")[0].status == "missed"
    assert rule_rows(app_rt, "DL-01")[0].status == "met"
    assert rule_rows(app_rt, "DL-02")[0].status == "open"


def test_mark_missed_sets_an_open_dl01(app_rt):
    record_event(app_rt, APP, "EV-03", by="u1", occurred_at=at(2027, 3, 1))
    assert mark_missed(app_rt, date(2027, 3, 5)) == 2  # DL-01 and DL-03 share the clock.
    assert rule_rows(app_rt, "DL-01")[0].status == "missed"
