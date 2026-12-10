"""HMDA snapshots protect captured lineage when a quarter is locked."""

import sqlite3

import pytest

from los.db.schema import init_db


def test_hmda_register_lineage_upgrade_and_locked_immutability(conn, catalog):
    conn.execute(
        "INSERT INTO hmda_register_row VALUES (?, ?, ?, ?, ?, ?, ?)", ("app", "request", "2027Q1", "{}", 1, "[]", "now")
    )
    init_db(conn, catalog)
    assert conn.execute("SELECT count(*) FROM hmda_register_lineage").fetchone()[0] == 0
    conn.execute("INSERT INTO hmda_register_lineage VALUES (?, ?, ?)", ("request", "2027Q1", '{"amount": []}'))
    conn.execute("UPDATE hmda_register_lineage SET sources = ? WHERE credit_request_id = ?", ("{}", "request"))
    conn.execute("DELETE FROM hmda_register_row WHERE credit_request_id = ?", ("request",))
    assert conn.execute("SELECT count(*) FROM hmda_register_lineage").fetchone()[0] == 0
    conn.execute(
        "INSERT INTO hmda_register_row VALUES (?, ?, ?, ?, ?, ?, ?)", ("app", "request", "2027Q1", "{}", 1, "[]", "now")
    )
    conn.execute("INSERT INTO hmda_register_lineage VALUES (?, ?, ?)", ("request", "2027Q1", "{}"))
    conn.execute("INSERT INTO hmda_quarter_lock VALUES (?, ?, ?)", ("2027Q1", "now", "user"))
    for statement in (
        'UPDATE hmda_register_row SET "row" = "changed"',
        "DELETE FROM hmda_register_row",
        "INSERT INTO hmda_register_row VALUES ('app', 'other', '2027Q1', '{}', 1, '[]', 'now')",
        "UPDATE hmda_register_lineage SET sources = '{\"x\": []}'",
        "DELETE FROM hmda_register_lineage",
        "INSERT INTO hmda_register_lineage VALUES ('request', '2027Q1', '{}')",
        "DELETE FROM hmda_quarter_lock",
        "UPDATE hmda_quarter_lock SET locked_by = 'other'",
    ):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(statement)


def test_hmda_register_lineage_rejects_missing_parent_and_non_object(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO hmda_register_lineage VALUES (?, ?, ?)", ("missing", "2027Q1", "{}"))
    conn.execute(
        "INSERT INTO hmda_register_row VALUES (?, ?, ?, ?, ?, ?, ?)", ("app", "request", "2027Q1", "{}", 1, "[]", "now")
    )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO hmda_register_lineage VALUES (?, ?, ?)", ("request", "2027Q1", "[]"))


def test_hmda_register_lineage_legacy_locked_row_has_no_fabricated_manifest(conn, catalog):
    # Simulate an old database before the new table existed.
    conn.execute("DROP TABLE hmda_register_lineage")
    conn.execute(
        "INSERT INTO hmda_register_row VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("old-app", "old-request", "2026Q4", '{"old": true}', 1, "[]", "then"),
    )
    conn.execute("INSERT INTO hmda_quarter_lock VALUES (?, ?, ?)", ("2026Q4", "then", "user"))
    init_db(conn, catalog)
    assert conn.execute("SELECT sources FROM hmda_register_lineage").fetchone() is None
    assert conn.execute('SELECT "row" FROM hmda_register_row').fetchone()[0] == '{"old": true}'
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO hmda_register_lineage VALUES (?, ?, ?)", ("old-request", "2026Q4", "{}"))
