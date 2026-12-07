"""The command `los daily`: run the daily job (missed deadlines, expired periods, escalation tasks)."""

from __future__ import annotations

from datetime import date


def register(subparsers) -> None:
    parser = subparsers.add_parser("daily", help="run the daily job: missed deadlines, expired periods, escalations")
    parser.add_argument("--db", default=None, help="path of the database file (default: LOS_DB, else var/los.sqlite3)")
    parser.add_argument("--today", default=None, help="the day to run for, as YYYY-MM-DD (default: today of the clock)")
    parser.set_defaults(handler=run)


def run(args) -> int:
    from los.errors import LosError
    from los.operations.registry import open_session
    from los.services.daily import run_daily

    try:
        today = date.fromisoformat(args.today) if args.today else None
    except ValueError:
        print(f"--today: '{args.today}' is not a date. Use YYYY-MM-DD.")
        return 1
    # The session reads the demonstration clock, as the operation `jobs.run_daily` does.
    try:
        with open_session(args.db) as rt:
            summary = run_daily(rt, today)
    except LosError as error:
        print(f"daily failed: {error}")
        return 1
    print(
        f"{summary.today.isoformat()}: {summary.missed} deadlines missed, "
        f"{len(summary.closed_incomplete)} incomplete applications closed, "
        f"{len(summary.counteroffers_expired)} counteroffers expired, "
        f"{len(summary.escalations)} escalation tasks"
    )
    return 0
