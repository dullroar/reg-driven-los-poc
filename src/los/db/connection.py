"""The database connection and the transaction helper."""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

DEFAULT_DB_PATH = "var/los.sqlite3"


def default_path() -> str:
    """Return the path in the environment variable `LOS_DB`, else `var/los.sqlite3`."""
    return os.environ.get("LOS_DB") or DEFAULT_DB_PATH


def connect(path: str | Path | None = None) -> sqlite3.Connection:
    """Open the database at `path` (default: `default_path()`). `":memory:"` gives a new in-memory database.

    Rows are `sqlite3.Row`. Foreign keys are on. The module does not open transactions by itself:
    use `transaction(conn)` for a unit of work.
    """
    conn = sqlite3.connect(str(path) if path is not None else default_path(), isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Run a block in one transaction: commit when the block ends, roll back when it raises.

    A nested use joins the open transaction: only the outer block commits or rolls back.
    """
    if conn.in_transaction:
        yield conn
        return
    conn.execute("BEGIN")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")
