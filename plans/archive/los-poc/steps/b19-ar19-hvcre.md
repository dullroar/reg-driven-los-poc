---
id: b19-ar19-hvcre
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar19_hvcre.py
  - tests/rules/test_ar19.py
  - data/reference/attributes.d/b19-ar19-hvcre.csv
  - data/reference/parameters/b19-ar19-hvcre.csv
  - docs/spec/issues/b19-ar19-hvcre-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-19 && python3 scripts/check_rule_reads.py src/los/rules/ar19_hvcre.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b19-ar19-hvcre && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T17:56:31Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-19: High volatility commercial real estate

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-19; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-19.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar19_hvcre.py`: the function `hvcre(ctx, credit_request_id)` with `@rule("AR-19", subject="credit_request", depends_on=("AR-01",))` and `@implements("AR-19", "137", "138", "139", "140", "141", "142", "148", "149")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `hvcre`, `not_hvcre`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `exclusion` (text or empty: `before_start_date`, `small_loan`, `not_real_estate_secured`, `not_adc`, `repayment_not_dependent`, `one_to_four_family`, `agricultural_land`, `existing_income_producing`, `contributed_capital`); `risk_weight_pct` (text or empty; the parameter value when `hvcre`); `contributed_capital_pct` (text or empty); `transaction_date` (ISO date). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): `credit_request`: the loan amount, the loan transaction date, `adc_for_income_producing_property`, `dwelling_share_of_collateral_value`, `cash_flow_supports_permanent_financing`, `ltv_within_supervisory_limit`, `as_completed_value`, `borrower_contributed_capital`, `contribution_before_first_advance`, `capital_retention_required_by_contract`; each linked collateral: `collateral_type`, `agricultural_land`, `income_producing`, `residential_units`; `repayment_source` children: `depends_on_collateral_sale`, `depends_on_refinancing`, `depends_on_future_income_of_property`; `purpose_allocation` children: `use_of_proceeds`; the AR-01 outcome; parameters: `hvcre_start_date`, `hvcre_small_loan_exclusion`, `hvcre_contributed_capital_pct`, `hvcre_risk_weight_pct`.
- Logic: Test in this order; the first match gives `not_hvcre` with that exclusion: transaction date before the start date; loan amount under the small-loan parameter; no linked collateral that is land or improved real property; `adc_for_income_producing_property` `N`; no repayment source depends on future income, sale or refinancing of the property.
- Logic: Then the four exclusions: (1) `one_to_four_family`: a collateral with 1 to 4 residential units and `dwelling_share_of_collateral_value` at or above 0.5, and the use of proceeds is not only `develop_land`; (2) `agricultural_land`: AR-01 is `agricultural`, a collateral has `agricultural_land` `Y`, and no allocation is `construct_farm_improvements` or `develop_land`; (3) `existing_income_producing`: a collateral has `income_producing` `Y` and `cash_flow_supports_permanent_financing` is `Y`; (4) `contributed_capital`: `ltv_within_supervisory_limit` `Y`, `borrower_contributed_capital / as_completed_value` at or above the parameter, `contribution_before_first_advance` `Y` and `capital_retention_required_by_contract` `Y`.
- Logic: Read the facts of an exclusion only when the tests before it did not decide. A fact that is needed and absent gives `indeterminate`; for the four exclusions use `default` so that a missing optional fact means that the exclusion is not claimed, except `adc_for_income_producing_property`, which is required.
- Logic: No exclusion: `hvcre` with `risk_weight_pct` from the parameter. Reclassification (requirement 150) is a servicing event; say in a comment that it is out of scope and name it in an issue.
- `Result.cites`: 12 CFR 628.2 (definition of HVCRE exposure), 12 CFR 628.32(j). `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar19.py`: `pytestmark = pytest.mark.spec("AR-19")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-19", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) AT-18 values: a construction loan of 450000.00 made in 2026: `not_hvcre`, `small_loan`. A loan of 2000000.00 with as-completed value 4000000.00 and 500000.00 contributed: `hvcre`, 150. With 600000.00 contributed before the first advance, LTV within the limit and the retention clause: `not_hvcre`, `contributed_capital`. Do not use the `AT-18` mark. (2) A loan made 2024-12-31: `before_start_date`. (3) Loan amount 499999.99 and 500000.00. (4) Each of the four exclusions. (5) The capital test with 599999.99 contributed; with the contribution after the first advance. (6) An agricultural land purchase. (7) A farm building construction loan with AR-01 agricultural: the agricultural land exclusion does not apply. (8) `adc_for_income_producing_property` absent: indeterminate. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b19-ar19-hvcre.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b19-ar19-hvcre-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-19` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say if the batch draft passed as it was, was repaired, or was replaced.

## Resume notes

(none)
