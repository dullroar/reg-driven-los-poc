"""Create the database: the schema files, one key table for each entity of the catalog, and the views.

Later steps add their own files `NN_<name>.sql` to the folder `schema/`. `init_db` runs them in name order.
Every statement must be safe to run again, so `init_db` can run on an existing database.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from los.catalog import Catalog, Entity
from los.db.views import create_views, quote_identifier

SCHEMA_DIR = Path(__file__).resolve().parent / "schema"
_PREFIXES = ("from_", "to_")


def parent_table(column: str, entity_names: set[str]) -> str:
    """Return the table that a parent key column points to: `party_id` gives `party`.

    A prefix `from_` or `to_` is dropped (`from_party_id` gives `party`).
    """
    if not column.endswith("_id"):
        raise ValueError(f"a parent key must end with _id: {column}")
    name = column[: -len("_id")]
    if name in entity_names:
        return name
    for prefix in _PREFIXES:
        if name.startswith(prefix) and name[len(prefix) :] in entity_names:
            return name[len(prefix) :]
    raise ValueError(f"the parent key {column} names no entity")


def key_table_sql(entity: Entity, entity_names: set[str]) -> str:
    """Return the `CREATE TABLE IF NOT EXISTS` statement of the key table of an entity."""
    columns = ["id TEXT PRIMARY KEY CHECK (id <> '')"]
    for column in entity.parents:
        table = parent_table(column, entity_names)
        columns.append(f"{quote_identifier(column)} TEXT NOT NULL REFERENCES {quote_identifier(table)} (id)")
    columns.append("created_at TEXT NOT NULL CHECK (created_at <> '')")
    columns.append("created_by TEXT NOT NULL CHECK (created_by <> '')")
    body = ",\n    ".join(columns)
    return f"CREATE TABLE IF NOT EXISTS {quote_identifier(entity.entity)} (\n    {body}\n) STRICT"


def init_db(conn: sqlite3.Connection, catalog: Catalog) -> dict[str, int]:
    """Create or update the schema. Return the counts: `{"tables": n, "views": n}`.

    Steps: the files of `schema/` in name order; the key tables; the views. A second run changes nothing.
    """
    for path in sorted(SCHEMA_DIR.glob("*.sql")):
        conn.executescript(path.read_text(encoding="utf-8"))
    names = {entity.entity for entity in catalog.entities()}
    for entity in catalog.entities():
        conn.execute(key_table_sql(entity, names))
    views = create_views(conn, catalog)
    tables = conn.execute(
        "SELECT count(*) FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    ).fetchone()[0]
    return {"tables": int(tables), "views": views}
