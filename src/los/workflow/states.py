"""The application state machine. Every change of `application.status` goes through `transition`.

Specification 6.1, requirements WF-1, WF-2, WF-3 and 022. The diagram, as data in `TRANSITIONS`:

    inquiry               -> received
    received              -> incomplete, complete
    incomplete            -> received, closed_incomplete
    complete              -> underwriting
    underwriting          -> approved, counter_offered, denied
    counter_offered       -> approved, denied
    approved              -> closing_prep, approved_not_accepted
    closing_prep          -> consummated
    consummated           -> funded
    funded                -> booked
    denied                -> under_review          (terminal, except for the review)
    under_review          -> underwriting, denied
    booked, closed_incomplete, approved_not_accepted, withdrawn: no arrow out

`withdrawn` is reachable from each state that is not terminal (EV-12). `denied` is terminal, so it has no
arrow to `withdrawn`. `under_review` is not terminal, so it has one.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from los.db.connection import transaction
from los.errors import ControlError, WorkflowError
from los.runtime import Runtime
from los.spec import implements
from los.workflow.events import Event, first_event, record_event, register_event_type

INITIAL_STATE = "inquiry"
WITHDRAWN = "withdrawn"
STATUS_SOURCE = "system_derived"
FINAL_ACTION_EVENT = "hmda_final_action_recorded"
register_event_type(FINAL_ACTION_EVENT, "A request reached the recorded reporting action")

_DIAGRAM: dict[str, frozenset[str]] = {
    "inquiry": frozenset({"received"}),
    "received": frozenset({"incomplete", "complete"}),
    "incomplete": frozenset({"received", "closed_incomplete"}),
    "complete": frozenset({"underwriting"}),
    "underwriting": frozenset({"approved", "counter_offered", "denied"}),
    "counter_offered": frozenset({"approved", "denied"}),
    "approved": frozenset({"closing_prep", "approved_not_accepted"}),
    "closing_prep": frozenset({"consummated"}),
    "consummated": frozenset({"funded"}),
    "funded": frozenset({"booked"}),
    "denied": frozenset({"under_review"}),
    "under_review": frozenset({"underwriting", "denied"}),
    "booked": frozenset(),
    "closed_incomplete": frozenset(),
    "approved_not_accepted": frozenset(),
    WITHDRAWN: frozenset(),
}

# Terminal states. `denied` has one arrow out (to `under_review`) but no withdrawal.
TERMINAL_STATES: frozenset[str] = frozenset(
    {"booked", "denied", "closed_incomplete", "approved_not_accepted", WITHDRAWN}
)

TRANSITIONS: dict[str, frozenset[str]] = {
    state: targets | ({WITHDRAWN} if state not in TERMINAL_STATES else frozenset())
    for state, targets in _DIAGRAM.items()
}

# The state that sets `action_taken`, and the value it sets (WF-2).
ACTION_FOR_STATE: dict[str, str] = {
    "denied": "denied",
    "closed_incomplete": "closed_incomplete",
    "approved_not_accepted": "approved_not_accepted",
    "withdrawn": "withdrawn",
    "booked": "originated",
}


def is_terminal(state: str) -> bool:
    """True for a state that ends the application (`denied` can still go to review)."""
    return state in TERMINAL_STATES


def allowed_next(state: str) -> frozenset[str]:
    """The states that the diagram allows after `state`. An unknown state raises `WorkflowError`."""
    if state not in TRANSITIONS:
        raise WorkflowError(f"The state '{state}' is not known.")
    return TRANSITIONS[state]


def status_of(rt: Runtime, application_id: str) -> str:
    """The current status of an application. A missing status fact means `inquiry`."""
    fact = rt.store.get("application", application_id, "status")
    return INITIAL_STATE if fact is None else str(fact.value)


@implements("WF-1")
def transition(
    rt: Runtime,
    application_id: str,
    to_state: str,
    *,
    by: str,
    event_type: str = "state_changed",
    occurred_at: datetime | None = None,
    reason: str = "",
) -> Event:
    """Move an application to `to_state`. Write the event, then the status fact. Return the event.

    Raise `WorkflowError` when the diagram does not allow the move. No other code sets the status.
    """
    if rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise WorkflowError(f"The application '{application_id}' does not exist.")
    from_state = status_of(rt, application_id)
    if to_state not in TRANSITIONS:
        raise WorkflowError(f"The state '{to_state}' is not known.")
    if to_state not in TRANSITIONS[from_state]:
        raise WorkflowError(f"The state '{from_state}' does not go to '{to_state}'.")
    with transaction(rt.conn):
        event = record_event(
            rt,
            application_id,
            event_type,
            by=by,
            occurred_at=occurred_at,
            payload={"from": from_state, "to": to_state, "reason": reason},
        )
        rt.store.set(
            "application",
            application_id,
            "status",
            to_state,
            source=STATUS_SOURCE,
            collected_by=by,
            change_reason=reason or f"{from_state} to {to_state}",
        )
        _set_action_taken(rt, application_id, to_state, by=by, transition_event=event)
    return event


@implements("WF-2", "022")
def _set_action_taken(rt: Runtime, application_id: str, state: str, *, by: str, transition_event: Event) -> None:
    """On entry to an action state, set `action_taken` and its date once. Never change them later."""
    action = ACTION_FOR_STATE.get(state)
    if action is None:
        return
    if rt.store.get("application", application_id, "action_taken") is not None:
        return
    when = transition_event.occurred_at
    rt.store.set("application", application_id, "action_taken", action, source=STATUS_SOURCE, collected_by=by)
    rt.store.set("application", application_id, "action_taken_date", when.date(), source=STATUS_SOURCE, collected_by=by)
    if action != "originated" and first_event(rt, application_id, "EV-16") is None:
        record_event(
            rt,
            application_id,
            "will_not_consummate",
            by=by,
            occurred_at=when,
            payload={"source_transition_event_id": transition_event.event_id, "final_action": action},
        )
    for row in rt.conn.execute(
        "SELECT id FROM credit_request WHERE application_id = ? ORDER BY rowid", (application_id,)
    ):
        record_event(
            rt,
            application_id,
            FINAL_ACTION_EVENT,
            by=by,
            occurred_at=when,
            payload={
                "subject_id": row["id"],
                "credit_request_id": row["id"],
                "final_action": action,
                "final_action_on": when.date().isoformat(),
                "final_action_event_id": transition_event.event_id,
            },
        )


@implements("WF-3")
def state_for_decision(decision: str, applicant_requested_lower_amount: bool, *, rt: Any = None) -> str:
    """The state that a credit decision leads to.

    `approve` gives `approved`, `deny` gives `denied`, `counteroffer` gives `counter_offered`. `approve_reduced`
    gives `counter_offered`, unless the applicant asked for the lower amount, or the parameter
    `reduced_approval_is_adverse` is false: then it gives `approved`. Pass `rt` to read the parameter;
    with no `rt` the parameter is true (the stricter reading, OI-12).

    The applicant-requested flag is supplied by the caller; this function does not authenticate its evidence.
    """
    if decision == "approve":
        return "approved"
    if decision == "deny":
        return "denied"
    if decision == "counteroffer":
        return "counter_offered"
    if decision == "approve_reduced":
        if applicant_requested_lower_amount or not _reduced_is_adverse(rt):
            return "approved"
        return "counter_offered"
    raise WorkflowError(f"The decision '{decision}' is not known.")


def _reduced_is_adverse(rt: Runtime | None) -> bool:
    if rt is None:
        return True
    from los.rules.sources import DatabaseSource
    from los.suite_data import read_los_policy_adoption, read_los_setting

    day = rt.clock.today()
    source = DatabaseSource(rt.conn, rt.catalog, rt.params)
    binding = source.binding_status()
    if binding == "legacy":
        found = rt.params.get("reduced_approval_is_adverse", day)
        return True if found is None else bool(found[0])
    if binding == "matched":
        policy = read_los_policy_adoption(
            rt.conn, "lender.d03.separate_amounts", day, unit="none", selector="event_date", value_type="text"
        )
        if policy.bundle_id == source.matched_release() and policy.status == "before_adoption":
            found = rt.params.get("reduced_approval_is_adverse", day)
            return True if found is None else bool(found[0])
        if (
            policy.bundle_id == source.matched_release()
            and policy.status == "active"
            and policy.selected is not None
            and policy.selected.value == "requested and approved separately"
        ):
            row = read_los_setting(
                rt.conn,
                "policy.native.reduced_approval_is_adverse",
                day,
                unit="none",
                selector="effective_date",
                value_type="boolean",
            )
            if row is not None and row.bundle_id == source.matched_release() and row.value is True:
                return True
    raise ControlError("The dated reduced-approval policy needs review.", spec_ids=("WF-3",))
