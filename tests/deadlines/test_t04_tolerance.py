# ruff: noqa: F811
"""A computed cure is scoped to one request and starts at consummation."""

from datetime import date

from los.workflow.closing import TOLERANCE_OCCURRENCE
from los.workflow.events import record_event
from tests.deadlines.test_trid import APP, app_rt, at, rows  # noqa: F401


def test_tolerance_deadline_uses_request_occurrence(app_rt):
    app_rt.conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, ?)",
        ("R1", APP, app_rt.clock.now().isoformat(), "u1"),
    )
    close = record_event(
        app_rt,
        APP,
        "EV-16",
        by="u1",
        occurred_at=at(2027, 3, 20),
        payload={"tolerance_results": {"R1": {"refund": "150"}}},
    )
    child = record_event(
        app_rt,
        APP,
        TOLERANCE_OCCURRENCE,
        by="u1",
        occurred_at=close.occurred_at,
        payload={
            "credit_request_id": "R1",
            "subject_id": "R1",
            "consummation_event_id": close.event_id,
            "refund": "150",
        },
    )
    mandatory = [row for row in rows(app_rt, "DL-07a") if row.cls == "M"]
    assert len(mandatory) == 1
    assert mandatory[0].trigger_event_id == child.event_id
    assert mandatory[0].due_at == date(2027, 5, 19)


def test_tolerance_zero_removes_cure_but_unknown_keeps_review(app_rt):
    zero = record_event(
        app_rt,
        APP,
        "EV-16",
        by="u1",
        occurred_at=at(2027, 3, 20),
        payload={"tolerance_results": {"R1": {"refund": "0"}}},
    )
    assert not [r for r in rows(app_rt, "DL-07a") if r.trigger_event_id == zero.event_id and r.cls == "M"]
    unknown = record_event(
        app_rt, APP, "EV-16", by="u1", occurred_at=at(2027, 3, 21), payload={"tolerance_results": {"R2": None}}
    )
    assert [r for r in rows(app_rt, "DL-07a") if r.trigger_event_id == unknown.event_id and r.cls == "M"]


def test_tolerance_child_cannot_borrow_other_request_coverage(app_rt):
    now = app_rt.clock.now().isoformat()
    for req in ("R1", "R2"):
        app_rt.conn.execute(
            "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES (?, ?, ?, ?)",
            (req, APP, now, "u1"),
        )
    for req, outcome in (("R1", "covered"), ("R2", "not_covered")):
        app_rt.conn.execute(
            "INSERT INTO determination (rule_id, rule_version, subject_entity, subject_id, outcome, evaluated_at) "
            "VALUES ('AR-04', '1', 'credit_request', ?, ?, ?)",
            (req, outcome, now),
        )
    close = record_event(
        app_rt,
        APP,
        "EV-16",
        by="u1",
        occurred_at=at(2027, 3, 20),
        payload={"tolerance_results": {"R1": {"refund": "150"}, "R2": {"refund": "40"}}},
    )
    for req, refund in (("R1", "150"), ("R2", "40")):
        record_event(
            app_rt,
            APP,
            TOLERANCE_OCCURRENCE,
            by="u1",
            occurred_at=close.occurred_at,
            payload={
                "credit_request_id": req,
                "subject_id": req,
                "consummation_event_id": close.event_id,
                "refund": refund,
            },
        )
    mandatory = [row for row in rows(app_rt, "DL-07a") if row.cls == "M"]
    assert [row.subject_id for row in mandatory] == ["R1"]


def test_tolerance_child_needs_matching_consummation(app_rt):
    record_event(
        app_rt,
        APP,
        TOLERANCE_OCCURRENCE,
        by="u1",
        occurred_at=at(2027, 3, 20),
        payload={"credit_request_id": "R1", "subject_id": "R1", "consummation_event_id": 999, "refund": "150"},
    )
    assert not [row for row in rows(app_rt, "DL-07a") if row.cls == "M"]
