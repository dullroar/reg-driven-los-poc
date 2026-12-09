"""Ordered terminal-file state shared by deadline projections."""

from dataclasses import dataclass

from los.runtime import Runtime
from los.workflow.events import Event, events_of

# a03 adds its independently specified rows here, not a second lifecycle.
CLOSING_ONLY = frozenset({"DL-24", "DL-25"})


@dataclass(frozen=True)
class Lifecycle:
    """The current terminal act and the most recent effective denial reversal."""

    terminal: str | None = None
    terminal_event: Event | None = None
    epoch: Event | None = None
    reversals: tuple[tuple[Event, Event], ...] = ()


def lifecycle(rt: Runtime, application_id: str) -> Lifecycle:
    """Read the terminal acts in occurrence order, with event ID breaking ties."""
    terminal = None
    terminal_event = None
    epoch = None
    reversals: list[tuple[Event, Event]] = []
    relevant = [
        event for kind in ("EV-10", "EV-12", "committee_decision_made") for event in events_of(rt, application_id, kind)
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
    return Lifecycle(terminal, terminal_event, epoch, tuple(reversals))


def closing_duty_ended(rt: Runtime, application_id: str, rule_id: str, *, state: Lifecycle | None = None) -> bool:
    """A future closing-only duty ends on denial or withdrawal."""
    return rule_id in CLOSING_ONLY and (state or lifecycle(rt, application_id)).terminal is not None
