---
id: a09-rules-base
status: done
depends_on: [a05-facts, a07-params]
touches:
  - src/los/rules/__init__.py
  - src/los/rules/base.py
  - src/los/rules/ar01_primary_purpose.py
  - src/los/rules/ar03_reg_z_coverage.py
  - src/los/rules/sources.py
  - src/los/rules/determinations.py
  - src/los/db/schema/30_determinations.sql
  - tests/rules/test_base.py
  - tests/rules/test_ar01.py
  - tests/rules/test_ar03.py
  - tests/rules/test_sources.py
  - tests/rules/test_determinations.py
  - data/reference/attributes.d/a09-rules-base.csv
  - data/reference/code_sets.d/a09-rules-base.csv
  - docs/spec/issues/a09-rules-base-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-01 AR-03 DT-1 && python3 scripts/check_rule_reads.py
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:48:16Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Put the rule contract in place, with two worked rules and the determination store

Seventeen later steps each write one rule against this contract, at the same time. The contract and one worked rule are given as reference files. This step puts them in place, writes the second worked rule (AR-01), and connects the contract to the database.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.9, 5 (intro, AR-01, AR-03) and Part III item OI-07.
- `plans/los-poc/architecture.md`: sections 6 (the last paragraph), 8 (shared files) and 9.
- `plans/los-poc/reference/rules_base.py`, `ar03_reg_z_coverage.py`, `test_ar03.py`, `rule_attributes.csv`, `rule_code_sets.csv`.

## Change

- Copy `plans/los-poc/reference/rules_base.py` to `src/los/rules/base.py`, `ar03_reg_z_coverage.py` to `src/los/rules/` and `test_ar03.py` to `tests/rules/`, each byte for byte. `src/los/rules/__init__.py` imports each rule module so that the registry `RULES` fills; write it so that a new module `arNN_*.py` is found without an edit (use `pkgutil`).
- `tests/rules/test_base.py`: the context records reads; `fact` with and without `default`; `Unknown` raises `MissingFact` without a default; `evaluate` turns `MissingFact` into `indeterminate`; two functions for one rule ID are refused. Mark with `pytest.mark.spec("DT-1")` the tests of `indeterminate`.
- `src/los/rules/ar01_primary_purpose.py`: function `primary_purpose`, subject `credit_request`. Outcomes: `agricultural`, `business_commercial`, `consumer` (the purpose class `personal_family_household` gives `consumer`), `indeterminate`. Sum `amount` of the `purpose_allocation` rows by `purpose_class`. A class with more than half of the total is the outcome. If no class has more than half, or if the credit request has a documented analysis, the analysis decides: read the attribute `primary_purpose_analysis` (type `Record` with `conclusion`, `reasons`, `analyst_user_id`); with no analysis the outcome is `indeterminate` and a person must record one (OI-07). `details`: `shares` (class to ratio as text) and `method` (`majority` or `documented_analysis`). Cites: 12 CFR 1026.3(a)(1), 12 CFR 1003.3(c)(9)-(10). Mark `@implements("AR-01", "009")`.
- The rules need facts that specification section 3 does not name; `primary_purpose_analysis` is one. Copy `plans/los-poc/reference/rule_attributes.csv` to `data/reference/attributes.d/a09-rules-base.csv` and `plans/los-poc/reference/rule_code_sets.csv` to `data/reference/code_sets.d/a09-rules-base.csv`, each byte for byte. If a name is already in `attributes.csv`, stop as blocked and say which. Write one issue of kind `gap` that lists the added attributes by rule and proposes them for section 3.
- `tests/rules/test_ar01.py`: a single class; a 60/40 split; an exact 50/50 split with and without an analysis; an analysis that differs from the majority; no allocation rows.
- `src/los/db/schema/30_determinations.sql`: `determination` (specification 3.9: ID, `rule_id`, `rule_version`, `subject_entity`, `subject_id`, `outcome`, `details` as JSON, `missing_facts`, `facts_read`, `params_read`, `outcomes_read`, `rationale`, `cites`, `evaluated_at`, `superseded_at`) and `determination_override` (`determination_id`, `outcome`, `reason`, `requested_by`, `approved_by`, `authority`, `approved_at`).
- `src/los/rules/sources.py`: `DatabaseSource(conn, catalog, params)` that implements the `Source` protocol over the fact table, the parent keys, `Params` and the current determinations. Follow the parent names of architecture section 6 (`from_party`, `to_party`). `children` returns IDs in ID order. A read of a restricted entity raises `RestrictedError`: no rule can read monitoring information (MI-2).
- `src/los/rules/determinations.py`: `store(conn, rule_id, subject_id, result, ctx, clock) -> determination_id` closes the earlier current row for the same rule and subject; `current(conn, rule_id, subject_id)`; `request_override(...)` and `approve_override(...)`, where the approver must be another user than the requester (F-3: an override is a separate approved record, never an edit); `effective_outcome(...)` returns the approved override, else the rule outcome; `is_blocking(outcome)` is true for `indeterminate` (DT-1). Mark with `@implements("DT-1", "F-3", "030")` where each belongs.
- Tests for the source and the store with the `conn` fixture.

## Do not change

- The public names of `src/los/rules/base.py`. Later steps and batch drafts depend on them.
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a05-facts: `FactStore`.
- a07-params: `Params.get`.
- a01-catalog: `load_catalog` reads `attributes.d/`.

## Done when

- The five copied files are equal to the reference files (`diff` gives no output).
- `python3 scripts/check_rule_reads.py` passes for AR-01 and AR-03.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes).

## Resume notes

(none)
