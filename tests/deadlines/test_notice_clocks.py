"""The notice, appraisal copy, credit review and register deadlines (DL-08 to DL-32, DL-R1)."""

import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import deadlines_of, earliest_consummation_date
from los.deadlines.notice_clocks import review_request_is_timely, warnings
from los.workflow.events import record_event

APP = "APP1"


def at(year: int, month: int, day: int, hour: int = 10) -> datetime:
    return datetime(year, month, day, hour, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


def determine(rt, rule_id, outcome, details=None):
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES (?, '1', 'application', ?, ?, ?, ?)",
        (rule_id, APP, outcome, json.dumps(details or {}), rt.clock.now().isoformat()),
    )


@pytest.fixture
def app_rt(rt):
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, rt.clock.now().isoformat())
    )
    determine(rt, "AR-06", "regime_a")
    determine(rt, "AR-07", "applies", {"appraisal_copies_required": True})
    determine(rt, "AR-05", "hpml")
    determine(rt, "AR-08", "reportable")
    return rt


def rows(rt, rule_id, cls="M"):
    return [d for d in deadlines_of(rt, APP) if d.deadline_rule_id == rule_id and d.cls == cls]


def record(rt, event_type, when, **payload):
    event = record_event(rt, APP, event_type, by="u1", occurred_at=when, payload=payload)
    warnings(rt, APP)
    return event


@pytest.mark.spec("DL-08")
def test_dl08_thirty_days_and_a_warning_row(app_rt):
    record(app_rt, "EV-04", at(2027, 3, 1))
    (row,) = rows(app_rt, "DL-08")
    assert row.due_at == date(2027, 3, 31)
    (warning,) = rows(app_rt, "DL-08", "O")
    assert warning.due_at == date(2027, 3, 26)
    assert warning.note == "internal warning, not the legal deadline"
    assert warning.cls == "O"


@pytest.mark.spec("DL-08")
def test_dl08_does_not_apply_under_regime_c(app_rt):
    app_rt.conn.execute("UPDATE determination SET outcome = 'regime_c' WHERE rule_id = 'AR-06'")
    record(app_rt, "EV-04", at(2027, 3, 1))
    assert rows(app_rt, "DL-08") == []
    assert rows(app_rt, "DL-08 regime b") == []


@pytest.mark.spec("DL-08")
def test_dl08_regime_b_row(app_rt):
    app_rt.conn.execute("UPDATE determination SET outcome = 'regime_b' WHERE rule_id = 'AR-06'")
    record(app_rt, "EV-04", at(2027, 3, 1))
    assert rows(app_rt, "DL-08 regime b")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-09")
def test_dl09_thirty_days_from_application(app_rt):
    record(app_rt, "EV-01", at(2027, 3, 1))
    assert rows(app_rt, "DL-09")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-09a")
def test_dl09a_cure_period_is_a_parameter(app_rt):
    record(app_rt, "notice_of_incompleteness_sent", at(2027, 3, 1))
    assert rows(app_rt, "DL-09a")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-10")
def test_dl10_ninety_days_after_counteroffer(app_rt):
    record(app_rt, "counteroffer_notified", at(2027, 3, 1))
    assert rows(app_rt, "DL-10")[0].due_at == date(2027, 5, 30)


@pytest.mark.spec("DL-11")
def test_dl11_request_inside_sixty_days(app_rt):
    record(app_rt, "EV-11", at(2027, 3, 1), received_at="2027-03-01")
    record(app_rt, "statement_of_reasons_requested", at(2027, 4, 30))
    assert rows(app_rt, "DL-11")[0].due_at == date(2027, 5, 30)


@pytest.mark.spec("DL-11")
def test_dl11_request_after_sixty_days_gets_no_row(app_rt):
    record(app_rt, "EV-11", at(2027, 3, 1), received_at="2027-03-01")
    record(app_rt, "statement_of_reasons_requested", at(2027, 5, 1))
    assert rows(app_rt, "DL-11") == []


@pytest.mark.spec("DL-12")
def test_dl12_regime_c_parameter(app_rt):
    app_rt.conn.execute("UPDATE determination SET outcome = 'regime_c' WHERE rule_id = 'AR-06'")
    record(app_rt, "EV-10", at(2027, 3, 1))
    assert rows(app_rt, "DL-12")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-13")
