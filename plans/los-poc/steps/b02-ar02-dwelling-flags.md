---
id: b02-ar02-dwelling-flags
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar02_dwelling_flags.py
  - tests/rules/test_ar02.py
  - data/reference/attributes.d/b02-ar02-dwelling-flags.csv
  - data/reference/parameters/b02-ar02-dwelling-flags.csv
  - docs/spec/issues/b02-ar02-dwelling-flags-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-02 && python3 scripts/check_rule_reads.py src/los/rules/ar02_dwelling_flags.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b02-ar02-dwelling-flags && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T17:54:37Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-02: Dwelling flags

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-02; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-02.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar02_dwelling_flags.py`: the function `dwelling_flags(ctx, collateral_id)` with `@rule("AR-02", subject="collateral", depends_on=())` and `@implements("AR-02", "014", "033")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `dwelling`, `not_a_dwelling`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `dwelling_reg_b` (bool); `dwelling_reg_c` (bool); `principal_dwelling_reg_z` (bool); `residential_improved_real_estate_flood` (bool). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): `collateral`: `collateral_type`, `residential_units`, `occupancy`, `has_structure`, `attached_to_real_property`; `structure` children: `residential_use`.
- Logic: A collateral type that is not real estate and not a home (`equipment`, `livestock`, `crops`, `inventory`, `receivables`, `securities`, `government_guarantee`, `stock_in_institution`) gives `not_a_dwelling` with all four flags false and reads nothing more.
- Logic: `residential_units` is required for every other type. 0 units: no dwelling.
- Logic: `dwelling_reg_c`: 1 or more residential units (multifamily counts). `dwelling_reg_b`: 1 to 4 units, attached to real property or not (a manufactured home counts).
- Logic: `principal_dwelling_reg_z`: `dwelling_reg_b` and `occupancy` is `principal_residence`.
- Logic: `residential_improved_real_estate_flood`: `has_structure` is `Y`, there is 1 or more residential unit or a structure with `residential_use` `Y`, and `attached_to_real_property` is not `N`.
- Logic: The outcome is `dwelling` when one or more flags are true.
- `Result.cites`: 12 CFR 1002.14(b)(2), 12 CFR 1003.2(f), 12 CFR 1026.2(a)(19) and (24), 12 CFR 614.4925. `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar02.py`: `pytestmark = pytest.mark.spec("AR-02")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-02", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) A site-built single home that the borrower occupies: all four flags true. (2) A 5-unit building: Reg C true, Reg B false. (3) A 4-unit building: both true. (4) A manufactured home not attached to real property: Reg B and Reg C true, flood flag false. (5) A farm with a farmhouse (`farm_real_estate`, 1 unit): Reg B true. (6) Bare land with 0 units: `not_a_dwelling`. (7) Equipment: `not_a_dwelling` and no other fact is read. (8) An investment home: `principal_dwelling_reg_z` false. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b02-ar02-dwelling-flags.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b02-ar02-dwelling-flags-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-02` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say if the batch draft passed as it was, was repaired, or was replaced.

## Resume notes

(none)
