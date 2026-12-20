"""The daily job (specification Part II sections 6.1 and 7.2: DL-09a, DL-10, DL-R1, DL-R2).

`run_daily` does five things, in this order: mark the deadlines that passed as `missed`; refresh the class O
warnings; close each `incomplete` application whose cure period ended; expire each counteroffer that passed its
date; open an escalation task for each class M deadline that is due today. The job is safe to run twice on
one day: each step looks at the state and does nothing when the work is done.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import los.deadlines.conditions  # noqa: F401 - the imports register the deadline functions and the event types
import los.deadlines.engine  # noqa: F401
import los.deadlines.notice_clocks  # noqa: F401
import los.deadlines.trid  # noqa: F401
from los.clock import INSTITUTION_ZONE
from los.deadlines.engine import load_rules, mark_missed
from los.deadlines.notice_clocks import annual_due_for_year, incomplete_notice_proved, warnings
from los.runtime import Runtime
from los.spec import implements
from los.suite_data import read_los_policy_adoption
from los.workflow.events import events_of, last_event
from los.workflow.states import status_of, transition
from los.workflow.tasks import open_task

SYSTEM_USER = "system"
CURE_RULE = "DL-09a"
ESCALATION_TASK = "deadline_escalation"


@dataclass(frozen=True)
class Summary:
    """What one run of the daily job did."""

    today: date
    missed: int = 0
    closed_incomplete: list[str] = field(default_factory=list)
    counteroffers_expired: list[str] = field(default_factory=list)
    escalations: list[int] = field(default_factory=list)
    missed_legal: int = 0
    missed_legal_applications: list[str] = field(default_factory=list)
    hmda_year_policy_review: int = 0


def _application_ids(rt: Runtime) -> list[str]:
    return [row["id"] for row in rt.conn.execute("SELECT id FROM application ORDER BY rowid").fetchall()]


@implements("DL-09a")
def _close_incomplete(rt: Runtime, today: date) -> list[str]:
    """Close an `incomplete` application on the day after its cure period (DL-09a). The last day is still open.

    Only a notice recorded after the latest change to `incomplete` counts. The cure period of an earlier notice
    does not close an application that became incomplete again.
    """
    closed = []
    for application_id in _application_ids(rt):
        if status_of(rt, application_id) != "incomplete":
            continue
        marked = last_event(rt, application_id, "state_changed")
        rows = rt.conn.execute(
            "SELECT due_at, trigger_event_id FROM deadline WHERE application_id = ? AND deadline_rule_id = ?"
            " AND class = 'M'"
            " AND due_at IS NOT NULL AND trigger_event_id > ? ORDER BY deadline_id DESC",
            (application_id, CURE_RULE, marked.event_id if marked is not None else 0),
        ).fetchall()
        if not rows:
            continue
        triggers = {
            event.event_id: event
            for kind in ("notice_sent:N-02", "notice_of_incompleteness_sent")
            for event in events_of(rt, application_id, kind)
        }
        due = None
        for row in rows:
            trigger = triggers.get(row["trigger_event_id"])
            if trigger is None:
                continue
            proved, stated_due = incomplete_notice_proved(rt, application_id, trigger)
            if proved:
                due = stated_due or date.fromisoformat(row["due_at"])
                break
        if due is None or due >= today:
            continue
        transition(
            rt, application_id, "closed_incomplete", by=SYSTEM_USER, reason="The period to supply the items ended."
        )
        closed.append(application_id)
    return closed


@implements("DL-10")
def _expire_counteroffers(rt: Runtime, today: date) -> list[str]:
    """Deny an application whose counteroffer date passed. DL-10 (the adverse action notice) follows from the offer."""
    expired = []
    for application_id in _application_ids(rt):
        if status_of(rt, application_id) != "counter_offered":
            continue
        latest: tuple[str, date] | None = None
        for row in rt.conn.execute("SELECT id FROM credit_decision WHERE application_id = ?", (application_id,)):
            expires = rt.store.get("credit_decision", row["id"], "counteroffer_expires_at")
            decided = rt.store.get("credit_decision", row["id"], "decided_at")
            if expires is not None:
                key = str(decided.value) if decided is not None else ""
                if latest is None or key >= latest[0]:
                    latest = (key, expires.value)
        if latest is None or latest[1] >= today:
            continue
        transition(rt, application_id, "denied", by=SYSTEM_USER, reason="The counteroffer expired.")
        expired.append(application_id)
    return expired


def _escalate(rt: Runtime, today: date) -> list[int]:
    """Open a task for each open class M deadline that is due today. A `not_before` row is not a deadline."""
    waiting = {rule.spec_id for rule in load_rules(rt.reference_dir) if rule.method == "not_before"}
    due_at = datetime.combine(today, time(23, 59), tzinfo=rt.clock.now().tzinfo)
    tasks = []
    for row in rt.conn.execute(
        "SELECT deadline_id, application_id, deadline_rule_id FROM deadline WHERE class = 'M' AND status = 'open'"
        " AND due_at = ? ORDER BY deadline_id",
        (today.isoformat(),),
    ).fetchall():
        if row["deadline_rule_id"] in waiting:
            continue
        tasks.append(
            open_task(
                rt,
                row["application_id"],
                ESCALATION_TASK,
                f"The deadline {row['deadline_rule_id']} is due today",
                spec_id=row["deadline_rule_id"],
                ref=str(row["deadline_id"]),
                due_at=due_at,
            )
        )
    return tasks


def run_daily(rt: Runtime, today: date | None = None) -> Summary:
    """Run the daily job for `today` (default: the clock date) and return what it did."""
    day = today if today is not None else rt.clock.today()
    hmda_year_policy_review = _year_end(rt, day)
    open_legal = {
        row[0] for row in rt.conn.execute("SELECT deadline_id FROM deadline WHERE status = 'open' AND class = 'M'")
    }
    missed = mark_missed(rt, day)
    newly_missed = [
        row
        for row in rt.conn.execute(
            "SELECT deadline_id, application_id FROM deadline WHERE status = 'missed' AND class = 'M'"
        )
        if row[0] in open_legal
    ]
    for application_id in _application_ids(rt):
        warnings(rt, application_id)
    closed = _close_incomplete(rt, day)
    expired = _expire_counteroffers(rt, day)
    escalations = _escalate(rt, day)
    return Summary(
        day,
        missed,
        closed,
        expired,
        escalations,
        len(newly_missed),
        sorted({row[1] for row in newly_missed}),
        hmda_year_policy_review,
    )


def _year_end(rt: Runtime, day: date) -> int:
    """Record supported synthetic institution-years after actual year end."""
    now = rt.clock.now()
    actual_day = now.astimezone(ZoneInfo(INSTITUTION_ZONE)).date()
    cutoff = min(day, actual_day)
    review = 0
    for row in rt.conn.execute(
        "SELECT institution_id, reporting_year FROM hmda_year_scope WHERE reporter='reporter' "
        "AND reporting_year < ? ORDER BY institution_id, reporting_year",
        (cutoff.year,),
    ).fetchall():
        year = row["reporting_year"]
        if rt.conn.execute(
            "SELECT 1 FROM hmda_year_event WHERE institution_id=? AND reporting_year=?",
            (row["institution_id"], year),
        ).fetchone():
            continue
        policies = {
            "lender.d13.institution_year_job": (
                "first daily run after year end once per institution-year, effective year end"
            ),
            "lender.d13.reporter_scope": (
                "fictional closed-end supported year and entity; no voluntary low-volume reporting"
            ),
        }
        selected = [
            read_los_policy_adoption(
                rt.conn, key, date(year, 12, 31), unit="none", selector="event_date", value_type="text"
            )
            for key in policies
        ]
        if any(
            state.status != "before_adoption"
            and not (state.status == "active" and state.selected is not None and state.selected.value == expected)
            for state, expected in zip(selected, policies.values(), strict=True)
        ):
            review += 1
            continue
        due = annual_due_for_year(year, rt=rt)
        if due is None:
            review += 1
            continue
        rt.conn.execute(
            "INSERT OR IGNORE INTO hmda_year_event VALUES (?, ?, 'reporting_year_ended', ?, ?, ?, ?)",
            (
                row["institution_id"],
                year,
                date(year, 12, 31).isoformat(),
                now.isoformat(),
                now.isoformat(),
                due.isoformat(),
            ),
        )
    return review
