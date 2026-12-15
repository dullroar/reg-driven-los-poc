"""Job operations: run the daily job by hand."""

from __future__ import annotations

from los.db.connection import transaction
from los.operations.registry import Call, operation
from los.services.daily import run_daily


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
    "missed_warnings" (internal warnings), "missed_legal_applications" (distinct application IDs for newly missed
    legal deadlines), "closed_incomplete":
    [application ID], "counteroffers_expired": [application ID], "escalations": [task ID]}`. The job is safe to
    run twice on one day. `hmda_year_policy_review` counts synthetic institution-years held because their
    dated year-end policy could not be established; it is not a reporter or filing determination."""
    conn = call.rt.conn
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
        try:
            summary = run_daily(call.rt, call.body.get("today"))
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
    else:
        with transaction(conn):
            summary = run_daily(call.rt, call.body.get("today"))
    return {
        "today": summary.today,
        "missed": summary.missed,
        "missed_legal": summary.missed_legal,
        "missed_legal_applications": summary.missed_legal_applications,
        "missed_warnings": summary.missed - summary.missed_legal,
        "closed_incomplete": summary.closed_incomplete,
        "counteroffers_expired": summary.counteroffers_expired,
        "escalations": summary.escalations,
        "hmda_year_policy_review": summary.hmda_year_policy_review,
    }