def test_dl13_same_date_in_both_calendars(app_rt):
    record(app_rt, "EV-01", at(2027, 3, 1))  # Monday: both calendars give Thursday 03-04
    assert rows(app_rt, "DL-13")[0].due_at == date(2027, 3, 4)


@pytest.mark.spec("DL-13")
def test_dl13_saturday_makes_the_calendars_differ(app_rt):
    # Thursday 03-04: BD-G gives Tue 03-09, BD-P (Saturday counts) gives Mon 03-08. The earlier date holds.
    record(app_rt, "EV-15", at(2027, 3, 4))
    assert rows(app_rt, "DL-13")[0].due_at == date(2027, 3, 8)


@pytest.mark.spec("DL-13")
def test_dl13_needs_the_appraisal_copy_rule(app_rt):
    app_rt.conn.execute(
        "UPDATE determination SET details = '{\"appraisal_copies_required\": false}' WHERE rule_id = 'AR-07'"
    )
    record(app_rt, "EV-01", at(2027, 3, 1))
    assert rows(app_rt, "DL-13") == []


@pytest.mark.spec("DL-14")
def test_dl14_due_on_completion_and_waiting_row(app_rt):
    record(app_rt, "EV-08", at(2027, 3, 1))
    assert rows(app_rt, "DL-14")[0].due_at == date(2027, 3, 1)
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 1))
    (waiting,) = rows(app_rt, "DL-14 waiting")
    assert waiting.due_at == date(2027, 3, 4)
    assert earliest_consummation_date(app_rt, APP) == date(2027, 3, 4)


@pytest.mark.spec("DL-14a")
def test_dl14a_waiver_closes_the_waiting_row(app_rt):
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 1))
    record(app_rt, "appraisal_copy_waiver", at(2027, 3, 2))
    assert rows(app_rt, "DL-14 waiting")[0].status == "waived"
    assert rows(app_rt, "DL-14a")[0].due_at is None


@pytest.mark.spec("DL-14a")
def test_dl14a_waiver_before_the_copy_leaves_no_waiting_row(app_rt):
    record(app_rt, "appraisal_copy_waiver", at(2027, 3, 1))
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 2))
    assert rows(app_rt, "DL-14 waiting") == []


@pytest.mark.spec("DL-14b")
def test_dl14b_thirty_days_after_no_consummation(app_rt):
    record(app_rt, "will_not_consummate", at(2027, 3, 1))
    assert rows(app_rt, "DL-14b")[0].due_at == date(2027, 3, 31)
    assert rows(app_rt, "DL-16 not closed")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-15")
def test_dl15_hpml_disclosure(app_rt):
    record(app_rt, "EV-03", at(2027, 3, 1))
    assert rows(app_rt, "DL-15")[0].due_at == date(2027, 3, 4)


@pytest.mark.spec("DL-15")
def test_dl15_not_hpml_gets_no_row(app_rt):
    app_rt.conn.execute("UPDATE determination SET outcome = 'not_hpml' WHERE rule_id = 'AR-05'")
    record(app_rt, "EV-03", at(2027, 3, 1))
    assert rows(app_rt, "DL-15") == []


@pytest.mark.spec("DL-16")
def test_dl16_no_waiver_counts(app_rt):
    record(app_rt, "appraisal_copy_waiver", at(2027, 3, 1))
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 1))
    assert rows(app_rt, "DL-16 waiting")[0].due_at == date(2027, 3, 4)
    assert rows(app_rt, "DL-16 waiting")[0].status == "open"


@pytest.mark.spec("DL-16")
def test_dl16_copy_due_on_completion(app_rt):
    record(app_rt, "EV-08", at(2027, 3, 1))
    assert rows(app_rt, "DL-16")[0].due_at == date(2027, 3, 1)


@pytest.mark.spec("DL-18")
def test_dl18_never_later_than_dl08(app_rt):
    record(app_rt, "EV-04", at(2027, 3, 1))  # DL-08 due 03-31
    record(app_rt, "EV-10", at(2027, 3, 10))  # the parameter alone gives 04-09
    assert rows(app_rt, "DL-18")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-18")
def test_dl18_parameter_when_it_is_the_earlier_date(app_rt):
    record(app_rt, "EV-10", at(2027, 3, 10))
    assert rows(app_rt, "DL-18")[0].due_at == date(2027, 4, 9)


