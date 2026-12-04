"""The application state machine (WF-1, WF-2, WF-3, 022)."""

from datetime import timedelta

import pytest

from los.errors import FactError, WorkflowError
from los.workflow.events import events_of
from los.workflow.states import (
    ACTION_FOR_STATE,
    TRANSITIONS,
    allowed_next,
    is_terminal,
    state_for_decision,
    status_of,
    transition,
)

pytestmark = pytest.mark.spec("WF-1", "WF-2", "WF-3", "022")

APP = "APP1"

ARROWS = [
    ("inquiry", "received"),
    ("received", "incomplete"),
    ("incomplete", "received"),
    ("incomplete", "closed_incomplete"),
    ("received", "complete"),
    ("complete", "underwriting"),
    ("underwriting", "approved"),
    ("underwriting", "counter_offered"),
    ("underwriting", "denied"),
    ("counter_offered", "approved"),
    ("counter_offered", "denied"),
    ("approved", "closing_prep"),
    ("approved", "approved_not_accepted"),
    ("closing_prep", "consummated"),
    ("consummated", "funded"),
    ("funded", "booked"),
    ("denied", "under_review"),
    ("under_review", "underwriting"),
    ("under_review", "denied"),
]

NOT_IN_DIAGRAM = [
    ("inquiry", "complete"),
    ("received", "underwriting"),
    ("complete", "approved"),
    ("underwriting", "booked"),
    ("approved", "funded"),
    ("closing_prep", "booked"),
    ("denied", "underwriting"),
    ("denied", "withdrawn"),
    ("booked", "withdrawn"),
    ("booked", "inquiry"),
    ("closed_incomplete", "received"),
    ("approved_not_accepted", "closing_prep"),
    ("withdrawn", "received"),
]

NON_TERMINAL = [s for s in TRANSITIONS if not is_terminal(s)]


@pytest.fixture
def app_rt(rt):
    rt.conn.execute(
        "INSERT INTO application (id, created_at, created_by) VALUES (?, ?, 'u1')", (APP, rt.clock.now().isoformat())
    )
    return rt


def put_status(rt, state):
    """Set a status for a test set-up, with the same source that `transition` uses."""
    old = rt.store.get("application", APP, "status")
    rt.store.set(
        "application", APP, "status", state, source="system_derived", collected_by="setup", change_reason="setup"
    )
    return old


def walk(rt, *states):
    for state in states:
        transition(rt, APP, state, by="u1")


@pytest.mark.parametrize(("source", "target"), ARROWS)
def test_each_arrow_of_the_diagram_is_allowed(app_rt, source, target):
    if source != "inquiry":
        put_status(app_rt, source)
    assert target in allowed_next(source)
    transition(app_rt, APP, target, by="u1")
    assert status_of(app_rt, APP) == target


def test_the_diagram_has_no_other_arrow():
    pairs = {(s, t) for s, targets in TRANSITIONS.items() for t in targets}
    withdrawals = {(s, t) for s, t in pairs if t == "withdrawn"}
    assert pairs - withdrawals == set(ARROWS)


@pytest.mark.parametrize(("source", "target"), NOT_IN_DIAGRAM)
def test_an_arrow_that_is_not_in_the_diagram_is_refused(app_rt, source, target):
    if source != "inquiry":
        put_status(app_rt, source)
    with pytest.raises(WorkflowError):
        transition(app_rt, APP, target, by="u1")
    assert status_of(app_rt, APP) == source
    assert events_of(app_rt, APP, "state_changed") == []


def test_an_unknown_state_or_application_is_refused(app_rt):
    with pytest.raises(WorkflowError):
        transition(app_rt, APP, "nowhere", by="u1")
    with pytest.raises(WorkflowError):
        transition(app_rt, "NONE", "received", by="u1")
    with pytest.raises(WorkflowError):
        allowed_next("nowhere")


def test_a_missing_status_means_inquiry(app_rt):
    assert status_of(app_rt, APP) == "inquiry"


