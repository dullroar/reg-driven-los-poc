"""The notice, appraisal copy, credit review and register deadlines (DL-08 to DL-32, DL-R1)."""

import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import deadlines_of, earliest_consummation_date, mark_missed
from los.deadlines.notice_clocks import review_request_is_timely, warnings
from los.runtime import discover
from los.services.facts import create_row
from los.workflow.events import events_of, record_event
from los.workflow.states import transition
from tests.review_evidence import notice_received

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
    discover()
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, rt.clock.now().isoformat())
    )
    determine(rt, "AR-06", "regime_a")
    determine(rt, "AR-07", "applies", {"appraisal_copies_required": True})
    determine(rt, "AR-05", "hpml")
    determine(rt, "AR-08", "reportable")
    rt.conn.execute(
        "INSERT INTO party (id, created_at, created_by) VALUES ('P1', ?, 'u1')", (rt.clock.now().isoformat(),)
    )
    rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP1', ?, 'P1', ?, 'u1')",
        (APP, rt.clock.now().isoformat()),
    )
    rt.store.set(
        "application_party", "AP1", "role", "applicant", source="seed", collected_by="u1", change_reason="test"
    )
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


@pytest.mark.spec("DL-08")
def test_dl08_requires_notification_not_just_a_decision(app_rt):
    record(app_rt, "EV-04", at(2027, 3, 1))
    record(app_rt, "EV-10", at(2027, 3, 3))
    assert rows(app_rt, "DL-08")[0].status == "open"
    sent = record(app_rt, "EV-11", at(2027, 3, 4))
    assert rows(app_rt, "DL-08")[0].satisfied_by_event_id == sent.event_id


@pytest.mark.spec("DL-09")
@pytest.mark.parametrize("notice", ["notice_of_incompleteness_sent", "EV-11"])
def test_dl09_stops_at_either_required_notice(app_rt, notice):
    record(app_rt, "EV-01", at(2027, 3, 1))
    sent = record(app_rt, notice, at(2027, 3, 5))
    assert rows(app_rt, "DL-09")[0].satisfied_by_event_id == sent.event_id


@pytest.mark.spec("DL-09")
def test_dl09_thirty_days_from_application(app_rt):
    record(app_rt, "EV-01", at(2027, 3, 1))
    assert rows(app_rt, "DL-09")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-09a")
def test_dl09a_cure_period_is_a_parameter(app_rt):
    record(app_rt, "notice_of_incompleteness_sent", at(2027, 3, 1))
    assert rows(app_rt, "DL-09a")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-09", "DL-09a")
def test_n02_send_starts_the_cure_clock_and_completion_stops_it(app_rt):
    record(app_rt, "EV-01", at(2027, 3, 1))
    notice = record(app_rt, "notice_sent:N-02", at(2027, 3, 5))
    assert rows(app_rt, "DL-09")[0].satisfied_by_event_id == notice.event_id
    assert rows(app_rt, "DL-09a")[0].due_at == date(2027, 4, 4)
    complete = record(app_rt, "EV-04", at(2027, 3, 10))
    assert rows(app_rt, "DL-09a")[0].satisfied_by_event_id == complete.event_id


@pytest.mark.spec("DL-11")
def test_dl11_sixty_days_run_from_notification_not_receipt(app_rt):
    record(app_rt, "EV-11", at(2027, 3, 1))
    record(app_rt, "EV-11", at(2027, 3, 5), received_at="2027-03-05")
    record(app_rt, "statement_of_reasons_requested", at(2027, 5, 1))
    assert rows(app_rt, "DL-11") == []


@pytest.mark.spec("DL-R1", "DL-27")
def test_flood_warning_follows_a_changed_closing_date(app_rt):
    request = create_row(app_rt, "credit_request", by="u1", parents={"application_id": APP})
    collateral = create_row(app_rt, "collateral", by="u1")
    create_row(app_rt, "collateral_link", by="u1", parents={"credit_request_id": request, "collateral_id": collateral})
    record(app_rt, "determinations_changed", at(2027, 3, 1), expected_closing_date="2027-06-30")
    record(app_rt, "EV-09", at(2027, 3, 2), expected_closing_date="2027-06-25")
    assert rows(app_rt, "DL-27")[0].due_at == date(2027, 6, 15)
    assert rows(app_rt, "DL-27", "O")[0].due_at == date(2027, 6, 10)


