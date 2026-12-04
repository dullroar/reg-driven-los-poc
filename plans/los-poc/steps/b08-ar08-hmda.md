---
id: b08-ar08-hmda
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar08_hmda.py
  - tests/rules/test_ar08.py
  - data/reference/attributes.d/b08-ar08-hmda.csv
  - data/reference/parameters/b08-ar08-hmda.csv
  - docs/spec/issues/b08-ar08-hmda-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-08 && python3 scripts/check_rule_reads.py src/los/rules/ar08_hmda.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b08-ar08-hmda && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T17:54:42Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-08: HMDA reportability

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-08; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-08.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar08_hmda.py`: the function `hmda(ctx, credit_request_id)` with `@rule("AR-08", subject="credit_request", depends_on=("AR-01", "AR-02"))` and `@implements("AR-08")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `reportable`, `excluded`, `institution_not_a_reporter`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `exclusion_reason` (text or empty: `not_dwelling_secured`, `temporary_financing`, `under_minimum_amount`, `agricultural_purpose`, `business_purpose_not_home_related`, `fiduciary_capacity`); `collect_demographics` (bool: true only when `reportable`); `hmda_business_purpose_flag` (bool: AR-01 is `business_commercial`); `hmda_purpose` (text or empty: `home_purchase`, `home_improvement`, `refinancing`, `other`). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): the AR-01 outcome of the credit request; the AR-02 result of each linked collateral (`details["dwelling_reg_c"]`); `credit_request`: `credit_form`, the loan amount, `temporary_financing`, `fiduciary_capacity` (default false); `purpose_allocation` children: `use_of_proceeds`, `amount`; parameters: `hmda_reporter_closed_end`, `hmda_reporter_open_end` (the one for the credit form), `hmda_minimum_amount`.
- Logic: The reporter parameter is `N`: `institution_not_a_reporter`. It is `Unknown`: `indeterminate`.
- Logic: Then the exclusions in this order: no linked collateral with `dwelling_reg_c` (this covers unimproved land); `temporary_financing`; loan amount under the minimum amount; AR-01 `agricultural`; AR-01 `business_commercial` unless the HMDA purpose is home purchase, home improvement or refinancing; `fiduciary_capacity`.
- Logic: HMDA purpose from the use of proceeds with the largest amount: `purchase_dwelling` and `construct_dwelling` give `home_purchase`; `improve_dwelling` gives `home_improvement`; `refinance_debt` gives `refinancing`; all else `other`.
- Logic: The purchase-related exclusions of Regulation C do not apply to an origination. Say so in a comment.
- `Result.cites`: 12 CFR 1003.2(e), (g); 12 CFR 1003.3(c)(2), (3), (7), (9), (10). `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar08.py`: `pytestmark = pytest.mark.spec("AR-08")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-08", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) A consumer home purchase by a reporter: reportable, demographics collected. (2) The same when the institution is not a reporter. (3) An agricultural loan on a farm with a farmhouse: excluded, `agricultural_purpose`. (4) A business-purpose home purchase: reportable with the business flag. A business-purpose loan for working capital on a dwelling: excluded. (5) Amount 499.99 excluded; 500.00 reportable. (6) Temporary financing. (7) No dwelling. (8) Open-end line when only the closed-end parameter is `Y`. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b08-ar08-hmda.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b08-ar08-hmda-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-08` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say if the batch draft passed as it was, was repaired, or was replaced.

## Resume notes

(none)
