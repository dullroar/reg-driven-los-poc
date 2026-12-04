---
id: a07-params
status: pending
depends_on: [a03-institution, a04-db]
touches:
  - src/los/params.py
  - src/los/db/schema/20_parameters.sql
  - tests/test_params.py
  - docs/spec/issues/a07-params-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require IC-7
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the effective-dated parameters with dual approval of changes

Parameters are configuration, not loan data (specification section 1). Each one is effective-dated and versioned, and a determination records the version it used.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 1 (intro) and section 10, control IC-7.
- `plans/los-poc/architecture.md`: section 8 (parameter rules).

## Change

- `src/los/db/schema/20_parameters.sql`: `parameter` (one row for each version: `parameter_version_id`, the columns of the CSV, `approved_by`, `approved_at`), `annual_table` and `parameter_change` (`change_id`, `parameter`, `new_value`, `effective_from`, `proposed_by`, `proposed_at`, `approved_by`, `approved_at`, `status`).
- `src/los/params.py`: register reference loaders for the files of `data/reference/parameters/` and for `annual_tables.csv` (see the hook of `los.db.loader`). Class `Params(conn)`: `get(name, as_of) -> (value, version_id) | None`. A name with two dots (`conforming_limit.2027.baseline_1_unit`) reads `annual_table`. The value is decoded with `los.types.decode`. A parameter of type `Set` (`chartered_territory`) returns the frozen set of the `county_fips` values of `territory.csv`; load that file into a table `territory`.
- `propose_change(name, new_value, effective_from, proposed_by)` and `approve_change(change_id, approved_by)`. The approver must be another user than the proposer, else `ControlError` (from `los.errors`). Approval closes the old version (`effective_to` = the day before) and inserts the new version. No row is deleted or rewritten except `effective_to` of the old version and `status` of the change.
- Mark the change functions with `@implements("IC-7")`.
- Tests with `pytest.mark.spec("IC-7")`: the value in effect on a date; a change by one user alone is refused; after an approved change a read with an earlier `as_of` still gives the old value and the old version ID; an annual table value is read by name.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a03-institution: the parameter files.
- a04-db: `init_db` runs each schema file in name order.
- a06-loader may not be merged yet: if `los.db.loader` has no `reference_loader` hook in your worktree, write the loading as a plain function `load_parameters(conn, reference_dir)` and name it in the record.

## Done when

- A threshold that changes is one new row, and no code changes.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
