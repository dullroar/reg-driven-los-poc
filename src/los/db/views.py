"""Generate the views `<entity>_current` from the catalog (specification Part II section 0.4, F-2).

A view has the key columns of the entity (`id` and the parent keys) and one text column for each attribute
of the catalog. The value of a column is the current fact (`superseded_at IS NULL`), or NULL if there is none.
The SQL comes from the catalog. Every identifier is quoted.
"""

from __future__ import annotations

import sqlite3

from los.catalog import Catalog, Entity


def quote_identifier(name: str) -> str:
    """Quote an SQL identifier."""
    return '"' + name.replace('"', '""') + '"'


def quote_literal(text: str) -> str:
    """Quote an SQL text literal."""
    return "'" + text.replace("'", "''") + "'"


def view_name(entity: str) -> str:
    """Return the name of the current-facts view of an entity."""
    return f"{entity}_current"


def view_entities(catalog: Catalog) -> list[Entity]:
    """Return the entities that get a view. A restricted entity gets none (MI-2)."""
    return [entity for entity in catalog.entities() if not entity.restricted]


def key_columns(entity: Entity) -> list[str]:
    """Return the key columns of an entity table: `id`, then the parent keys."""
    return ["id", *entity.parents]


def view_sql(catalog: Catalog, entity: Entity) -> str:
    """Return the `CREATE VIEW` statement for one entity.

    An attribute whose name is the name of a key column is not repeated: the key column has the value.
    """
    keys = key_columns(entity)
    selected = [f"k.{quote_identifier(column)} AS {quote_identifier(column)}" for column in keys]
    for attribute in catalog.attributes(entity.entity):
        if attribute.attribute in keys:
            continue
        name = quote_identifier(attribute.attribute)
        selected.append(f"MAX(CASE WHEN f.attribute = {quote_literal(attribute.attribute)} THEN f.value END) AS {name}")
    columns = ",\n    ".join(selected)
    return (
        f"CREATE VIEW {quote_identifier(view_name(entity.entity))} AS\n"
        f"SELECT\n    {columns}\n"
        f"FROM {quote_identifier(entity.entity)} AS k\n"
        f"LEFT JOIN fact AS f\n"
        f"    ON f.entity = {quote_literal(entity.entity)} AND f.entity_id = k.id AND f.superseded_at IS NULL\n"
        f"GROUP BY k.id"
    )


def create_views(conn: sqlite3.Connection, catalog: Catalog) -> int:
    """Drop and create the view of each non-restricted entity. Return the number of views."""
    entities = view_entities(catalog)
    for entity in catalog.entities():
        # A view of an entity that is now restricted must not stay.
        conn.execute(f"DROP VIEW IF EXISTS {quote_identifier(view_name(entity.entity))}")
    for entity in entities:
        conn.execute(view_sql(catalog, entity))
    return len(entities)
