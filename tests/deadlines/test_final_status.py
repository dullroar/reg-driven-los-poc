"""The final status of the legal deadlines of a closed loan (findings F-04 and F-05)."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from los.clock import INSTITUTION_ZONE
from los.deadlines import notice_clocks, trid  # noqa: F401  (the deadline functions register with the engine)
from los.deadlines.conditions import condition_state
from los.deadlines.engine import deadlines_of, earliest_consummation_date, mark_missed
from los.workflow.events import record_event

APP = "APP1"


def at(month: int, day: int, hour: int = 10) -> datetime:
    return datetime(2027, month, day, hour, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))


def determine(rt, rule_id, outcome, details="{}"):
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES (?, '1', 'application', ?, ?, ?, ?)",
        (rule_id, APP, outcome, details, rt.clock.now().isoformat()),
    )


@pytest.fixture
def app_rt(rt):
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, rt.clock.now().isoformat())
    )
    determine(rt, "AR-04", "covered")
    determine(rt, "AR-07", "applies", '{"appraisal_copies_required": true}')
    determine(rt, "AR-05", "hpml")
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


def event(rt, event_type, day, hour=10, **payload):
    return record_event(rt, APP, event_type, by="u1", occurred_at=at(3, day, hour), payload=payload)


def row(rt, rule_id):
    (found,) = [d for d in deadlines_of(rt, APP) if d.deadline_rule_id == rule_id and d.cls == "M"]
    return found


def waiting_rows(rt):
    event(rt, "EV-05", 1)
    event(rt, "EV-07", 1)
    event(rt, "revised_le_received", 2, received_at="2027-03-02")
    event(rt, "EV-14", 2)
    event(rt, "corrected_cd_received", 2)
    event(rt, "appraisal_copy_delivered", 2, valuation_id="V1", method="in_person")
    return ("DL-02", "DL-04 receipt", "DL-05", "DL-06", "DL-14 waiting", "DL-16 waiting")


@pytest.mark.spec("DL-02", "DL-04", "DL-05", "DL-06", "DL-14", "DL-16", "DL-R2")
def test_consummation_on_or_after_the_date_meets_each_waiting_row(app_rt):
    rules = waiting_rows(app_rt)
    assert {row(app_rt, r).status for r in rules} == {"open"}
    latest = earliest_consummation_date(app_rt, APP)
    closed = event(app_rt, "EV-16", latest.day)
    for rule_id in rules:
        assert (row(app_rt, rule_id).status, row(app_rt, rule_id).satisfied_by_event_id) == ("met", closed.event_id)
    assert earliest_consummation_date(app_rt, APP) == latest


@pytest.mark.spec("DL-02")
def test_a_waiting_row_never_gets_the_status_met_when_consummation_is_too_early(app_rt):
    event(app_rt, "EV-05", 1)
    due = row(app_rt, "DL-02").due_at
    event(app_rt, "EV-16", due.day - 1)
    assert row(app_rt, "DL-02").status == "missed"
    mark_missed(app_rt, date(2027, 6, 1))
    assert row(app_rt, "DL-02").status == "missed"


@pytest.mark.spec("DL-03")
def test_dl03_is_missed_at_consummation_when_the_list_never_went_out(app_rt):
    event(app_rt, "EV-03", 1)
    assert row(app_rt, "DL-03").status == "open"
    event(app_rt, "EV-16", 15)
    assert (row(app_rt, "DL-03").status, row(app_rt, "DL-03").satisfied_by_event_id) == ("missed", None)
    assert condition_state(app_rt, APP, "DL-03") == "open"  # the list is still not on file


@pytest.mark.spec("DL-03")
def test_dl03_stays_met_after_consummation_when_the_list_went_out_in_time(app_rt):
    event(app_rt, "EV-03", 1)
    event(app_rt, "settlement_provider_list_sent", 2)
    event(app_rt, "EV-16", 15)
    assert row(app_rt, "DL-03").status == "met"


@pytest.mark.spec("DL-30")
def test_dl30_open_at_consummation_is_missed(app_rt):
    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('CR1', ?, ?, 'u1')",
        (APP, app_rt.clock.now().isoformat()),
    )
    app_rt.store.set("party", "P1", "party_kind", "individual", source="seed", collected_by="u1", change_reason="test")
    app_rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES ('AR-18', '1', 'credit_request', 'CR1', 'notice_required', '{}', ?)",
        (app_rt.clock.now().isoformat(),),
    )
    event(app_rt, "determinations_changed", 1)
    assert row(app_rt, "DL-30").status == "open"
    event(app_rt, "EV-16", 15)
    assert row(app_rt, "DL-30").status == "missed"


def waiver_with_two_valuations(rt):
    event(rt, "EV-08", 1, valuation_id="V1")
    event(rt, "EV-08", 1, valuation_id="V2")
    event(rt, "appraisal_copy_waiver", 1)
    event(rt, "appraisal_copy_delivered", 2, valuation_id="V1")


@pytest.mark.spec("DL-14")
def test_dl14a_is_met_when_each_copy_went_out_by_consummation(app_rt):
    waiver_with_two_valuations(app_rt)
    event(app_rt, "appraisal_copy_delivered", 15, 9, valuation_id="V2")
    assert row(app_rt, "DL-14a").status == "open"
    event(app_rt, "EV-16", 15)
    assert row(app_rt, "DL-14a").status == "met"


@pytest.mark.spec("DL-14")
def test_dl14a_is_missed_when_one_copy_did_not_go_out(app_rt):
    waiver_with_two_valuations(app_rt)
    event(app_rt, "EV-16", 15)
    assert row(app_rt, "DL-14a").status == "missed"


@pytest.mark.spec("DL-14b", "DL-16")
@pytest.mark.parametrize("rule_id", ["DL-14b", "DL-16 not closed"])
def test_copies_when_the_loan_will_not_close_need_each_valuation(app_rt, rule_id):
    event(
        app_rt,
        "appraisal_copy_waiver",
        1,
        9,
        applicant_party_id="P1",
        affirmative=True,
        form="written",
        evidence="signed waiver",
    )
    event(app_rt, "EV-08", 1, valuation_id="V1")
    event(app_rt, "EV-08", 1, valuation_id="V2")
    event(app_rt, "appraisal_copy_delivered", 2, valuation_id="V1", method="in_person")
    event(app_rt, "will_not_consummate", 3)
    assert row(app_rt, rule_id).status == "open"  # one copy does not prove that all copies went out
    last = event(app_rt, "appraisal_copy_delivered", 4, valuation_id="V2", method="in_person")
    assert (row(app_rt, rule_id).status, row(app_rt, rule_id).satisfied_by_event_id) == ("met", last.event_id)


@pytest.mark.spec("DL-14b")
def test_dl14b_late_copies_are_missed(app_rt):
    event(
        app_rt,
        "appraisal_copy_waiver",
        1,
        9,
        applicant_party_id="P1",
        affirmative=True,
        form="written",
        evidence="signed waiver",
    )
    event(app_rt, "EV-08", 1, valuation_id="V1")
    event(app_rt, "will_not_consummate", 3)
    record_event(app_rt, APP, "appraisal_copy_delivered", by="u1", occurred_at=at(5, 3), payload={"valuation_id": "V1"})
    assert row(app_rt, "DL-14b").status == "missed"


@pytest.mark.spec("DL-14b")
def test_dl14b_with_no_valuation_on_file_stays_open(app_rt):
    event(
        app_rt,
        "appraisal_copy_waiver",
        1,
        9,
        applicant_party_id="P1",
        affirmative=True,
        form="written",
        evidence="signed waiver",
    )
    event(app_rt, "will_not_consummate", 3)
    assert row(app_rt, "DL-14b").status == "open"


@pytest.mark.spec("DL-16")
def test_hpml_not_closed_requires_receipt_and_keeps_late_status(app_rt):
    event(app_rt, "EV-08", 1, valuation_id="V1")
    event(app_rt, "will_not_consummate", 3)
    event(app_rt, "appraisal_copy_delivered", 4, valuation_id="V1", method="electronic")
    assert row(app_rt, "DL-16 not closed").status == "open"
    late = record_event(
        app_rt,
        APP,
        "appraisal_copy_delivered",
        by="u1",
        occurred_at=at(4, 5),
        payload={"valuation_id": "V1", "method": "in_person"},
    )
    found = row(app_rt, "DL-16 not closed")
    assert found.due_at == date(2027, 4, 2)
    assert (found.status, found.satisfied_by_event_id) == ("missed", late.event_id)
