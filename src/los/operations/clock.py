"""Clock operations: set the demonstration clock."""

from __future__ import annotations

from datetime import timedelta

from los.clock import FixedClock, SystemClock
from los.operations.registry import DEMO_NOW_KEY, BadRequest, Call, operation


@operation(
    "clock.set",
    "POST",
    "/clock",
    summary="Set, move or clear the demonstration clock (give exactly one of the three fields)",
    roles=("administrator",),
    body={"now": "Timestamp?", "advance_days": "Int?", "clear": "Bool?"},
)
def set_clock(call: Call) -> dict:
    """Result: `{"now": ISO timestamp, "clock_is_fixed": bool}`.

    `now` sets the clock. `advance_days` moves it. `clear: true` goes back to the system clock.
    """
    given = [key for key in ("now", "advance_days", "clear") if key in call.body]
    if len(given) != 1:
        raise BadRequest(
            "give exactly one of now, advance_days and clear", {key: "give one field only" for key in given}
        )
    conn = call.rt.conn
    if "clear" in call.body:
        if call.body["clear"] is not True:
            raise BadRequest("clear must be true", {"clear": "must be true"})
        conn.execute("DELETE FROM app_setting WHERE key = ?", (DEMO_NOW_KEY,))
        call.rt.clock = SystemClock()
    else:
        moment = (
            call.body["now"] if "now" in call.body else call.rt.clock.now() + timedelta(days=call.body["advance_days"])
        )
        conn.execute(
            "INSERT INTO app_setting (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
            (DEMO_NOW_KEY, moment.isoformat()),
        )
        call.rt.clock = FixedClock(moment)
    return {"now": call.rt.clock.now(), "clock_is_fixed": isinstance(call.rt.clock, FixedClock)}