@pytest.mark.spec("DL-10")
def test_dl10_ninety_days_after_counteroffer(app_rt):
    record(app_rt, "counteroffer_notified", at(2027, 3, 1))
    assert rows(app_rt, "DL-10")[0].due_at == date(2027, 5, 30)


@pytest.mark.spec("DL-10")
def test_dl10_is_met_by_a_follow_up_adverse_action_notice(app_rt):
    record(app_rt, "counteroffer_notified", at(2027, 3, 1))
    record(app_rt, "EV-11", at(2027, 3, 2), decision="counteroffer")
    assert rows(app_rt, "DL-10")[0].status == "open"
    denial = record(app_rt, "EV-11", at(2027, 4, 1), decision="deny")
    assert rows(app_rt, "DL-10")[0].satisfied_by_event_id == denial.event_id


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
    assert rows(app_rt, "DL-14", "O")[0].due_at == date(2027, 3, 1)
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 1), method="in_person")
    (waiting,) = rows(app_rt, "DL-14 waiting")
    assert waiting.due_at == date(2027, 3, 4)
    assert earliest_consummation_date(app_rt, APP) == date(2027, 3, 4)


@pytest.mark.spec("DL-14a")
def test_dl14a_unsupported_waiver_does_not_close_waiting_row(app_rt):
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 1), method="in_person")
    record(app_rt, "appraisal_copy_waiver", at(2027, 3, 2))
    assert rows(app_rt, "DL-14 waiting")[0].status == "open"
    assert rows(app_rt, "DL-14a")[0].due_at is None


@pytest.mark.spec("DL-14a")
def test_dl14a_unsupported_waiver_before_copy_does_not_remove_wait(app_rt):
    record(app_rt, "appraisal_copy_waiver", at(2027, 3, 1))
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 2), method="in_person")
    assert rows(app_rt, "DL-14 waiting")[0].status == "open"


@pytest.mark.spec("DL-14b")
def test_dl14b_thirty_days_after_no_consummation(app_rt):
    record(
        app_rt,
        "appraisal_copy_waiver",
        at(2027, 3, 1, 9),
        applicant_party_id="P1",
        affirmative=True,
        form="written",
        evidence="signed waiver",
    )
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
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 1), method="in_person")
    assert rows(app_rt, "DL-16 waiting")[0].due_at == date(2027, 3, 4)
    assert rows(app_rt, "DL-16 waiting")[0].status == "open"


@pytest.mark.spec("DL-16")
def test_dl16_prompt_copy_has_no_fixed_due_date(app_rt):
    record(app_rt, "EV-08", at(2027, 3, 1))
    assert rows(app_rt, "DL-16")[0].due_at is None


@pytest.mark.spec("DL-18")
def test_dl18_never_later_than_dl08(app_rt):
    record(app_rt, "EV-04", at(2027, 3, 1))  # DL-08 due 03-31
    record(app_rt, "EV-10", at(2027, 3, 10))  # the parameter alone gives 04-09
    assert rows(app_rt, "DL-18")[0].due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-08", "DL-18")
def test_late_notice_does_not_hide_the_missed_reg_b_or_fca_deadline(app_rt):
    record(app_rt, "EV-04", at(2027, 3, 1))
    notice_received(app_rt, APP, "P1", at(2027, 4, 4))
    notice = next(event for event in events_of(app_rt, APP, "EV-11") if "communication_ids" in event.payload)
    for rule_id in ("DL-08", "DL-18"):
        (row,) = rows(app_rt, rule_id)
        assert row.status == "missed"
        assert row.satisfied_by_event_id == notice.event_id
        assert row.due_at == date(2027, 3, 31)


@pytest.mark.spec("DL-18")
def test_dl18_parameter_when_it_is_the_earlier_date(app_rt):
    record(app_rt, "EV-10", at(2027, 3, 10))
    assert rows(app_rt, "DL-18")[0].due_at == date(2027, 4, 9)


@pytest.mark.spec("DL-19")
def test_dl19_review_request_window(app_rt):
    notice_received(app_rt, APP, "P1", at(2027, 4, 5))
    assert rows(app_rt, "DL-19")[0].due_at == date(2027, 5, 5)
    assert review_request_is_timely(app_rt, APP, date(2027, 5, 5)) is True
    assert review_request_is_timely(app_rt, APP, date(2027, 5, 6)) is False


