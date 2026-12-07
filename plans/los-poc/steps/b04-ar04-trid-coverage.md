---
id: b04-ar04-trid-coverage
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar04_trid_coverage.py
  - tests/rules/test_ar04.py
  - data/reference/attributes.d/b04-ar04-trid-coverage.csv
  - data/reference/parameters/b04-ar04-trid-coverage.csv
  - docs/spec/issues/b04-ar04-trid-coverage-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-04 && python3 scripts/check_rule_reads.py src/los/rules/ar04_trid_coverage.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b04-ar04-trid-coverage && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T17:54:37Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-04: TRID coverage

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-04; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-04.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar04_trid_coverage.py`: the function `trid_coverage(ctx, credit_request_id)` with `@rule("AR-04", subject="credit_request", depends_on=("AR-03",))` and `@implements("AR-04")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `covered`, `not_covered`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `reason` (text: empty when covered; else `reg_z_exempt`, `open_end`, `not_secured_by_real_property` or `reverse_mortgage`). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): the AR-03 outcome of the credit request; `credit_request`: `credit_form`, `reverse_mortgage` (default false); each linked `collateral`: `collateral_type`, `attached_to_real_property`, `cooperative_unit` (default false).
- Logic: AR-03 `indeterminate` gives `indeterminate`. An AR-03 outcome that starts with `exempt` gives `not_covered` with reason `reg_z_exempt`.
- Logic: Then, in this order: not `closed_end` gives `open_end`; `reverse_mortgage` gives `reverse_mortgage`; no linked collateral that is real property or a cooperative unit gives `not_secured_by_real_property`.
- Logic: Real property: `farm_real_estate`, `dwelling_1_4`, `multifamily`, `commercial_real_estate`, `unimproved_land`; a `manufactured_home` only when `attached_to_real_property` is `Y`.
- Logic: A manufactured home that is not real property is outside TRID. Say in the rationale that Regulation Z still applies and that the loan can be an HPML.
- `Result.cites`: 12 CFR 1026.19(e)(1)(i), 12 CFR 1026.19(f)(1)(i). `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar04.py`: `pytestmark = pytest.mark.spec("AR-04")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-04", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) Covered consumer closed-end loan on a home. (2) AR-03 exempt. (3) Open-end. (4) Reverse mortgage. (5) Only equipment as collateral. (6) A manufactured home not attached to real property: not covered. Attached: covered. (7) A cooperative unit: covered. (8) AR-03 indeterminate. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b04-ar04-trid-coverage.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b04-ar04-trid-coverage-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-04` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say if the batch draft passed as it was, was repaired, or was replaced.

## Resume notes

(none)
