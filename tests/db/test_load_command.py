"""Tests that `los load` fills the tables of the plug-in loaders (event types and delegations)."""

from __future__ import annotations

from pathlib import Path

from los.cli import main
from los.db.connection import connect

SEED = Path(__file__).resolve().parents[1] / "fixtures" / "seed"


def test_load_fills_event_type_and_delegation(tmp_path):
    db = tmp_path / "load.sqlite3"
    assert main(["load", "--db", str(db), "--seed", str(SEED)]) == 0
    conn = connect(db)
    try:
        assert conn.execute("SELECT count(*) FROM event_type").fetchone()[0] > 0
        assert conn.execute("SELECT count(*) FROM delegation").fetchone()[0] > 0
        known = conn.execute("SELECT 1 FROM event_type WHERE event_type = 'determinations_changed'").fetchone()
        assert known is not None
    finally:
        conn.close()
