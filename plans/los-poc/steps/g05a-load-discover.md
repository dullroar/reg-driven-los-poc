---
id: g05a-load-discover
status: done
depends_on: [a06b-test-seed-fixture]
touches:
  - src/los/commands/load.py
  - tests/db/test_load_command.py
lane: none
gate: python3 scripts/dev.py test tests/db/test_load_command.py tests/db/test_loader.py && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: "2026-12-04: gate passed (test_load_command.py and test_loader.py: 14 passed; dev.py check: 1799 passed)."
---

# `los load` runs the plug-in discovery before it loads the reference files

The orchestrator added this step on 2026-12-04. Step `g05-reader-docs` found a defect, and the orchestrator confirmed it: after `los load --db <new file>`, the tables `event_type` and `delegation` have no rows (and the APOR table also). The loaders for `event_types.csv`, `delegations.csv` and `apor.csv` register themselves when their modules are imported. `los.runtime.discover()` imports them. `open_runtime` calls `discover()`, but `src/los/commands/load.py` calls `load_reference` without it. So the first act that records an event fails with "The event type 'determinations_changed' is not known". The demonstration starts with `los load`, so this breaks it.

## Change

- `src/los/commands/load.py`: call `los.runtime.discover()` once in `run`, before `load_reference`. Change nothing else.
- `tests/db/test_load_command.py` (new; start with a docstring): run `main(["load", "--db", <tmp db>, "--seed", <tests/fixtures/seed>])`, then assert that `event_type` and `delegation` each have at least one row, and that the event type `determinations_changed` exists. Mark it with `pytest.mark.spec(...)` of the spec IDs that the event log and delegations serve, if the other tests of those tables use spec marks. Do not assert exact counts.

## Do not change

- `src/los/runtime.py`, `src/los/db/loader.py`, the reference files. Files outside `touches`. The `gate` command.

## Done when

- The gate passes. After `los load` on a new database, `event_type` has rows.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date.

## Resume notes

(none)
