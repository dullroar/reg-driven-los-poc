"""Tasks: work that a person must do. A task opens once for each kind and reference.

A task of the kind `resolve_determination` has the reference `<rule ID>:<subject ID>`. Its title is text for a
person. `Task.fact_paths` gives the raw paths of the missing facts to a program.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, replace
from datetime import datetime

from los.db.connection import transaction
from los.errors import FactError
from los.runtime import Runtime
from los.spec import implements

RESOLVE_KIND = "resolve_determination"

_COLUMNS = "task_id, application_id, kind, title, spec_id, ref, due_at, status, created_at, closed_at, closed_by"


@dataclass(frozen=True)
class Task:
    """One row of the task table."""

    task_id: int
    application_id: str
    kind: str
    title: str
    spec_id: str
    ref: str
    due_at: datetime | None
    status: str
    created_at: datetime
    closed_at: datetime | None
    closed_by: str | None
    fact_paths: tuple[str, ...] = ()  # "entity:id:attribute" of each missing fact, for programs


def _time(text: str | None) -> datetime | None:
    return datetime.fromisoformat(text) if text else None


def _task_of(row: sqlite3.Row) -> Task:
    return Task(
        task_id=row["task_id"],
        application_id=row["application_id"],
        kind=row["kind"],
        title=row["title"],
        spec_id=row["spec_id"],
        ref=row["ref"],
        due_at=_time(row["due_at"]),
        status=row["status"],
        created_at=datetime.fromisoformat(row["created_at"]),
        closed_at=_time(row["closed_at"]),
        closed_by=row["closed_by"],
    )


def open_task(
    rt: Runtime,
    application_id: str,
    kind: str,
    title: str,
    *,
    spec_id: str = "",
    ref: str = "",
    due_at: datetime | None = None,
) -> int:
    """Open a task and return its id.

    An open task with the same `kind` and `ref` is returned, not doubled. It gets the new `title`, so that the title
    says what is missing now.
    """
    if not kind:
        raise FactError("A task needs a kind.")
    with transaction(rt.conn):
        row = rt.conn.execute(
            "SELECT task_id FROM task WHERE application_id = ? AND kind = ? AND ref = ? AND status = 'open'",
            (application_id, kind, ref),
        ).fetchone()
        if row is not None:
            rt.conn.execute("UPDATE task SET title = ? WHERE task_id = ?", (title, row["task_id"]))
            return int(row["task_id"])
        if rt.conn.execute("SELECT 1 FROM application WHERE id = ?", (application_id,)).fetchone() is None:
            raise FactError(f"The application '{application_id}' does not exist.")
        cursor = rt.conn.execute(
            "INSERT INTO task (application_id, kind, title, spec_id, ref, due_at, status, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 'open', ?)",
            (
                application_id,
                kind,
                title,
                spec_id,
                ref,
                due_at.isoformat() if due_at else None,
                rt.clock.now().isoformat(),
            ),
        )
        return int(cursor.lastrowid)  # type: ignore[arg-type]


def close_task(rt: Runtime, task_id: int, *, by: str) -> None:
    """Close one open task. A task that is already done stays as it is."""
    if not by:
        raise FactError("Say who closed the task (by).")
    with transaction(rt.conn):
        row = rt.conn.execute("SELECT kind, status FROM task WHERE task_id = ?", (task_id,)).fetchone()
        if row is not None and row["kind"] == "review_purpose_analysis" and row["status"] == "open":
            raise FactError("Confirm or replace the purpose analysis to close this task.", spec_ids=("AR-01",))
        rt.conn.execute(
            "UPDATE task SET status = 'done', closed_at = ?, closed_by = ? WHERE task_id = ? AND status = 'open'",
            (rt.clock.now().isoformat(), by, task_id),
        )


def close_tasks(rt: Runtime, application_id: str, kind: str, ref: str, *, by: str = "system", reason: str = "") -> int:
    """Close each open task of a kind and reference. Return how many closed. `reason` goes into the title."""
    note = f" Closed: {reason}" if reason else ""
    with transaction(rt.conn):
        cursor = rt.conn.execute(
            "UPDATE task SET status = 'done', closed_at = ?, closed_by = ?, title = title || ? "
            "WHERE application_id = ? AND kind = ? AND ref = ? AND status = 'open'",
            (rt.clock.now().isoformat(), by, note, application_id, kind, ref),
        )
        return cursor.rowcount


@implements("F-3", "DT-1")
def close_resolve_tasks(rt: Runtime, rule_id: str, subject_id: str, *, by: str, reason: str) -> int:
    """Close each open task that asks to resolve a rule for a subject, in each application. Return how many."""
    ref = f"{rule_id}:{subject_id}"
    rows = rt.conn.execute(
        "SELECT DISTINCT application_id FROM task WHERE kind = ? AND ref = ? AND status = 'open'", (RESOLVE_KIND, ref)
    ).fetchall()
    return sum(close_tasks(rt, row["application_id"], RESOLVE_KIND, ref, by=by, reason=reason) for row in rows)


def _fact_paths(rt: Runtime, task: Task) -> tuple[str, ...]:
    """The missing facts of the newest `indeterminate` determination that the task asked to resolve."""
    rule_id, _, subject_id = task.ref.partition(":")
    until = task.closed_at.isoformat() if task.closed_at else None
    row = rt.conn.execute(
        "SELECT missing_facts FROM determination WHERE rule_id = ? AND subject_id = ? AND outcome = 'indeterminate'"
        " AND (? IS NULL OR evaluated_at <= ?) ORDER BY determination_id DESC LIMIT 1",
        (rule_id, subject_id, until, until),
    ).fetchone()
    return tuple(json.loads(row["missing_facts"])) if row else ()


def tasks_of(rt: Runtime, application_id: str, status: str | None = "open") -> list[Task]:
    """Return the tasks of an application, oldest first. `status=None` returns all."""
    sql = f"SELECT {_COLUMNS} FROM task WHERE application_id = ?"
    args: list[str] = [application_id]
    if status is not None:
        sql += " AND status = ?"
        args.append(status)
    found = [_task_of(row) for row in rt.conn.execute(sql + " ORDER BY task_id", args).fetchall()]
    return [
        replace(task, fact_paths=_fact_paths(rt, task))
        if task.kind in {RESOLVE_KIND, "review_purpose_analysis"}
        else task
        for task in found
    ]