def test_each_transition_writes_one_event_with_the_actor(app_rt):
    when = app_rt.clock.now() - timedelta(hours=3)
    event = transition(app_rt, APP, "received", by="officer1", occurred_at=when, reason="intake")
    assert event.event_type == "state_changed"
    assert event.recorded_by == "officer1"
    assert event.occurred_at == when
    assert event.payload == {"from": "inquiry", "to": "received", "reason": "intake"}
    transition(app_rt, APP, "complete", by="officer2")
    events = events_of(app_rt, APP, "state_changed")
    assert [e.recorded_by for e in events] == ["officer1", "officer2"]
    assert [e.payload["to"] for e in events] == ["received", "complete"]
    fact = app_rt.store.get("application", APP, "status")
    assert fact.source == "system_derived"
    assert fact.value == "complete"


def test_the_event_type_can_be_a_numbered_event(app_rt):
    event = transition(app_rt, APP, "withdrawn", by="u1", event_type="EV-12")
    assert event.event_type == "EV-12"


def test_a_staff_source_can_not_set_the_status(app_rt):
    for source in ("staff_observed", "applicant_stated", "document", "seed"):
        with pytest.raises(FactError):
            app_rt.store.set("application", APP, "status", "approved", source=source, collected_by="u1")
    assert status_of(app_rt, APP) == "inquiry"


@pytest.mark.parametrize("state", NON_TERMINAL)
def test_withdrawal_from_each_non_terminal_state(app_rt, state):
    if state != "inquiry":
        put_status(app_rt, state)
    transition(app_rt, APP, "withdrawn", by="u1")
    assert status_of(app_rt, APP) == "withdrawn"


def test_terminal_states():
    assert {s for s in TRANSITIONS if is_terminal(s)} == {
        "booked",
        "denied",
        "closed_incomplete",
        "approved_not_accepted",
        "withdrawn",
    }
    assert allowed_next("booked") == frozenset()
    assert allowed_next("denied") == frozenset({"under_review"})


@pytest.mark.parametrize(("state", "action"), sorted(ACTION_FOR_STATE.items()))
def test_action_taken_is_set_on_entry(app_rt, state, action):
    source = next(s for s, targets in TRANSITIONS.items() if state in targets and s != "withdrawn")
    if source != "inquiry":
        put_status(app_rt, source)
    event = transition(app_rt, APP, state, by="u1")
    assert app_rt.store.get("application", APP, "action_taken").value == action
    assert app_rt.store.get("application", APP, "action_taken_date").value == event.occurred_at.date()


def test_action_taken_is_not_set_by_other_states(app_rt):
    walk(app_rt, "received", "complete", "underwriting")
    assert app_rt.store.get("application", APP, "action_taken") is None


def test_action_taken_is_set_once_after_a_reversal(app_rt):
    walk(app_rt, "received", "complete", "underwriting", "denied")
    first = app_rt.store.get("application", APP, "action_taken")
    first_date = app_rt.store.get("application", APP, "action_taken_date")
    assert first.value == "denied"
    walk(app_rt, "under_review", "underwriting", "approved", "approved_not_accepted")
    assert status_of(app_rt, APP) == "approved_not_accepted"
    assert app_rt.store.get("application", APP, "action_taken").fact_id == first.fact_id
    assert app_rt.store.get("application", APP, "action_taken_date").fact_id == first_date.fact_id
    assert len(app_rt.store.history("application", APP, "action_taken")) == 1


def test_four_decision_cases():
    assert state_for_decision("approve", False) == "approved"
    assert state_for_decision("deny", False) == "denied"
    assert state_for_decision("counteroffer", False) == "counter_offered"
    assert state_for_decision("approve_reduced", False) == "counter_offered"
    assert state_for_decision("approve_reduced", True) == "approved"
    with pytest.raises(WorkflowError):
        state_for_decision("maybe", False)


def test_reduced_approval_follows_the_parameter(rt):
    assert state_for_decision("approve_reduced", False, rt=rt) == "counter_offered"
    rt.conn.execute("UPDATE parameter SET value = 'false' WHERE parameter = 'reduced_approval_is_adverse'")
    assert state_for_decision("approve_reduced", False, rt=rt) == "approved"
