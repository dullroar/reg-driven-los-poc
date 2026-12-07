"""The event log, the handlers and the derived TRID application event (021, 056)."""

import sqlite3
from datetime import timedelta

import pytest

import los.workflow.events as events_module
from los.errors import FactError, WorkflowError
from los.workflow.events import (
    HANDLERS,
    TRID_ELEMENTS,
    events_of,
    first_event,
    last_event,
    on_event,
    record_event,
    record_trid_element,
    register_event_type,
)

pytestmark = pytest.mark.spec("021", "056")

APP = "APP1"


@pytest.fixture
def app_rt(rt):
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, rt.clock.now().isoformat())
    )
    return rt


@pytest.fixture
def clean_handlers():
    saved = {key: list(value) for key, value in HANDLERS.items()}
    yield
    HANDLERS.clear()
    HANDLERS.update(saved)


def test_catalog_has_the_nineteen_events_and_plain_types(rt):
    types = {r["event_type"] for r in rt.conn.execute("SELECT event_type FROM event_type")}
    assert {f"EV-{n:02d}" for n in range(1, 20)} <= types
    assert {"state_changed", "determinations_changed", "notice_sent", "notice_received"} <= types


def test_two_times_are_kept(app_rt):
    happened = app_rt.clock.now() - timedelta(days=2)
    event = record_event(app_rt, APP, "EV-01", by="u1", occurred_at=happened)
    assert event.occurred_at == happened
    assert event.recorded_at == app_rt.clock.now()


def test_occurred_at_defaults_to_the_clock(app_rt):
    event = record_event(app_rt, APP, "EV-01", by="u1", payload={"x": 1}, evidence=["D1"])
    assert event.occurred_at == event.recorded_at == app_rt.clock.now()
    assert event.payload == {"x": 1}
    assert event.evidence_document_ids == ("D1",)


def test_unknown_type_is_an_error(app_rt):
    with pytest.raises(WorkflowError):
        record_event(app_rt, APP, "EV-99", by="u1")


def test_registered_type_is_known(app_rt):
    try:
        register_event_type("my_plain_type", "A test type.")
        assert record_event(app_rt, APP, "my_plain_type", by="u1").event_type == "my_plain_type"
    finally:
        events_module.REGISTERED_TYPES.pop("my_plain_type", None)


def test_unknown_application_is_an_error(app_rt):
    with pytest.raises(FactError):
        record_event(app_rt, "none", "EV-01", by="u1")


def test_triggers_refuse_update_and_delete(app_rt):
    record_event(app_rt, APP, "EV-01", by="u1")
    with pytest.raises(sqlite3.DatabaseError):
        app_rt.conn.execute("UPDATE event SET recorded_by = 'x'")
    with pytest.raises(sqlite3.DatabaseError):
        app_rt.conn.execute("DELETE FROM event")


def test_events_of_is_oldest_first_and_first_last(app_rt):
    now = app_rt.clock.now()
    late = record_event(app_rt, APP, "EV-01", by="u1", occurred_at=now)
    early = record_event(app_rt, APP, "EV-01", by="u1", occurred_at=now - timedelta(days=1))
    record_event(app_rt, APP, "EV-04", by="u1")
    assert [e.event_id for e in events_of(app_rt, APP, "EV-01")] == [early.event_id, late.event_id]
    assert len(events_of(app_rt, APP)) == 3
    assert first_event(app_rt, APP, "EV-01") == early
    assert last_event(app_rt, APP, "EV-01") == late
    assert first_event(app_rt, APP, "EV-05") is None


def test_handlers_run_for_their_type_and_for_all(app_rt, clean_handlers):
    seen: list[tuple[str, str]] = []

    @on_event("EV-01")
    def one(rt, event):
        seen.append(("one", event.event_type))

    @on_event("*")
    def every(rt, event):
        seen.append(("every", event.event_type))

    record_event(app_rt, APP, "EV-01", by="u1")
    record_event(app_rt, APP, "EV-04", by="u1")
    assert seen == [("one", "EV-01"), ("every", "EV-01"), ("every", "EV-04")]


def test_event_is_committed_before_handlers_and_error_rises(app_rt, clean_handlers):
    @on_event("EV-01")
    def boom(rt, event):
        assert len(events_of(rt, APP, "EV-01")) == 1
        raise RuntimeError("handler failed")

    with pytest.raises(RuntimeError):
        record_event(app_rt, APP, "EV-01", by="u1")
    assert len(events_of(app_rt, APP, "EV-01")) == 1


def test_five_elements_give_no_ev03(app_rt):
    for element in TRID_ELEMENTS[:5]:
        record_trid_element(app_rt, APP, element, by="u1")
    assert events_of(app_rt, APP, "EV-03") == []
    assert app_rt.store.get("application", APP, "trid_application_at") is None


def test_sixth_element_gives_exactly_one_ev03(app_rt):
    base = app_rt.clock.now()
    for index, element in enumerate(TRID_ELEMENTS):
        record_trid_element(app_rt, APP, element, by="u1", occurred_at=base + timedelta(hours=index))
    last = base + timedelta(hours=5)
    derived = events_of(app_rt, APP, "EV-03")
    assert len(derived) == 1
    assert derived[0].occurred_at == last
    fact = app_rt.store.get("application", APP, "trid_application_at")
    assert fact.source == "system_derived"
    assert fact.value == last
    # A further element event does not add a second EV-03.
    record_trid_element(app_rt, APP, "name", by="u1")
    assert len(events_of(app_rt, APP, "EV-03")) == 1


def test_repeated_element_changes_nothing(app_rt):
    for element in TRID_ELEMENTS[:5]:
        record_trid_element(app_rt, APP, element, by="u1")
    record_trid_element(app_rt, APP, "name", by="u1")
    record_trid_element(app_rt, APP, "name", by="u1")
    assert events_of(app_rt, APP, "EV-03") == []


def test_bad_element_is_an_error(app_rt):
    with pytest.raises(FactError):
        record_trid_element(app_rt, APP, "shoe_size", by="u1")
