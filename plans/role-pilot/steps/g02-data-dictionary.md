---
id: g02-data-dictionary
status: done
depends_on: [t02-ste-check]
touches:
  - scripts/gen_data_dictionary.py
  - data/reference/system_tables.csv
  - docs/data-dictionary.md
  - tests/tools/test_gen_data_dictionary.py
lane: scripts
gate: python3 scripts/dev.py test tests/tools && python3 scripts/gen_data_dictionary.py --check && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T19:29:47Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Make the data dictionary of all tables from the catalog and the schema

## Why

The owner wants a data dictionary for all tables. The data for it exists: the catalog files say which entities and attributes there are, and the SQL files make the other tables. No document shows them together.

## Read first

- `docs/architecture.md`, the part on the fact pattern.
- `data/reference/entities.csv`, `attributes.csv`, `code_sets.csv` and the folders `entities.d`, `attributes.d`, `code_sets.d` (extra rows). The headers are in the first line of each file.
- `src/los/db/schema/*.sql` (the tables that are not entities), `src/los/db/schema.py` (one key table for each entity) and `src/los/db/views.py` (one view `<entity>_current` for each entity that is not restricted).
- `scripts/trace.py` for the form of a script: standard library only, a comment block with "Run me when:".

## Change

- Write `scripts/gen_data_dictionary.py`. It reads the files and writes `docs/data-dictionary.md`. With `--check` it writes nothing and fails when the document is not equal to what it would write. It does not import the product and needs no database.
- The document has these parts:
  1. **How the data is stored.** A short text: a key table for each entity, each value as a row of the table `fact` with its source and its history, a view `<entity>_current` that shows the current values as columns, and the restricted entity that has no view. Say how to read one application with SQL, with one example.
  2. **Entities.** One section for each entity: the description, the parents, the key table, the view, the mark "restricted", the specification section. Then a table of its attributes: name, label, data type, code set, obligation class in words, requirement IDs, help text.
  3. **System tables.** One section for each table of the SQL files: what it is for, then each column with its type, its constraints and a description.
  4. **Code sets.** One table for each code set: code, label, external scheme and external code.
  5. **Data types.** The logical types (Money, Rate, Date, Tri and so on) and how each one is stored.
- The SQL files do not describe each column. Write `data/reference/system_tables.csv` with the columns `table,column,description` (an empty `column` describes the table). Give each table and each column a description in one sentence. The script fails when a table or a column of the SQL files has no row.
- Sort each list, so that the same input gives the same document.
- Write tests on a small tree in a temporary folder: an entity with an extra row from a `.d` folder, a table with no description (the script fails), a document that is stale (`--check` fails).

## Do not change

- The catalog files and the SQL files. `docs/README.md` (step `g06-reader-documents` adds the line). Files outside `touches`. The `gate` command.

## Done when

- `docs/data-dictionary.md` lists each entity, each attribute, each system table with each column, and each code set.
- The gate passes.

## Record

2026-12-07. Gate: `python3 scripts/dev.py test tests/tools && python3 scripts/gen_data_dictionary.py --check && python3 scripts/check_context.py && python3 scripts/dev.py check`. Result: pass (131 tool tests; 1969 tests in all).

Decisions that later steps need:

- After a change to a catalog file, a SQL file of `src/los/db/schema/` or `data/reference/system_tables.csv`, run `python3 scripts/gen_data_dictionary.py`. Then commit `docs/data-dictionary.md`. A new table or column also needs a row in `system_tables.csv`.
- No test in `dev.py check` compares the committed document with the input. Only `--check` does. Thus a later step that changes an input does not fail before `v02-sync-and-walk`.
- The script repeats the rule for key tables and views of `src/los/db/schema.py` and `views.py`. One test compares the document with a new database.
- Entities, attributes and tables are in the order of the alphabet. The columns of a system table keep the order of the SQL file. Codes keep their `sort_order`.
- `scripts/AGENTS.md` is not in `touches`. `scripts/build_indexes.py` changed it because of the new script, as `plan.md` ("Parallelism") says.
- `docs/README.md` has no line for the document yet. Step `g06-reader-documents` adds it.
- `check_ste.py` reports one problem in the document: "obtained", in the description of the entity `credit_report` in `data/reference/entities.csv`. This step does not change the catalog.
- `check_terms.py` reports words in the document, from the catalog texts and from technical uses such as "SQL file". It is a document for developers. The gate does not run this check on it.
- The comment in `src/los/db/schema/42_deadlines.sql` is still old (see the record of `b02-deadline-rows-once`). This step does not change SQL files. The description of the table `deadline` in `system_tables.csv` gives the present behaviour.

## Resume notes

(none)
