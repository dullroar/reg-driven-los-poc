"""Tests of the schema: the fact table, its triggers and `init_db`."""

import sqlite3

import pytest

from los.cli import main
from los.db.connection import connect, default_path, transaction
from los.db.schema import init_db, parent_table

pytestmark = pytest.mark.spec("F-2")

NOW = "2027-03-01T09:00:00-06:00"


def add_party(conn, party_id="P1"):
    conn.execute("INSERT INTO party (id, created_at, created_by) VALUES (?, ?, 'u1')", (party_id, NOW))


def add_fact(conn, value="Ada Farm LLC", entity_id="P1", attribute="legal_name"):
    cursor = conn.execute(
        "INSERT INTO fact (entity, entity_id, attribute, value, source, collected_at, collected_by,"
        " verification_status) VALUES ('party', ?, ?, ?, 'applicant_stated', ?, 'u1', 'unverified')",
        (entity_id, attribute, value, NOW),
    )
    return cursor.lastrowid


def test_connection_settings(conn):
    assert conn.row_factory is sqlite3.Row
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_default_path(monkeypatch):
    monkeypatch.delenv("LOS_DB", raising=False)
    assert default_path() == "var/los.sqlite3"
    monkeypatch.setenv("LOS_DB", "x/y.sqlite3")
    assert default_path() == "x/y.sqlite3"


def test_transaction_commits_and_rolls_back(conn):
    with transaction(conn):
        add_party(conn, "P1")
    with pytest.raises(RuntimeError), transaction(conn):
        add_party(conn, "P2")
        raise RuntimeError("stop")
    ids = [row["id"] for row in conn.execute("SELECT id FROM party")]
    assert ids == ["P1"]


def test_key_table_has_a_foreign_key_for_each_parent(conn):
    conn.execute("INSERT INTO application (id, created_at, created_by) VALUES ('A1', ?, 'u1')", (NOW,))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('C1', 'none', ?, 'u1')",
            (NOW,),
        )
    conn.execute(
        "INSERT INTO credit_request (id, application_id, created_at, created_by) VALUES ('C1', 'A1', ?, 'u1')", (NOW,)
    )


def test_party_relationship_parents_point_to_party(conn, catalog):
    names = {entity.entity for entity in catalog.entities()}
    assert parent_table("from_party_id", names) == "party"
    assert parent_table("to_party_id", names) == "party"
    with pytest.raises(ValueError):
        parent_table("nothing_id", names)


def test_delete_is_refused(conn):
    add_party(conn)
    fact_id = add_fact(conn)
    with pytest.raises(sqlite3.IntegrityError, match="never deleted"):
        conn.execute("DELETE FROM fact WHERE fact_id = ?", (fact_id,))


def test_value_change_is_refused(conn):
    add_party(conn)
    fact_id = add_fact(conn)
    with pytest.raises(sqlite3.IntegrityError, match="never overwritten"):
        conn.execute("UPDATE fact SET value = 'Other' WHERE fact_id = ?", (fact_id,))
    with pytest.raises(sqlite3.IntegrityError, match="never overwritten"):
        conn.execute(
            "UPDATE fact SET value = 'Other', superseded_at = ?, changed_by = 'u2' WHERE fact_id = ?", (NOW, fact_id)
        )
    assert conn.execute("SELECT value FROM fact WHERE fact_id = ?", (fact_id,)).fetchone()[0] == "Ada Farm LLC"


def test_a_superseded_row_cannot_change_again(conn):
    add_party(conn)
    fact_id = add_fact(conn)
    conn.execute(
        "UPDATE fact SET superseded_at = ?, changed_by = 'u2', change_reason = 'fix' WHERE fact_id = ?", (NOW, fact_id)
    )
    with pytest.raises(sqlite3.IntegrityError, match="never overwritten"):
        conn.execute("UPDATE fact SET change_reason = 'again' WHERE fact_id = ?", (fact_id,))


def test_supersession_needs_the_person(conn):
    add_party(conn)
    fact_id = add_fact(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE fact SET superseded_at = ? WHERE fact_id = ?", (NOW, fact_id))


def test_second_current_row_is_refused(conn):
    add_party(conn)
    add_fact(conn)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        add_fact(conn, "Other")


def test_new_version_after_supersession(conn):
    add_party(conn)
    old = add_fact(conn)
    with transaction(conn):
        conn.execute(
            "UPDATE fact SET superseded_at = ?, changed_by = 'u2', change_reason = 'fix' WHERE fact_id = ?", (NOW, old)
        )
        add_fact(conn, "Other")
    assert conn.execute("SELECT count(*) FROM fact").fetchone()[0] == 2


def test_source_is_checked(conn):
    add_party(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO fact (entity, entity_id, attribute, value, source, collected_at, collected_by,"
            " verification_status) VALUES ('party', 'P1', 'x', 'v', 'guess', ?, 'u1', 'unverified')",
            (NOW,),
        )


def test_init_db_twice_is_safe(catalog):
    connection = connect(":memory:")
    first = init_db(connection, catalog)
    add_party(connection)
    add_fact(connection)
    before = connection.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
    second = init_db(connection, catalog)
    after = connection.execute("SELECT type, name, sql FROM sqlite_master ORDER BY name").fetchall()
    assert first == second
    assert [tuple(row) for row in before] == [tuple(row) for row in after]
    assert connection.execute("SELECT count(*) FROM fact").fetchone()[0] == 1


def test_reference_tables(conn):
    conn.execute("INSERT INTO app_user (user_id, display_name, roles) VALUES ('u1', 'Ada', '[\"officer\"]')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO app_user (user_id, display_name, roles) VALUES ('u2', 'Bo', 'officer')")
    conn.execute("INSERT INTO code_set (code_set, code, label) VALUES ('s', 'c', 'C')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO code_set (code_set, code, label) VALUES ('s', 'c', 'C')")


def test_init_db_command(tmp_path, capsys):
    path = tmp_path / "sub" / "test.sqlite3"
    assert main(["init-db", "--db", str(path)]) == 0
    assert "tables" in capsys.readouterr().out
    assert path.is_file()
