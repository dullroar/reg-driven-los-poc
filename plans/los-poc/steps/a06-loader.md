---
id: a06-loader
status: done
depends_on: [a05-facts]
touches:
  - src/los/db/loader.py
  - src/los/commands/load.py
  - data/seed/00-institution/*
  - data/seed/s01-rural-home/*
  - tests/db/test_loader.py
  - docs/spec/issues/a06-loader-*.md
lane: none
gate: python3 scripts/dev.py check
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:47:27Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Load the reference files and the seed scenarios from CSV into the database

The database is never tracked. A person builds it from CSV files with two commands. This step writes the loader, the demonstration users and the first small scenario.

## Read first

- `plans/los-poc/architecture.md`: sections 2 (data files), 8 and 12.
- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 11, test AT-01 (the first scenario starts there).

## Change

- `src/los/db/loader.py`: `load_reference(conn, reference_dir)` loads the code sets into `code_set`. Other steps own the tables of their files: give them a hook. A module can register a loader with `@reference_loader("holidays.csv")`; `load_reference` calls each registered loader whose file exists. Document this in the module docstring.
- `load_seed(conn, catalog, store, seed_dir)`: read the scenario folders in name order. In a folder, `users.csv` fills `app_user`. Each other file `<entity>.csv` has the column `id`, the parent key columns of the entity and one column for each attribute that the scenario sets. Insert the key row, then call `store.set` for each cell that is not empty, with `source="seed"` and `collected_by="seed"`. Optional columns `_source`, `_as_of_date` and `_verification_status` replace the defaults for the row. Load the files of a folder in an order in which parents come first; compute that order from the catalog.
- A row that the catalog refuses stops the load with the file name, the line number and the reason.
- `src/los/commands/load.py`: `los load [--db PATH] [--reference DIR] [--seed DIR] [--reset]`. It refuses a database that already has parties unless `--reset` is given; `--reset` deletes the file and runs `init-db` first.
- `data/seed/00-institution/users.csv`: columns `user_id,display_name,roles`. At least: one loan officer, two underwriters, two approvers with different authority, one closer, one funding authorizer, one funding releaser, one compliance officer, one administrator. Invented names. No real person.
- `data/seed/s01-rural-home/`: a consumer rural home purchase by one individual: `party.csv`, `address.csv`, `application.csv`, `application_party.csv`, `credit_request.csv`, `purpose_allocation.csv`, `collateral.csv`, `collateral_link.csv`. Use the institution time zone and dates near 2027-03-01. Leave out the property address fact, so that five of the six TRID elements are on file (AT-01).
- Tests: a load into a temporary database; the view `party_current` shows the seed values; a bad code stops the load with file and line; `--reset` works; loading twice without `--reset` is refused.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a05-facts: `FactStore`.
- a04-db: `init_db`, `connect`.

## Done when

- `python3 scripts/dev.py los load --db var/test.sqlite3 --reset` loads the reference and seed files. Delete the file after the test.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check`. Result: passed, 231 tests, 2026-12-04. `los load --db var/test.sqlite3 --reset` loaded 303 code values, 10 users and 8 seed rows.

Decisions for later steps:

- `los.db.loader`: `reference_loader(filename)` decorator; the function takes `(conn, path)`. `load_reference(conn, reference_dir)`; `load_seed(conn, catalog, store, seed_dir)`; `LoadError` (a `LosError`).
- `los load` also calls `los.params.load_parameters` (parameters, annual tables, territory), because the hook did not exist when a07-params ran. A later step can move it to the hook.
- Seed rows use `created_by = "seed"` and short IDs such as `s01-party-1`. The seed users are `u-officer`, `u-uw1`, `u-uw2`, `u-appr1`, `u-appr2`, `u-closer`, `u-fauth`, `u-frel`, `u-comp`, `u-admin`.
- Scenario s01 has no `collateral.address` fact. It does not hold the estimated value or the income, so the TRID element count must be checked again when the rules step (AR-04) is built.

## Resume notes

(none)