@pytest.mark.spec("DL-19")
def test_dl19_no_notice_is_never_timely(app_rt):
    assert review_request_is_timely(app_rt, APP, date(2027, 5, 5)) is False


@pytest.mark.spec("DL-19")
def test_dl19_send_is_not_receipt_and_the_request_stops_the_receipt_clock(app_rt):
    record(app_rt, "EV-11", at(2027, 4, 1))
    assert rows(app_rt, "DL-19") == []
    assert not review_request_is_timely(app_rt, APP, date(2027, 4, 3))
    decision_id, communication_id = notice_received(app_rt, APP, "P1", at(2027, 4, 5))
    assert not review_request_is_timely(app_rt, APP, date(2027, 4, 4))
    request = record(
        app_rt, "EV-13", at(2027, 5, 5), party_id="P1", decision_id=decision_id, communication_id=communication_id
    )
    (row,) = rows(app_rt, "DL-19")
    assert row.status == "met"
    assert row.satisfied_by_event_id == request.event_id


@pytest.mark.spec("DL-14", "DL-16")
def test_appraisal_delivery_only_meets_its_own_copy_deadline(app_rt):
    record(app_rt, "EV-08", at(2027, 3, 1), valuation_id="VAL1")
    second = record(app_rt, "EV-08", at(2027, 3, 2), valuation_id="VAL2")
    delivered = record(app_rt, "appraisal_copy_delivered", at(2027, 3, 2), valuation_id="VAL2", method="in_person")
    for rule_id in ("DL-14", "DL-16"):
        first_row, second_row = rows(app_rt, rule_id, "O" if rule_id == "DL-14" else "M")
        assert first_row.status == "open"
        assert second_row.trigger_event_id == second.event_id
        assert second_row.satisfied_by_event_id == delivered.event_id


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
    assert rows(app_rt, "DL-23") == []
    record(app_rt, "evaluator_list_received", at(2027, 3, 3))
    assert rows(app_rt, "DL-23")[0].due_at == date(2027, 4, 2)
    record(app_rt, "evaluator_engaged", at(2027, 3, 4))
    assert rows(app_rt, "DL-23")[0].status == "open"


@pytest.mark.spec("DL-23", "DL-31")
def test_completion_replaces_legacy_trigger_rows_without_changing_their_evidence(app_rt):
    sent = record(app_rt, "evaluator_list_provided", at(2027, 3, 1))
    approval = record(app_rt, "EV-10", at(2027, 3, 1), decision="approve")
    for rule_id, trigger in [("DL-23", sent), ("DL-31", approval)]:
        app_rt.conn.execute(
            "INSERT INTO deadline (application_id, deadline_rule_id, trigger_event_id, subject_id, due_at, status,"
            " note, created_at) VALUES (?, ?, ?, ?, '2027-03-31', 'open', 'Earlier note.', ?)",
            (APP, rule_id, trigger.event_id, APP, app_rt.clock.now().isoformat()),
        )
    mark_missed(app_rt, date(2027, 4, 1))
    for rule_id, trigger in [("DL-23", sent), ("DL-31", approval)]:
        (historical,) = rows(app_rt, rule_id)
        assert (historical.trigger_event_id, historical.due_at) == (trigger.event_id, date(2027, 3, 31))
        assert historical.status == "not_applicable" and historical.note == "Earlier note. Earlier trigger replaced."


@pytest.mark.spec("DL-31")
def test_dl31_register_row_after_the_quarter(app_rt):
    record(app_rt, "EV-10", at(2027, 1, 10), decision="approve")
    assert rows(app_rt, "DL-31") == []
    record(app_rt, "hmda_final_action_recorded", at(2027, 2, 10), credit_request_id="R1", final_action_on="2027-02-10")
    assert rows(app_rt, "DL-31")[0].due_at == date(2027, 4, 30)


@pytest.mark.spec("DL-31")
def test_dl31_december_action(app_rt):
    record(app_rt, "hmda_final_action_recorded", at(2027, 12, 15), credit_request_id="R1", final_action_on="2027-12-15")
    assert rows(app_rt, "DL-31")[0].due_at == date(2028, 1, 30)


