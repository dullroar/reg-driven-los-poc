"""Tests of the generated views."""

import pytest

from los.db.views import quote_identifier, view_entities, view_name, view_sql

pytestmark = pytest.mark.spec("F-2", "MI-2")

NOW = "2027-03-01T09:00:00-06:00"


def set_fact(conn, entity, entity_id, attribute, value):
    conn.execute(
        "UPDATE fact SET superseded_at = ?, changed_by = 'u2', change_reason = 'change'"
        " WHERE entity = ? AND entity_id = ? AND attribute = ? AND superseded_at IS NULL",
        (NOW, entity, entity_id, attribute),
    )
    conn.execute(
        "INSERT INTO fact (entity, entity_id, attribute, value, source, collected_at, collected_by,"
        " verification_status) VALUES (?, ?, ?, ?, 'applicant_stated', ?, 'u1', 'unverified')",
        (entity, entity_id, attribute, value, NOW),
    )


def view_names(conn):
    return {row["name"] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'view'")}


def test_each_unrestricted_entity_has_a_view(conn, catalog):
    expected = {view_name(entity.entity) for entity in catalog.entities() if not entity.restricted}
    assert view_names(conn) == expected


def test_restricted_entity_has_no_view(conn, catalog):
    restricted = [entity.entity for entity in catalog.entities() if entity.restricted]
    assert "monitoring_information" in restricted
    for name in restricted:
        assert view_name(name) not in view_names(conn)
    assert [e.entity for e in view_entities(catalog)] == [e.entity for e in catalog.entities() if not e.restricted]


def test_view_columns_follow_the_catalog(conn, catalog):
    columns = [row["name"] for row in conn.execute('PRAGMA table_info("address_current")')]
    assert columns[:2] == ["id", "party_id"]
    attributes = [a.attribute for a in catalog.attributes("address") if a.attribute not in columns[:2]]
    assert columns[2:] == attributes


def test_view_shows_the_current_value_after_a_change(conn):
    conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P1', ?, 'u1')", (NOW,))
    conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P2', ?, 'u1')", (NOW,))
    set_fact(conn, "party", "P1", "legal_name", "Ada Farm LLC")
    set_fact(conn, "party", "P2", "legal_name", "Bo Ranch")
    row = conn.execute("SELECT * FROM party_current WHERE id = 'P1'").fetchone()
    assert row["legal_name"] == "Ada Farm LLC"
    assert row["tax_id"] is None
    set_fact(conn, "party", "P1", "legal_name", "Ada Farm Inc")
    rows = {r["id"]: r["legal_name"] for r in conn.execute("SELECT * FROM party_current")}
    assert rows == {"P1": "Ada Farm Inc", "P2": "Bo Ranch"}


def test_view_has_one_row_for_each_entity_row_and_keeps_parents(conn):
    conn.execute("INSERT INTO party (id, created_at, created_by) VALUES ('P1', ?, 'u1')", (NOW,))
    conn.execute("INSERT INTO address (id, party_id, created_at, created_by) VALUES ('AD1', 'P1', ?, 'u1')", (NOW,))
    set_fact(conn, "address", "AD1", "city", "Ames")
    set_fact(conn, "address", "AD1", "state", "IA")
    rows = conn.execute("SELECT * FROM address_current").fetchall()
    assert len(rows) == 1
    assert (rows[0]["party_id"], rows[0]["city"], rows[0]["state"]) == ("P1", "Ames", "IA")


def test_identifiers_are_quoted(catalog):
    assert quote_identifier('a"b') == '"a""b"'
    sql = view_sql(catalog, catalog.entity("party"))
    assert 'FROM "party" AS k' in sql
    assert 'AS "legal_name"' in sql
