"""The event log. Events are the facts of the workflow. Deadlines run from events.

Specification 3.10 and 6.2, requirement 021. An event row keeps two times: `occurred_at` (when it
happened in the world) and `recorded_at` (when the system learned of it). A row is never changed.
`record_event` commits the row, then calls the handlers (`@on_event`) in registration order.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from los.db.connection import transaction
from los.db.loader import reference_loader
from los.errors import FactError, WorkflowError
from los.runtime import Runtime
from los.spec import implements

ANY_EVENT = "*"
TRID_ELEMENTS = ("name", "income", "ssn", "property_address", "estimated_value", "loan_amount")
TRID_ELEMENT_EVENT = "EV-02"
TRID_APPLICATION_EVENT = "EV-03"

Handler = Callable[[Runtime, "Event"], None]

# {event type: handlers in registration order}. `"*"` holds the handlers for every event.
HANDLERS: dict[str, list[Handler]] = {}

# Event types that code adds with `register_event_type`: {name: definition}.
REGISTERED_TYPES: dict[str, str] = {}


@dataclass(frozen=True)
class Event:
    """One row of the event log."""

    event_id: int
    application_id: str
    event_type: str
    occurred_at: datetime
    recorded_at: datetime
    recorded_by: str
    payload: dict[str, Any] = field(default_factory=dict)
    evidence_document_ids: tuple[str, ...] = ()


_COLUMNS = "event_id, application_id, event_type, occurred_at, recorded_at, recorded_by, payload, evidence_document_ids"


def _event_of(row: sqlite3.Row) -> Event:
    return Event(
        event_id=row["event_id"],
        application_id=row["application_id"],
        event_type=row["event_type"],
        occurred_at=datetime.fromisoformat(row["occurred_at"]),
        recorded_at=datetime.fromisoformat(row["recorded_at"]),
        recorded_by=row["recorded_by"],
        payload=json.loads(row["payload"]),
        evidence_document_ids=tuple(json.loads(row["evidence_document_ids"])),
    )


@reference_loader("event_types.csv")
def _load_event_types(conn: sqlite3.Connection, path: Any) -> None:
    import csv

    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            conn.execute(
                "INSERT OR REPLACE INTO event_type (event_type, spec_id, definition) VALUES (?, ?, ?)",
                (row["event_type"], row["spec_id"], row["definition"]),
            )


def register_event_type(name: str, definition: str) -> None:
    """Add a plain event type from code. A later step uses it; it does not edit `event_types.csv`."""
    if not name:
        raise ValueError("an event type needs a name")
    REGISTERED_TYPES[name] = definition


def on_event(event_type: str) -> Callable[[Handler], Handler]:
    """Register `function(rt, event)` for one event type, or for every event with `"*"`."""

    def register(function: Handler) -> Handler:
        handlers = HANDLERS.setdefault(event_type, [])
        if function not in handlers:
            handlers.append(function)
        return function

    return register


def _known(rt: Runtime, event_type: str) -> bool:
    if event_type in REGISTERED_TYPES:
        return True
    row = rt.conn.execute("SELECT 1 FROM event_type WHERE event_type = ?", (event_type,)).fetchone()
    return row is not None


@implements("021")
def record_event(
    rt: Runtime,
    application_id: str,
    event_type: str,
    *,
    by: str,
    occurred_at: datetime | None = None,
    payload: dict[str, Any] | None = None,
    evidence: Iterable[str] = (),
) -> Event:
    """Write one event row, commit it, then call the handlers. Return the event.

    `occurred_at` defaults to the clock. `recorded_at` is always the clock.
    Raise `WorkflowError` for an unknown event type, `FactError` for a missing actor or application.
    """
    if not _known(rt, event_type):
        raise WorkflowError(f"The event type '{event_type}' is not known.")
    if not by:
        raise FactError("Say who recorded the event (by).")
    if rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
        raise FactError(f"The application '{application_id}' does not exist.")
    now = rt.clock.now()
    when = occurred_at if occurred_at is not None else now
    if when.tzinfo is None or when.utcoffset() is None:
        raise FactError("An event time needs a UTC offset.")
    with transaction(rt.conn):
        cursor = rt.conn.execute(
            "INSERT INTO event (application_id, event_type, occurred_at, recorded_at, recorded_by, payload, "
            "evidence_document_ids) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                application_id,
                event_type,
                when.isoformat(),
                now.isoformat(),
                by,
                json.dumps(payload or {}, sort_keys=True),
                json.dumps(list(evidence)),
            ),
        )
        row = rt.conn.execute(f"SELECT {_COLUMNS} FROM event WHERE event_id = ?", (cursor.lastrowid,)).fetchone()
    event = _event_of(row)
    _call_handlers(rt, event)
    return event


def _call_handlers(rt: Runtime, event: Event) -> None:
    """Call each handler. All run; the first error rises at the end. The event is already committed."""
    first_error: Exception | None = None
    for handler in [*HANDLERS.get(event.event_type, []), *HANDLERS.get(ANY_EVENT, [])]:
        try:
            handler(rt, event)
        except Exception as error:  # noqa: BLE001 - the event is stored; the error must still rise
            if first_error is None:
                first_error = error
    if first_error is not None:
        raise first_error


def events_of(rt: Runtime, application_id: str, event_type: str | None = None) -> list[Event]:
    """Return the events of an application, oldest first (by `occurred_at`, then by record order)."""
    sql = f"SELECT {_COLUMNS} FROM event WHERE application_id = ?"
    args: list[Any] = [application_id]
    if event_type is not None:
        sql += " AND event_type = ?"
        args.append(event_type)
    events = [_event_of(row) for row in rt.conn.execute(sql + " ORDER BY event_id", args).fetchall()]
    return sorted(events, key=lambda e: (e.occurred_at, e.event_id))


def first_event(rt: Runtime, application_id: str, event_type: str) -> Event | None:
    """Return the oldest event of a type, or `None`."""
    events = events_of(rt, application_id, event_type)
    return events[0] if events else None


def last_event(rt: Runtime, application_id: str, event_type: str | None = None) -> Event | None:
    """Return the newest event (of a type, when given), or `None`."""
    events = events_of(rt, application_id, event_type)
    return events[-1] if events else None


@implements("056")
def record_trid_element(
    rt: Runtime,
    application_id: str,
    element: str,
    *,
    by: str,
    occurred_at: datetime | None = None,
) -> Event:
    """Record EV-02 for one of the six TRID elements. The sixth different element derives EV-03.

    EV-03 is recorded once, with the `occurred_at` of the sixth distinct receipt. The fact
    `application.trid_application_at` gets the same time, with the source `system_derived`.
    """
    if element not in TRID_ELEMENTS:
        raise FactError(f"'{element}' is not a TRID element. The six are: {', '.join(TRID_ELEMENTS)}.")
    event = record_event(
        rt, application_id, TRID_ELEMENT_EVENT, by=by, occurred_at=occurred_at, payload={"element": element}
    )
    if first_event(rt, application_id, TRID_APPLICATION_EVENT) is not None:
        return event
    on_file = set()
    sixth = None
    for receipt in events_of(rt, application_id, TRID_ELEMENT_EVENT):
        name = receipt.payload.get("element")
        if name in TRID_ELEMENTS:
            on_file.add(name)
        if len(on_file) == len(TRID_ELEMENTS):
            sixth = receipt
            break
    if sixth is None:
        return event
    rt.store.set(
        "application",
        application_id,
        "trid_application_at",
        sixth.occurred_at,
        source="system_derived",
        collected_by=by,
    )
    record_event(
        rt,
        application_id,
        TRID_APPLICATION_EVENT,
        by=by,
        occurred_at=sixth.occurred_at,
        payload={"last_element": sixth.payload["element"]},
    )
    return event
