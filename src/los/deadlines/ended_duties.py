"""Ordered terminal-file state shared by deadline projections."""

from dataclasses import dataclass

from los.runtime import Runtime
from los.workflow.events import Event, events_of

PRIOR_TO_EXTENSION = frozenset({"DL-17", "DL-26", "DL-27", "DL-28", "DL-29", "DL-33", "DL-34"})
CLOSING_ONLY = frozenset({"DL-24", "DL-25"}) | PRIOR_TO_EXTENSION


@dataclass(frozen=True)
class Lifecycle:
    """The current terminal act and the most recent effective denial reversal."""

    terminal: str | None = None
    terminal_event: Event | None = None
    epoch: Event | None = None
    reversals: tuple[tuple[Event, Event], ...] = ()
    extension_possible: bool = False


def _extension_possible(rt: Runtime, application_id: str, terminal_event: Event) -> bool:
    """Do not close duties when recorded facts could establish a commitment or an extension."""
    requests = rt.conn.execute("SELECT id FROM credit_request WHERE application_id = ?", (application_id,)).fetchall()
    if not requests:
        return True
    if "affected_request_ids" not in terminal_event.payload and len(requests) > 1:
        return True
    if "affected_request_ids" in terminal_event.payload:
        scope = terminal_event.payload["affected_request_ids"]
        if not isinstance(scope, list) or any(not isinstance(item, str) for item in scope):
            return True
        if set(scope) != {row["id"] for row in requests}:
            return True
    if any(rt.store.get("credit_request", row["id"], "commitment_amount") is not None for row in requests):
        return True  # An amount alone does not establish or rule out a binding commitment.
    if rt.conn.execute(
        "SELECT 1 FROM loan l JOIN credit_request r ON r.id = l.credit_request_id WHERE r.application_id = ? LIMIT 1",
        (application_id,),
    ).fetchone():
        return True
    if rt.conn.execute(
        "SELECT 1 FROM term_set t JOIN credit_request r ON r.id = t.credit_request_id"
        " WHERE r.application_id = ? AND t.stage IN ('executed', 'booked') LIMIT 1",
        (application_id,),
    ).fetchone():
        return True
    for kind in ("EV-16", "EV-17", "counteroffer_accepted"):
        if events_of(rt, application_id, kind):
            return True
    for event in events_of(rt, application_id, "state_changed"):
        if (
            event.payload.get("from") == "approved"
            and event.payload.get("to") == "closing_prep"
            and event.payload.get("reason") == "Commitment accepted."
        ):
            return True
    return False


def lifecycle(rt: Runtime, application_id: str) -> Lifecycle:
    """Read the terminal acts in occurrence order, with event ID breaking ties."""
    terminal = None
    terminal_event = None
    epoch = None
    reversals: list[tuple[Event, Event]] = []
    relevant = [
        event
        for kind in ("EV-10", "EV-12", "committee_decision_made")
        for event in events_of(rt, application_id, kind)
        if not (event.event_type == "EV-10" and event.recorded_at > rt.clock.now())
    ]
    for event in sorted(relevant, key=lambda item: (item.occurred_at, item.event_id)):
        if event.event_type == "EV-10" and event.payload.get("decision") == "deny" and terminal != "withdrawn":
            terminal, terminal_event = "denied", event
        elif event.event_type == "EV-12":
            terminal, terminal_event = "withdrawn", event
        elif (
            event.event_type == "committee_decision_made"
            and event.payload.get("upheld") is False
            and terminal == "denied"
        ):
            assert terminal_event is not None
            reversals.append((event, terminal_event))
            terminal, terminal_event, epoch = None, None, event
    extension = _extension_possible(rt, application_id, terminal_event) if terminal_event is not None else False
    return Lifecycle(terminal, terminal_event, epoch, tuple(reversals), extension)


def closing_duty_ended(rt: Runtime, application_id: str, rule_id: str, *, state: Lifecycle | None = None) -> bool:
    """A future closing-only duty ends on denial or withdrawal."""
    if rule_id not in CLOSING_ONLY:
        return False
    current = state or lifecycle(rt, application_id)
    return current.terminal is not None and (rule_id not in PRIOR_TO_EXTENSION or not current.extension_possible)