@pytest.mark.spec("DL-31")
def test_register_completion_trigger_and_stop_remain_request_scoped(app_rt):
    first, second = [create_row(app_rt, "credit_request", by="u1", parents={"application_id": APP}) for _ in range(2)]
    ended = transition(app_rt, APP, "withdrawn", by="u1", occurred_at=at(2027, 3, 1))
    duties = {item.subject_id: item for item in rows(app_rt, "DL-31")}
    assert set(duties) == {first, second}
    assert len({item.trigger_event_id for item in duties.values()}) == 2
    assert all(item.due_at == date(2027, 4, 30) for item in duties.values())
    assert all(
        event.payload["final_action_event_id"] == ended.event_id
        for event in events_of(app_rt, APP, "hmda_final_action_recorded")
    )
    record(
        app_rt,
        "register_row_recorded",
        at(2027, 4, 15),
        deadline_id=duties[first].deadline_id,
        trigger_event_id=duties[first].trigger_event_id,
        deadline_rule_id="DL-31",
        subject_id=second,
    )
    assert all(item.status == "open" and item.satisfied_by_event_id is None for item in rows(app_rt, "DL-31"))


@pytest.mark.spec("DL-32")
def test_dl32_annual_submission(app_rt):
    record(app_rt, "reporting_year_ended", at(2027, 12, 31))
    assert rows(app_rt, "DL-32")[0].due_at == date(2028, 3, 1)


@pytest.mark.spec("DL-32")
@pytest.mark.parametrize(
    ("year", "due"),
    [(2024, date(2025, 3, 3)), (2025, date(2026, 3, 2)), (2026, date(2027, 3, 1))],
)
def test_dl32_weekend_extension_and_overdue(app_rt, year, due):
    record(app_rt, "reporting_year_ended", at(year, 12, 31))
    assert rows(app_rt, "DL-32")[0].due_at == due
    mark_missed(app_rt, due)
    assert rows(app_rt, "DL-32")[0].status == "open"
    mark_missed(app_rt, date.fromordinal(due.toordinal() + 1))
    assert rows(app_rt, "DL-32")[0].status == "missed"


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
    assert rows(app_rt, "DL-08", "O")[0].status == "open"
    record(app_rt, "EV-11", at(2027, 3, 5))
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


@pytest.mark.spec("DL-14")
def test_valuation_prompt_policy_uses_completion_date_and_keeps_late_evidence(app_rt):
    change = app_rt.params.propose_change(
        "valuation_copy_prompt_days", "2", date(2027, 3, 2), "user-a", source="Policy decision"
    )
    app_rt.params.approve_change(change, "user-b")
    record(app_rt, "EV-08", at(2027, 3, 1), valuation_id="VAL1")
    record(app_rt, "EV-08", at(2027, 3, 2), valuation_id="VAL2")
    first, second = rows(app_rt, "DL-14", "O")
    assert first.due_at == date(2027, 3, 1)
    assert second.due_at == date(2027, 3, 4)
    mark_missed(app_rt, date(2027, 3, 5))
    sent = record(app_rt, "appraisal_copy_delivered", at(2027, 3, 5), valuation_id="VAL2")
    second = rows(app_rt, "DL-14", "O")[1]
    assert second.status == "missed"
    assert second.satisfied_by_event_id == sent.event_id
    assert "not a legal deadline" in second.note
    assert rows(app_rt, "DL-14") == []


@pytest.mark.spec("DL-16")
@pytest.mark.parametrize(
    "outcome, required, expected",
    [
        ("hpml", True, True),
        ("hpml", False, False),
        ("hpml", None, True),
        ("hpml", "Unknown", True),
        ("not_hpml", None, False),
        ("indeterminate", None, True),
    ],
)
def test_hpml_appraisal_coverage_uses_ar05_detail(app_rt, outcome, required, expected):
    details = {} if required is None else {"appraisal_required": required}
    app_rt.conn.execute(
        "UPDATE determination SET outcome = ?, details = ? WHERE rule_id = 'AR-05'", (outcome, json.dumps(details))
    )
    record(app_rt, "EV-08", at(2027, 3, 1))
    assert bool(rows(app_rt, "DL-16")) is expected


