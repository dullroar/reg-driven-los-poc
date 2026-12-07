"""The daily job: missed deadlines, class O warnings, cure periods, counteroffers and escalations (DL-08 to DL-10)."""

import json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from los.cli import main
from los.clock import INSTITUTION_ZONE
from los.db.connection import connect
from los.deadlines.engine import deadlines_of
from los.services import intake
from los.services.daily import run_daily
from los.workflow.events import record_event
from los.workflow.states import status_of
from los.workflow.tasks import tasks_of

USER = "u1"
APP = "APP1"


def application(rt):
    return intake.create_application(rt, by=USER, channel="in_person")


def determine(rt, rule_id, subject_id, outcome):
    rt.conn.execute(
        "UPDATE determination SET superseded_at = ? WHERE rule_id = ? AND subject_id = ? AND superseded_at IS NULL",
        (rt.clock.now().isoformat(), rule_id, subject_id),
    )
    rt.conn.execute(
        "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, details,"
        " evaluated_at) VALUES (?, '1', 'application', ?, ?, '{}', ?)",
        (rule_id, subject_id, outcome, rt.clock.now().isoformat()),
    )


def statuses(rt, app, rule_id, cls="M"):
    return [d.status for d in deadlines_of(rt, app) if d.deadline_rule_id == rule_id and d.cls == cls]


def test_the_command_refuses_a_bad_date(capsys):
    from types import SimpleNamespace

    from los.commands import daily

    assert daily.run(SimpleNamespace(db=None, today="2027-13-45")) == 1
    assert "not a date" in capsys.readouterr().out


def test_the_command_with_no_date_uses_the_demonstration_clock(tmp_path, capsys):
    db = tmp_path / "daily.sqlite3"
    seed = Path(__file__).resolve().parents[1] / "fixtures" / "seed"
    assert main(["load", "--db", str(db), "--seed", str(seed)]) == 0
    conn = connect(db)
    try:
        conn.execute("INSERT INTO app_setting (key, value) VALUES ('demo_now', '2031-05-06T09:00:00-05:00')")
        conn.commit()
    finally:
        conn.close()
    capsys.readouterr()
    assert main(["daily", "--db", str(db)]) == 0
    assert capsys.readouterr().out.startswith("2031-05-06:")
    assert main(["daily", "--db", str(db), "--today", "2031-06-01"]) == 0
    assert capsys.readouterr().out.startswith("2031-06-01:")


def missed_rules(rt):
    rows = rt.conn.execute("SELECT deadline_rule_id, due_at FROM deadline WHERE status = 'missed' ORDER BY deadline_id")
    return [(row[0], row[1]) for row in rows.fetchall()]


@pytest.mark.spec("DL-08")
def test_a_missed_dl08_is_marked_the_day_after_and_not_before(rt):
    app = application(rt)
    determine(rt, "AR-06", app, "regime_a")
    record_event(rt, app, "EV-04", by=USER)  # 2027-03-01: DL-08 is due on 2027-03-31
    assert statuses(rt, app, "DL-08") == ["open"]
    run_daily(rt, date(2027, 3, 31))
    assert [rule for rule, _ in missed_rules(rt) if rule == "DL-08"] == []  # DL-13 is missed already: other rows
    assert statuses(rt, app, "DL-08") == ["open"]
    assert run_daily(rt, date(2027, 4, 1)).missed >= 1
    assert statuses(rt, app, "DL-08") == ["missed"]


def test_a_deadline_due_today_gets_one_escalation_task_even_when_the_job_runs_twice(rt):
    app = application(rt)
    determine(rt, "AR-06", app, "regime_a")
    record_event(rt, app, "EV-04", by=USER)
    first = run_daily(rt, date(2027, 3, 31))
    assert len(first.escalations) == 1
    run_daily(rt, date(2027, 3, 31))
    (task,) = [t for t in tasks_of(rt, app) if t.kind == "deadline_escalation"]
    assert task.spec_id == "DL-08"
    assert task.task_id == first.escalations[0]


def test_the_job_adds_a_class_o_warning_before_the_legal_date(rt):
    app = application(rt)
    determine(rt, "AR-06", app, "regime_a")
    record_event(rt, app, "EV-04", by=USER)
    run_daily(rt, date(2027, 3, 2))
    assert statuses(rt, app, "DL-08", cls="O") == ["open"]


@pytest.mark.spec("DL-09a")
def test_an_incomplete_application_closes_the_day_after_the_cure_period_and_not_on_the_last_day(rt):
    app = application(rt)
    intake.mark_incomplete(rt, app, ["Tax return"], by=USER)
    record_event(rt, app, "notice_of_incompleteness_sent", by=USER)  # 2027-03-01 plus 30 days: 2027-03-31
    summary = run_daily(rt, date(2027, 3, 31))
    assert summary.closed_incomplete == []
    assert status_of(rt, app) == "incomplete"
    summary = run_daily(rt, date(2027, 4, 1))
    assert summary.closed_incomplete == [app]
    assert status_of(rt, app) == "closed_incomplete"
    assert rt.store.get("application", app, "action_taken").value == "closed_incomplete"


def test_an_application_that_supplied_its_items_is_not_closed(rt):
    app = application(rt)
    intake.mark_incomplete(rt, app, ["Tax return"], by=USER)
    record_event(rt, app, "notice_of_incompleteness_sent", by=USER)
    intake.items_supplied(rt, app, by=USER)
    assert run_daily(rt, date(2027, 6, 1)).closed_incomplete == []
    assert status_of(rt, app) == "received"


@pytest.mark.spec("DL-09a")
def test_an_old_cure_period_does_not_close_a_new_incompleteness(rt):
    app = application(rt)
    intake.mark_incomplete(rt, app, ["Tax return"], by=USER)
    record_event(rt, app, "notice_of_incompleteness_sent", by=USER)
    intake.items_supplied(rt, app, by=USER)
    intake.mark_incomplete(rt, app, ["Balance sheet"], by=USER)  # no notice for this time yet
    assert run_daily(rt, date(2027, 6, 1)).closed_incomplete == []
    assert status_of(rt, app) == "incomplete"


@pytest.mark.spec("DL-10")
def test_a_counteroffer_expires_after_its_date_and_the_application_is_denied(rt):
    app = application(rt)
    rt.conn.execute(
        "INSERT INTO credit_decision (id, application_id, created_at, created_by) VALUES ('DEC1', ?, ?, ?)",
        (app, rt.clock.now().isoformat(), USER),
    )
    for attribute, value in (
        ("decision", "counteroffer"),
        ("decided_at", datetime(2027, 3, 1, 9, 0, tzinfo=ZoneInfo(INSTITUTION_ZONE))),
        ("counteroffer_expires_at", date(2027, 4, 1)),
    ):
        rt.store.set("credit_decision", "DEC1", attribute, value, source="seed", collected_by=USER)
    rt.store.set(
        "application",
        app,
        "status",
        "counter_offered",
        source="system_derived",
        collected_by=USER,
        change_reason="test setup",
    )
    assert run_daily(rt, date(2027, 4, 1)).counteroffers_expired == []
    assert status_of(rt, app) == "counter_offered"
    assert run_daily(rt, date(2027, 4, 2)).counteroffers_expired == [app]
    assert status_of(rt, app) == "denied"
    assert (
        json.loads(
            rt.conn.execute(
                "SELECT payload FROM event WHERE event_type = 'state_changed' ORDER BY event_id DESC"
            ).fetchone()[0]
        )["to"]
        == "denied"
    )
