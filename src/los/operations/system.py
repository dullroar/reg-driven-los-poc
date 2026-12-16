"""System operations: health, about, and the list of operations."""

from __future__ import annotations

from los.clock import FixedClock
from los.db.loader import LoadError, checked_role_catalog
from los.errors import FactError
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


@operation("system.roles", "GET", "/roles", summary="List the system roles with their labels", public=True)
def roles(call: Call) -> dict:
    """Result: `{"items": [{"role", "label", "description", "read_only": bool}]}`, in the order of the role file."""
    rows = list(
        call.rt.conn.execute("SELECT role, label, description, read_only FROM app_role ORDER BY sort_order, role")
    )
    try:
        catalog = checked_role_catalog(call.rt.conn, call.rt.clock.today(), include_details=True)
    except LoadError as error:
        raise FactError(str(error)) from None
    if catalog is None:
        return {
            "items": [
                {
                    "role": row["role"],
                    "label": row["label"],
                    "description": row["description"],
                    "read_only": bool(row["read_only"]),
                }
                for row in rows
            ]
        }
    native = {row["role"]: row for row in rows}
    ordered = sorted(
        (row for role, row in catalog.items() if role in native), key=lambda row: (int(row["sort_order"]), row["role"])
    )
    return {
        "items": [
            {
                "role": row["role"],
                "label": row["label"],
                "description": row["description"],
                "read_only": bool(native[row["role"]]["read_only"]) or row["read_only"] == "Y",
            }
            for row in ordered
        ]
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
