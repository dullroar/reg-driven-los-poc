---
id: a06a-loader-expected
status: done
depends_on: [a06-loader]
touches:
  - src/los/db/loader.py
  - tests/db/test_loader.py
lane: none
gate: python3 scripts/dev.py test tests/db/test_loader.py && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: "gate (test tests/db/test_loader.py, then check): 12 loader tests passed, 1591 tests passed in check, 2026-12-04"
---

# The loader skips `expected.csv` in a scenario folder

The orchestrator added this step on 2026-12-04. Steps `e01-seed-consumer` and `e02-seed-agricultural` stopped as blocked. Their step files tell them to put `expected.csv` (`rule_id,subject_id,outcome`) in each scenario folder. `load_seed` in `src/los/db/loader.py` refuses each CSV file that is not an entity of the catalog, so `los load` fails on every scenario that has `expected.csv`.

## Change

- `src/los/db/loader.py`: add a constant `EXPECTED_FILE = "expected.csv"` beside `USERS_FILE`. `load_seed` does not load this file and does not refuse it: exclude it where `USERS_FILE` is excluded. Change nothing else. Each other CSV file that is not an entity is still refused.
- `tests/db/test_loader.py`: add two tests. A scenario folder in `tmp_path` with one entity file and an `expected.csv` loads, and no row of `expected.csv` is in the database. A file `other.csv` in the same folder is still refused with `LoadError`. Keep all the tests that exist.

## Do not change

- Files outside `touches`. The `gate` command. The seed folders.

## Done when

- The gate passes.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date.

## Resume notes

(none)
