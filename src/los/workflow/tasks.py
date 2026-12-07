"""Tasks: work that a person must do. A task opens once for each kind and reference."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from los.db.connection import transaction
from los.errors import FactError
from los.runtime import Runtime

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
    """Open a task and return its id. An open task with the same `kind` and `ref` is returned, not doubled."""
    if not kind:
        raise FactError("A task needs a kind.")
    with transaction(rt.conn):
        row = rt.conn.execute(
            "SELECT task_id FROM task WHERE application_id = ? AND kind = ? AND ref = ? AND status = 'open'",
            (application_id, kind, ref),
        ).fetchone()
        if row is not None:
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
        rt.conn.execute(
            "UPDATE task SET status = 'done', closed_at = ?, closed_by = ? WHERE task_id = ? AND status = 'open'",
            (rt.clock.now().isoformat(), by, task_id),
        )


def close_tasks(rt: Runtime, application_id: str, kind: str, ref: str, *, by: str = "system") -> int:
    """Close each open task of a kind and reference. Return how many closed."""
    with transaction(rt.conn):
        cursor = rt.conn.execute(
            "UPDATE task SET status = 'done', closed_at = ?, closed_by = ? "
            "WHERE application_id = ? AND kind = ? AND ref = ? AND status = 'open'",
            (rt.clock.now().isoformat(), by, application_id, kind, ref),
        )
        return cursor.rowcount


def tasks_of(rt: Runtime, application_id: str, status: str | None = "open") -> list[Task]:
    """Return the tasks of an application, oldest first. `status=None` returns all."""
    sql = f"SELECT {_COLUMNS} FROM task WHERE application_id = ?"
    args: list[str] = [application_id]
    if status is not None:
        sql += " AND status = ?"
        args.append(status)
    return [_task_of(row) for row in rt.conn.execute(sql + " ORDER BY task_id", args).fetchall()]
