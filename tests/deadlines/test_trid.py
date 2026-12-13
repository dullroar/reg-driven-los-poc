"""The TRID deadline functions (DL-04, DL-05, DL-06, DL-07a, DL-07b)."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import deadlines_of, earliest_consummation_date
from los.workflow.events import record_event

APP = "APP1"


def at(year: int, month: int, day: int, hour: int = 10) -> datetime:
    return datetime(year, month, day, hour, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


@pytest.fixture
def app_rt(rt):
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, rt.clock.now().isoformat())
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, evaluated_at)"
        " VALUES ('AR-04', '1', 'application', ?, 'covered', ?)",
        (APP, rt.clock.now().isoformat()),
    )
    return rt


def rows(rt, rule_id):
    return [d for d in deadlines_of(rt, APP) if d.deadline_rule_id == rule_id]


@pytest.mark.spec("DL-05")
def test_dl05_closing_disclosure_hand_delivered(app_rt):
    record_event(app_rt, APP, "EV-14", by="u1", occurred_at=at(2027, 3, 9))
    assert rows(app_rt, "DL-05")[0].due_at == date(2027, 3, 12)
    assert earliest_consummation_date(app_rt, APP) == date(2027, 3, 12)


@pytest.mark.spec("DL-05")
def test_dl05_closing_disclosure_mailed_is_received_three_days_later(app_rt):
    # Mailed Tue 2027-03-09: presumed received Fri 2027-03-12; earliest consummation Tue 2027-03-16.
    record_event(app_rt, APP, "EV-14", by="u1", occurred_at=at(2027, 3, 12))
    assert earliest_consummation_date(app_rt, APP) == date(2027, 3, 16)


@pytest.mark.spec("DL-06")
def test_dl06_corrected_disclosure_moves_the_date(app_rt):
    record_event(app_rt, APP, "EV-14", by="u1", occurred_at=at(2027, 3, 9))
    record_event(app_rt, APP, "corrected_cd_received", by="u1", occurred_at=at(2027, 3, 11))
    assert rows(app_rt, "DL-06")[0].due_at == date(2027, 3, 15)
    assert earliest_consummation_date(app_rt, APP) == date(2027, 3, 15)


@pytest.mark.spec("DL-06")
def test_dl06_uses_the_actual_receipt_in_the_payload(app_rt):
    record_event(
        app_rt,
        APP,
        "corrected_cd_received",
        by="u1",
        occurred_at=at(2027, 3, 12),
        payload={"received_at": "2027-03-11", "receipt_basis": "actual"},
    )
    assert rows(app_rt, "DL-06")[0].due_at == date(2027, 3, 15)


@pytest.mark.spec("DL-06")
def test_dl06_presumed_receipt_runs_three_days_from_mailing(app_rt):
    record_event(
        app_rt,
        APP,
        "corrected_cd_received",
        by="u1",
        occurred_at=at(2027, 3, 9),
        payload={"receipt_basis": "presumed"},
    )
    # Presumed received Fri 2027-03-12; 3 BD-P later is Tue 2027-03-16.
    assert rows(app_rt, "DL-06")[0].due_at == date(2027, 3, 16)


@pytest.mark.spec("DL-04")
def test_dl04_revised_estimate_due_three_business_days_after_ev07(app_rt):
    record_event(app_rt, APP, "EV-07", by="u1", occurred_at=at(2027, 3, 1))
    assert rows(app_rt, "DL-04")[0].due_at == date(2027, 3, 4)
    assert rows(app_rt, "DL-04 receipt") == []  # no receipt yet


@pytest.mark.spec("DL-04")
def test_dl04_receipt_actual(app_rt):
    record_event(app_rt, APP, "EV-07", by="u1", occurred_at=at(2027, 3, 1))
    record_event(
        app_rt,
        APP,
        "revised_le_received",
        by="u1",
        occurred_at=at(2027, 3, 4),
        payload={"received_at": "2027-03-04", "receipt_basis": "actual"},
    )
    (row,) = rows(app_rt, "DL-04 receipt")
    assert row.due_at == date(2027, 3, 9)  # 4 BD-P after Thu 03-04: Fri, Sat, Mon, Tue
    assert row.note == "DL-04 receipt"
    assert earliest_consummation_date(app_rt, APP) == date(2027, 3, 9)


@pytest.mark.spec("DL-04")
def test_dl04_receipt_presumed(app_rt):
    record_event(app_rt, APP, "EV-07", by="u1", occurred_at=at(2027, 3, 1))
    record_event(app_rt, APP, "revised_le_received", by="u1", occurred_at=at(2027, 3, 4))
    (row,) = rows(app_rt, "DL-04 receipt")
    assert row.due_at == date(2027, 3, 12)  # presumed received Mon 03-08; 4 BD-P later is Fri 03-12


@pytest.mark.spec("DL-04")
def test_dl04_revised_estimate_on_the_cd_send_day_does_not_meet_the_deadline(app_rt):
    record_event(app_rt, APP, "EV-07", by="u1", occurred_at=at(2027, 3, 1))
    record_event(app_rt, APP, "notice_sent:N-08-CD", by="u1", occurred_at=at(2027, 3, 4, 14))
    record_event(app_rt, APP, "revised_le_received", by="u1", occurred_at=at(2027, 3, 4))
    assert rows(app_rt, "DL-04")[0].status == "missed"
    assert rows(app_rt, "DL-04 receipt") == []


@pytest.mark.spec("DL-04")
def test_dl04_timely_revised_estimate_meets_the_send_deadline(app_rt):
    record_event(app_rt, APP, "EV-07", by="u1", occurred_at=at(2027, 3, 1))
    sent = record_event(app_rt, APP, "revised_le_received", by="u1", occurred_at=at(2027, 3, 4))
    assert rows(app_rt, "DL-04")[0].satisfied_by_event_id == sent.event_id


@pytest.mark.spec("DL-07a")
def test_dl07a_sixty_calendar_days_after_consummation(app_rt):
    record_event(app_rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 20))
    assert rows(app_rt, "DL-07a")[0].due_at == date(2027, 5, 19)


@pytest.mark.spec("DL-07b")
def test_dl07b_thirty_days_after_the_information(app_rt):
    record_event(app_rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 20))
    record_event(app_rt, APP, "post_consummation_event_info", by="u1", occurred_at=at(2027, 4, 1))
    assert rows(app_rt, "DL-07b")[0].due_at == date(2027, 5, 1)


@pytest.mark.spec("DL-07b")
def test_dl07b_not_after_the_thirty_day_window(app_rt):
    record_event(app_rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 20))
    record_event(
        app_rt,
        APP,
        "post_consummation_event_info",
        by="u1",
        occurred_at=at(2027, 5, 1),
        payload={"settlement_event_on": "2027-04-20"},
    )
    assert rows(app_rt, "DL-07b") == []


@pytest.mark.spec("DL-07b")
def test_dl07b_event_on_day_thirty_and_information_received_later(app_rt):
    record_event(app_rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 20))
    record_event(
        app_rt,
        APP,
        "post_consummation_event_info",
        by="u1",
        occurred_at=at(2027, 5, 1),
        payload={"settlement_event_on": "2027-04-19"},
    )
    assert rows(app_rt, "DL-07b")[0].due_at == date(2027, 5, 31)


def test_trid_revised_and_corrected_use_distinct_observed_holiday_calendars(app_rt):
    from los.calendars import Calendars

    app_rt.calendars = Calendars(holidays={date(2026, 7, 4): date(2026, 7, 3)})
    record_event(app_rt, APP, "EV-07", by="u1", occurred_at=at(2026, 7, 2))
    record_event(app_rt, APP, "corrected_cd_received", by="u1", occurred_at=at(2026, 7, 2))
    assert rows(app_rt, "DL-04")[0].due_at == date(2026, 7, 8)
    assert rows(app_rt, "DL-06")[0].due_at == date(2026, 7, 7)