@pytest.mark.spec("DL-16")
def test_hpml_receipt_presumption_and_actual_receipt(app_rt):
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 5), method="electronic")
    assert not rows(app_rt, "DL-16 waiting")
    record(
        app_rt,
        "appraisal_copy_delivered",
        at(2027, 3, 5),
        method="us_mail",
        received_at="2027-03-06",
        receipt_evidence="signed receipt",
    )
    assert rows(app_rt, "DL-16 waiting")[0].due_at == date(2027, 3, 10)
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 5), method="us_mail")
    assert rows(app_rt, "DL-16 waiting")[1].due_at == date(2027, 3, 15)


@pytest.mark.spec("DL-14b")
def test_no_waiver_has_prompt_policy_but_no_30_day_reg_b_row(app_rt):
    record(app_rt, "EV-08", at(2027, 3, 1, 8), valuation_id="V1")
    record(app_rt, "appraisal_copy_waiver", at(2027, 3, 1, 9))
    record(app_rt, "will_not_consummate", at(2027, 3, 1))
    assert rows(app_rt, "DL-14b") == []
    assert rows(app_rt, "DL-14", "O")[0].due_at == date(2027, 3, 1)
    record(
        app_rt,
        "appraisal_copy_waiver",
        at(2027, 3, 2),
        applicant_party_id="P1",
        affirmative=True,
        form="written",
        evidence="signed waiver",
    )
    assert rows(app_rt, "DL-14b") == []


@pytest.mark.spec("DL-14b")
def test_secondary_applicant_waiver_does_not_start_no_closing_deadline(app_rt):
    app_rt.conn.execute(
        "INSERT INTO party (id, created_at, created_by) VALUES ('P2', ?, 'u1')", (app_rt.clock.now().isoformat(),)
    )
    app_rt.conn.execute(
        "INSERT INTO application_party (id, application_id, party_id, created_at, created_by)"
        " VALUES ('AP2', ?, 'P2', ?, 'u1')",
        (APP, app_rt.clock.now().isoformat()),
    )
    app_rt.store.set(
        "application_party", "AP2", "role", "co_applicant", source="seed", collected_by="u1", change_reason="test"
    )
    app_rt.store.set(
        "application_party", "AP1", "liability", "primary", source="seed", collected_by="u1", change_reason="test"
    )
    record(
        app_rt,
        "appraisal_copy_waiver",
        at(2027, 3, 1, 9),
        applicant_party_id="P2",
        affirmative=True,
        form="written",
        evidence="signed waiver",
    )
    record(app_rt, "will_not_consummate", at(2027, 3, 1))
    assert rows(app_rt, "DL-14b") == []


@pytest.mark.spec("DL-14")
def test_reg_b_wait_uses_effective_receipt_not_dispatch(app_rt):
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 5), method="electronic")
    assert not rows(app_rt, "DL-14 waiting")
    record(app_rt, "appraisal_copy_delivered", at(2027, 3, 5), method="us_mail")
    assert rows(app_rt, "DL-14 waiting")[0].due_at == date(2027, 3, 15)
    record(
        app_rt,
        "appraisal_copy_delivered",
        at(2027, 3, 5),
        method="us_mail",
        received_at="2027-03-06",
        receipt_evidence="signed receipt",
    )
    assert rows(app_rt, "DL-14 waiting")[1].due_at == date(2027, 3, 10)


@pytest.mark.spec("DL-09")
@pytest.mark.parametrize(("completion", "status"), [(at(2027, 3, 31), "met"), (at(2027, 4, 1), "missed")])
def test_dl09_completion_does_not_erase_a_missed_receipt_clock(app_rt, completion, status):
    record(app_rt, "EV-01", at(2027, 3, 1))
    assert rows(app_rt, "DL-09")[0].status == "open"
    record(app_rt, "EV-04", completion)
    assert rows(app_rt, "DL-09")[0].status == status


@pytest.mark.spec("DL-09")
def test_dl09_withdrawal_before_due_ends_open_clock(app_rt):
    record(app_rt, "EV-01", at(2027, 3, 1))
    record(app_rt, "EV-12", at(2027, 3, 20))
    assert rows(app_rt, "DL-09")[0].status == "not_applicable"


def test_dl10_does_not_use_a_notice_of_an_unrelated_decision(app_rt):
    record(app_rt, "counteroffer_notified", at(2027, 3, 1), decision_id="offer-1")
    record(app_rt, "EV-11", at(2027, 3, 2), decision="deny", decision_id="other")
    assert rows(app_rt, "DL-10")[0].status == "open"
