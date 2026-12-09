"""Job operations: run the daily job by hand."""

from __future__ import annotations

from los.operations.registry import Call, operation
from los.services.daily import run_daily


def _missed_warnings(call: Call) -> int:
    sql = "SELECT COUNT(*) FROM deadline WHERE status = 'missed' AND class = 'O'"
    return call.rt.conn.execute(sql).fetchone()[0]  # read model


@operation(
    "jobs.run_daily",
    "POST",
    "/jobs/daily",
    summary="Run the daily job (missed deadlines, warnings, cure periods, counteroffers, escalations)",
    roles=("administrator",),
    body={"today": "Date?"},
)
def run_daily_job(call: Call) -> dict:
    """Body: `today` (a date, default the clock date). Result: `{"today", "missed" (all rows), "missed_legal",
    "missed_warnings" (internal warnings, not legal deadlines), "closed_incomplete":
    [application ID], "counteroffers_expired": [application ID], "escalations": [task ID]}`. The job is safe to
    run twice on one day."""
    before = _missed_warnings(call)
    summary = run_daily(call.rt, call.body.get("today"))
    warnings = _missed_warnings(call) - before
    return {
        "today": summary.today,
        "missed": summary.missed,
        "missed_legal": summary.missed - warnings,
        "missed_warnings": warnings,
        "closed_incomplete": summary.closed_incomplete,
        "counteroffers_expired": summary.counteroffers_expired,
        "escalations": summary.escalations,
    }
