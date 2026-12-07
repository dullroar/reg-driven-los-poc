"""System operations: health, about, and the list of operations."""

from __future__ import annotations

from los.clock import FixedClock
from los.operations.registry import Call, all_operations, operation


@operation("system.health", "GET", "/health", summary="Check that the service and its database work", public=True)
def health(call: Call) -> dict:
    """Result: `{"status": "ok"}`. The query to the database fails when the database does not open."""
    call.rt.conn.execute("SELECT 1").fetchone()
    return {"status": "ok"}


@operation("system.about", "GET", "/about", summary="Institution name and the time of the clock", public=True)
def about(call: Call) -> dict:
    """Result: `{"institution_name": text, "now": ISO timestamp, "clock_is_fixed": bool}`."""
    found = call.rt.params.get("institution_name", call.rt.clock.today())
    return {
        "institution_name": found[0] if found else "",
        "now": call.rt.clock.now(),
        "clock_is_fixed": isinstance(call.rt.clock, FixedClock),
    }


@operation("system.operations", "GET", "/operations", summary="List each operation of the API", public=True)
def operations(call: Call) -> dict:
    """Result: `{"items": [{"name", "method", "path", "roles": [text], "public": bool, "summary", "body": {}}]}`.

    `path` is below `/api/v1`. `body` maps each field to its type text (a `?` at the end: optional).
    """
    return {
        "items": [
            {
                "name": op.name,
                "method": op.method,
                "path": op.path,
                "roles": list(op.roles),
                "public": op.public,
                "summary": op.summary,
                "body": dict(op.body),
            }
            for op in all_operations()
        ]
    }