@pytest.mark.spec("DL-19")
def test_dl19_review_request_window(app_rt):
    record(app_rt, "EV-11", at(2027, 4, 6), received_at="2027-04-05")
    assert rows(app_rt, "DL-19")[0].due_at == date(2027, 5, 5)
    assert review_request_is_timely(app_rt, APP, date(2027, 5, 5)) is True
    assert review_request_is_timely(app_rt, APP, date(2027, 5, 6)) is False


@pytest.mark.spec("DL-19")
def test_dl19_no_notice_is_never_timely(app_rt):
    assert review_request_is_timely(app_rt, APP, date(2027, 5, 5)) is False


@pytest.mark.spec("DL-20")
def test_dl20_notice_of_the_committee_meeting(app_rt):
    record(app_rt, "committee_meeting_scheduled", at(2027, 4, 1), meeting_date="2027-06-01")
    assert rows(app_rt, "DL-20")[0].due_at == date(2027, 5, 17)


@pytest.mark.spec("DL-21")
def test_dl21_committee_decision(app_rt):
    record(app_rt, "committee_meeting_scheduled", at(2027, 4, 1), meeting_date="2027-06-01")
    assert rows(app_rt, "DL-21")[0].due_at == date(2027, 7, 1)


@pytest.mark.spec("DL-21")
def test_dl21_no_meeting_date_gives_no_row(app_rt):
    record(app_rt, "committee_meeting_scheduled", at(2027, 4, 1))
    assert rows(app_rt, "DL-21") == []
    assert rows(app_rt, "DL-20") == []


@pytest.mark.spec("DL-22")
def test_dl22_list_of_evaluators(app_rt):
    record(app_rt, "independent_evaluation_requested", at(2027, 3, 1))
    assert rows(app_rt, "DL-22")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-23")
def test_dl23_applicant_engages_evaluator(app_rt):
    record(app_rt, "evaluator_list_provided", at(2027, 3, 1))
    assert rows(app_rt, "DL-23")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-31")
def test_dl31_register_row_after_the_quarter(app_rt):
    record(app_rt, "EV-10", at(2027, 2, 10))
    assert rows(app_rt, "DL-31")[0].due_at == date(2027, 4, 30)


@pytest.mark.spec("DL-31")
def test_dl31_december_action(app_rt):
    record(app_rt, "EV-10", at(2027, 12, 15))
    assert rows(app_rt, "DL-31")[0].due_at == date(2028, 1, 30)


@pytest.mark.spec("DL-32")
def test_dl32_annual_submission(app_rt):
    record(app_rt, "reporting_year_ended", at(2027, 12, 31))
    assert rows(app_rt, "DL-32")[0].due_at == date(2028, 3, 1)


@pytest.mark.spec("DL-R1")
def test_dlr1_warning_follows_the_lead_parameter_and_is_idempotent(app_rt):
    record(app_rt, "EV-04", at(2027, 3, 1))
    warnings(app_rt, APP)
    warnings(app_rt, APP)
    assert len(rows(app_rt, "DL-08", "O")) == 1


@pytest.mark.spec("DL-R1")
def test_dlr1_no_warning_for_a_waiting_period(app_rt):
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 1))
    assert rows(app_rt, "DL-14 waiting", "O") == []


@pytest.mark.spec("DL-R1")
def test_dlr1_warning_closes_when_the_deadline_is_met(app_rt):
    record(app_rt, "EV-04", at(2027, 3, 1))
    record(app_rt, "EV-10", at(2027, 3, 5))
    assert rows(app_rt, "DL-08")[0].status == "met"
    assert rows(app_rt, "DL-08", "O")[0].status == "not_applicable"


@pytest.mark.spec("DL-15")
def test_dl15_no_row_before_the_first_ar05_determination(app_rt):
    app_rt.conn.execute("UPDATE determination SET superseded_at = evaluated_at WHERE rule_id = 'AR-05'")
    record(app_rt, "EV-03", at(2027, 3, 1))
    assert rows(app_rt, "DL-15") == []
    determine(app_rt, "AR-05", "hpml")
    record(app_rt, "EV-05", at(2027, 3, 2))
    assert rows(app_rt, "DL-15")[0].due_at == date(2027, 3, 4)
