---
id: b07-ar07-reg-b-appraisal-and-monitoring
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar07_reg_b_appraisal_and_monitoring.py
  - tests/rules/test_ar07.py
  - data/reference/attributes.d/b07-ar07-reg-b-appraisal-and-monitoring.csv
  - data/reference/parameters/b07-ar07-reg-b-appraisal-and-monitoring.csv
  - docs/spec/issues/b07-ar07-reg-b-appraisal-and-monitoring-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-07 && python3 scripts/check_rule_reads.py src/los/rules/ar07_reg_b_appraisal_and_monitoring.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b07-ar07-reg-b-appraisal-and-monitoring && python3 scripts/dev.py fmt
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:55:26Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-07: Regulation B appraisal copies and monitoring information

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-07; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-07.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar07_reg_b_appraisal_and_monitoring.py`: the function `reg_b_appraisal_and_monitoring(ctx, credit_request_id)` with `@rule("AR-07", subject="credit_request", depends_on=("AR-01", "AR-02"))` and `@implements("AR-07", "064", "065", "121")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `applies`, `does_not_apply`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `appraisal_copies_required` (bool); `monitoring_information_required` (bool); `first_lien_dwelling_collateral_ids` (list). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): each `collateral_link`: `lien_position`; the AR-02 result of its collateral (`details["dwelling_reg_b"]`); `collateral`: `occupancy`; `purpose_allocation` children: `use_of_proceeds`, `amount`, `property_improved_or_acquired`.
- Logic: Appraisal copies: required when a linked collateral has `lien_position` 1 and `dwelling_reg_b` true. The purpose of the credit does not matter.
- Logic: Monitoring information: required when more than half of the allocated amount has `use_of_proceeds` `purchase_dwelling` or `refinance_debt` with `property_improved_or_acquired` equal to a linked collateral that is a `dwelling_reg_b`, has `occupancy` `principal_residence`, and secures the credit.
- Logic: The outcome is `applies` when one of the two is true. The rule lists AR-01 as a dependency for the engine order only; it does not read the AR-01 outcome.
- Logic: An AR-02 result that is `indeterminate` on a first-lien collateral gives `indeterminate`.
- `Result.cites`: 12 CFR 1002.14(a)(1), 12 CFR 1002.13(a)(1). `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar07.py`: `pytestmark = pytest.mark.spec("AR-07")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-07", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) AT-07 values: an agricultural real estate loan with a first lien on a farm that has a farmhouse: copies required, monitoring not required. Do not use the `AT-07` mark. (2) A purchase of a principal residence: both required. (3) A second lien on a dwelling: copies not required. (4) A refinance of the principal dwelling: monitoring required. (5) A purchase of an investment home: monitoring not required. (6) Only equipment: `does_not_apply`. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b07-ar07-reg-b-appraisal-and-monitoring.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b07-ar07-reg-b-appraisal-and-monitoring-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-07` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Gate (`python3 scripts/dev.py check && python3 scripts/trace.py require AR-07 && python3 scripts/check_rule_reads.py ...`): passed on 2026-12-04. The batch draft was repaired: one ruff SIM102 lint fix (nested `if` merged). Logic and tests were reviewed and kept. No issue file was needed.

## Resume notes

(none)
