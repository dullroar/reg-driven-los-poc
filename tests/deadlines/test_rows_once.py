"""One current deadline row for each deadline rule and subject (finding F-03, specification 3.10 and 7.2).

Each run of the rules that changes a determination records `determinations_changed`. A rule with that trigger
states a duty of the application, not a new duty for each run. Thus the engine keeps one row and updates it.
"""

import json
from collections import Counter
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

import los.deadlines.conditions  # noqa: F401  (registers the functions)
from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import deadlines_of, sync
from los.deadlines.notice_clocks import warnings
from los.rules.engine import install_listener, run_rules
from los.workflow.events import events_of, record_event

APP = "APP1"
CR = "CR1"
LINK = "L1"
NOW = "2027-01-01T00:00:00+00:00"


def _key(rt, table, row_id, **parents):
    columns = ["id", "created_at", "created_by", *parents]
    values = [row_id, NOW, "u1", *parents.values()]
    rt.conn.execute(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})", values)


def _set(rt, entity, entity_id, attribute, value, reason=None):
    return rt.store.set(entity, entity_id, attribute, value, source="seed", collected_by="u1", change_reason=reason)


def _determine(rt, rule_id, entity, subject_id, outcome, **details):
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
        (NOW, rule_id, subject_id),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details, evaluated_at)"
        " VALUES (?, '1', ?, ?, ?, ?, ?)",
        (rule_id, entity, subject_id, outcome, json.dumps(details), NOW),
    )


@pytest.fixture
def app_rt(rt):
    _key(rt, "party", "P1")
    _key(rt, "application", APP)
    _key(rt, "application_party", "AP1", application_id=APP, party_id="P1")
    _key(rt, "credit_request", CR, application_id=APP)
    _key(rt, "purpose_allocation", "PA1", credit_request_id=CR)
    _key(rt, "collateral", "COL1")
    _key(rt, "collateral_link", LINK, credit_request_id=CR, collateral_id="COL1")
    _set(rt, "application_party", "AP1", "role", "applicant")
    _set(rt, "party", "P1", "party_kind", "individual")
    _set(rt, "purpose_allocation", "PA1", "purpose_class", "agricultural")
    _set(rt, "purpose_allocation", "PA1", "amount", "100")
    return rt


def _rows(rt, rule_id, cls="M"):
    return [d for d in deadlines_of(rt, APP) if d.deadline_rule_id == rule_id and d.cls == cls]


def _changed(rt, **payload):
    return record_event(rt, APP, "determinations_changed", by="u1", payload=payload)


@pytest.mark.spec("DL-25", "DL-26", "F-4")
def test_many_runs_of_the_rules_keep_one_row_for_each_rule_and_subject(app_rt):
    install_listener(app_rt)
    run_rules(app_rt, APP)
    _set(app_rt, "purpose_allocation", "PA1", "purpose_class", "personal_family_household", reason="corrected")
    _set(app_rt, "purpose_allocation", "PA1", "purpose_class", "agricultural", reason="corrected again")
    assert len(events_of(app_rt, APP, "determinations_changed")) >= 3

    counts = Counter((d.deadline_rule_id, d.subject_id, d.cls) for d in deadlines_of(app_rt, APP))
    assert ("DL-25", APP, "M") in counts and ("DL-26", APP, "M") in counts
    assert {key: count for key, count in counts.items() if count > 1} == {}


@pytest.mark.spec("DL-26")
def test_the_status_of_the_row_comes_from_the_latest_run(app_rt):
    _determine(app_rt, "AR-16", "collateral_link", LINK, "designated_loan")
    _changed(app_rt)
    (first,) = _rows(app_rt, "DL-26")
    _determine(app_rt, "AR-16", "collateral_link", LINK, "no_structure")
    _changed(app_rt)
    (row,) = _rows(app_rt, "DL-26")
    assert row.status == "not_applicable"
    _determine(app_rt, "AR-16", "collateral_link", LINK, "designated_loan")
    _changed(app_rt)
    (row,) = _rows(app_rt, "DL-26")
    assert (row.status, row.deadline_id) == ("open", first.deadline_id)


@pytest.mark.spec("DL-27", "DL-R1")
def test_the_due_date_of_the_row_comes_from_the_latest_run(app_rt):
    _determine(app_rt, "AR-16", "collateral_link", LINK, "designated_loan", notice_required=True)
    _changed(app_rt, expected_closing_date="2027-06-30")
    warnings(app_rt, APP)
    _changed(app_rt, expected_closing_date="2027-07-30")
    warnings(app_rt, APP)
    (row,) = _rows(app_rt, "DL-27")
    assert row.due_at == date(2027, 7, 20)  # flood_notice_lead_days is 10
    assert len(_rows(app_rt, "DL-27", "O")) == 1


@pytest.mark.spec("DL-26")
def test_a_met_or_waived_row_stays_after_more_runs(app_rt):
    _determine(app_rt, "AR-16", "collateral_link", LINK, "designated_loan")
    _changed(app_rt)
    done = record_event(app_rt, APP, "flood_determination_completed", by="u1")
    app_rt.conn.execute("UPDATE deadline SET status = 'waived' WHERE deadline_rule_id = 'DL-28'")
    _changed(app_rt)
    _determine(app_rt, "AR-16", "collateral_link", LINK, "no_structure")
    _changed(app_rt)
    _determine(app_rt, "AR-16", "collateral_link", LINK, "designated_loan")
    _changed(app_rt)
    (met,) = _rows(app_rt, "DL-26")
    assert (met.status, met.satisfied_by_event_id) == ("met", done.event_id)
    assert [d.status for d in _rows(app_rt, "DL-28")] == ["waived"]


@pytest.mark.spec("DL-25", "EV-12")
def test_a_run_after_a_withdrawal_does_not_open_the_row_again(app_rt):
    zone = ZoneInfo(INSTITUTION_ZONE)
    record_event(app_rt, APP, "determinations_changed", by="u1", occurred_at=datetime(2027, 3, 1, 9, tzinfo=zone))
    record_event(app_rt, APP, "EV-12", by="u1", occurred_at=datetime(2027, 3, 2, 9, tzinfo=zone))
    record_event(app_rt, APP, "determinations_changed", by="u1", occurred_at=datetime(2027, 3, 3, 9, tzinfo=zone))
    sync(app_rt, APP)
    assert [d.status for d in _rows(app_rt, "DL-25")] == ["not_applicable"]
