---
id: a04-db
status: done
depends_on: [a01-catalog, a02-foundation]
touches:
  - src/los/db/__init__.py
  - src/los/db/connection.py
  - src/los/db/schema.py
  - src/los/db/views.py
  - src/los/db/schema/00_reference.sql
  - src/los/db/schema/10_facts.sql
  - src/los/commands/init_db.py
  - tests/db/test_schema.py
  - tests/db/test_views.py
  - tests/conftest.py
lane: none
gate: python3 scripts/dev.py check
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:44:32Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Build the database layer: connection, schema, fact table and generated views

Layer 3. SQLite through the standard `sqlite3` module. The SQL is in files that a reader can open and study.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 0.4 and 2.
- `plans/los-poc/architecture.md`: sections 2, 6, 7 and 8.

## Change

- `src/los/db/connection.py`: `connect(path) -> sqlite3.Connection` with `row_factory = sqlite3.Row` and `PRAGMA foreign_keys = ON`; `transaction(conn)` as a context manager that commits or rolls back. The default path is the environment variable `LOS_DB`, else `var/los.sqlite3` (`var/` is already in `.gitignore`).
- `src/los/db/schema/00_reference.sql`: tables `code_set`, `app_user` (`user_id`, `display_name`, `roles`), and `document` is an entity (see below). `src/los/db/schema/10_facts.sql`: the `fact` table of architecture section 7, the unique partial index for the current row, a trigger that refuses `DELETE`, and a trigger that refuses an `UPDATE` of any column except `superseded_at`, `changed_by` and `change_reason` (and only when `superseded_at` was null). Use `STRICT` tables and `CHECK` constraints. Write a comment above each table that names the specification section.
- `src/los/db/schema.py`: `init_db(conn, catalog)`. It runs every `.sql` file of the folder `schema/` in name order, then creates one key table for each entity of the catalog (`id TEXT PRIMARY KEY`, each parent key with a foreign key, `created_at`, `created_by`), then the views. Later steps add their own files `NN_<name>.sql` to the folder; no later step edits a file of this step. Running `init_db` twice changes nothing.
- `src/los/db/views.py`: for each entity, the view `<entity>_current` with the key columns and one column for each attribute of the catalog, from the current facts. Generate the SQL from the catalog. Quote identifiers. Make no view for an entity that the catalog marks as restricted (MI-2).
- `src/los/commands/init_db.py`: the command `los init-db [--db PATH] [--reference DIR]`. It creates the folder and the database file and prints the count of tables and views.
- `tests/conftest.py`: fixtures that later steps reuse: `catalog` (the real catalog, session scope), `conn` (a new in-memory database with `init_db` applied), `clock` (a `FixedClock` at 2027-03-01T09:00 in the institution zone). Tests: the triggers refuse a delete and a value change; a second current row is refused; a view shows the current value after a change; `init_db` twice is safe.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a01-catalog: `load_catalog` and the three catalog files.
- a02-foundation: `types`, `clock`, the command discovery.

## Done when

- `python3 scripts/dev.py los init-db --db var/test.sqlite3` works. Delete the file after the test.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check`. Result: passed, 188 tests, 2026-12-04. `los init-db --db var/test.sqlite3` made 30 tables and 26 views (the file was deleted).

Decisions for later steps:

- `los.db.connection`: `connect(path=None)` (default from `LOS_DB`, else `var/los.sqlite3`; `":memory:"` works), `transaction(conn)`, `default_path()`. The connection uses `isolation_level=None` (autocommit): a statement outside `transaction(conn)` commits at once. `transaction` issues `BEGIN`/`COMMIT`/`ROLLBACK`, and a nested use joins the outer one.
- `los.db.schema.init_db(conn, catalog) -> {"tables": n, "views": n}`. It runs `src/los/db/schema/*.sql` in name order, makes one key table for each entity (`id`, parent key columns, `created_at`, `created_by`, all NOT NULL), then makes the views. A parent column `X_id` points to table `X`; `from_` and `to_` prefixes are dropped (`from_party_id` -> `party`). Later SQL files must use `IF NOT EXISTS`.
- Tables of this step: `code_set` (PK `code_set, code`), `app_user` (`roles` is a JSON array text), `fact` (columns as in architecture section 7; `value` is NOT NULL; a supersession sets `superseded_at` and `changed_by` together; `change_reason` only on a superseded row). `fact.supporting_document_id` has a foreign key to `document(id)`. Triggers: `fact_refuse_delete`, `fact_refuse_overwrite`. Index: `fact_current_unique`.
- Views: `<entity>_current` has `id`, the parent keys, then each attribute as a text column (the text form of architecture section 5). An attribute named like a key column is not repeated. No view for a restricted entity (`monitoring_information`). Helpers in `los.db.views`: `view_name`, `view_sql`, `create_views`, `quote_identifier`, `quote_literal`.
- `tests/conftest.py`: fixtures `catalog` (session), `conn`, `clock`.

## Resume notes

(none)
