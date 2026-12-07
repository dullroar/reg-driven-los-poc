---
id: b05-ar05-hpml
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar05_hpml.py
  - tests/rules/test_ar05.py
  - data/reference/attributes.d/b05-ar05-hpml.csv
  - data/reference/parameters/b05-ar05-hpml.csv
  - docs/spec/issues/b05-ar05-hpml-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-05 && python3 scripts/check_rule_reads.py src/los/rules/ar05_hpml.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b05-ar05-hpml && python3 scripts/dev.py fmt
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:54:59Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-05: Higher-priced mortgage loan

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-05; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-05.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar05_hpml.py`: the function `hpml(ctx, credit_request_id)` with `@rule("AR-05", subject="credit_request", depends_on=("AR-03", "AR-02"))` and `@implements("AR-05", "128", "129", "130", "131", "133", "134", "135")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `hpml`, `not_hpml`, `not_applicable`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `rate_spread` (text); `threshold` (text); `escrow_required` (bool); `escrow_exemption` (text or empty); `appraisal_required` (bool); `appraisal_exemption` (text or empty); `second_appraisal_required` (bool); `principal_dwelling_collateral_id` (text or empty). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): the AR-03 outcome of the credit request; the AR-02 result of each linked collateral (`details["principal_dwelling_reg_z"]`); `credit_request`: `credit_form`, `term_months`, the loan amount, `reverse_mortgage`, `bridge_loan`, `initial_construction_of_dwelling`, `pace_financing`, `qualified_mortgage`, `streamlined_refinance` (each flag default false); `collateral_link`: `lien_position`; `collateral`: `collateral_type`, `attached_to_real_property`, `cooperative_unit`, `seller_acquisition_date`, `seller_acquisition_price`, `contract_date`, `contract_price`; `pricing_terms` child with the latest `rate_set_date`: `rate_spread`, `rate_set_date`; `purpose_allocation` children: `use_of_proceeds`; parameters: `hpml_spread_first_lien_conforming`, `hpml_spread_first_lien_jumbo`, `hpml_spread_subordinate`, `conforming_limit.<year>.baseline_1_unit` and `hpml_appraisal_exemption.<year>.amount` (the year of `rate_set_date`; build the name in the code and put `# check_rule_reads: ignore` with the reason on that line), `hpml_small_creditor_escrow_exempt`, `hpml_second_appraisal_days_1`, `hpml_second_appraisal_pct_1`, `hpml_second_appraisal_days_2`, `hpml_second_appraisal_pct_2`.
- Logic: `not_applicable` when AR-03 is not `covered`, or the credit is not `closed_end`, or no linked collateral is the consumer's principal dwelling. AR-03 `indeterminate` gives `indeterminate`.
- Logic: Threshold: subordinate lien (`lien_position` over 1) uses the subordinate spread; a first lien with a loan amount over the conforming limit uses the jumbo spread; else the conforming spread. `hpml` when `rate_spread >= threshold`.
- Logic: The details about escrow and appraisals are filled only for `hpml`; for the other outcomes the Booleans are false.
- Logic: Escrow: required for a first-lien HPML. Exemptions, first match: `cooperative_unit`, `initial_construction`, `bridge_loan_12_months` (bridge loan with `term_months <= 12`), `reverse_mortgage`, `pace`, `small_creditor` (parameter is `Y`).
- Logic: Appraisal: required unless exempt, first match: `qualified_mortgage`, `small_loan` (loan amount at or below the annual exemption amount), `mobile_home_boat_trailer` (manufactured home not attached to real property), `initial_construction`, `bridge_loan_12_months`, `reverse_mortgage`, `streamlined_refinance`.
- Logic: Second appraisal: only when an appraisal is required and a purpose allocation has `purchase_dwelling`. Days held = `contract_date - seller_acquisition_date`. Required when days held is at or below `days_1` and `contract_price > seller_acquisition_price * (1 + pct_1)`, or days held is over `days_1` and at or below `days_2` and the price is more than `(1 + pct_2)` times the acquisition price. Seller facts that are absent on a purchase give `indeterminate`.
- `Result.cites`: 12 CFR 1026.35(a)(1), (b)(1)-(2), (c)(2), (c)(4). `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar05.py`: `pytestmark = pytest.mark.spec("AR-05")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-05", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) AT-08 values: spread 1.500 on a first-lien conforming loan is `hpml`; 1.499 is `not_hpml`. Do not use the `AT-08` mark; the acceptance step owns it. (2) Jumbo first lien: 2.499 no, 2.500 yes. (3) Subordinate lien: 3.499 no, 3.500 yes. (4) AR-03 exempt: `not_applicable`. (5) Open-end: `not_applicable`. (6) Each escrow exemption. (7) A subordinate-lien HPML: no escrow. (8) Each appraisal exemption; the small-loan amount on both sides. (9) AT-09 values: 85 days, acquisition 200000.00, contract 220001.00 requires a second appraisal; 220000.00 does not. (10) 90 and 91 days around the 10 percent test; 180 and 181 days around the 20 percent test. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b05-ar05-hpml.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b05-ar05-hpml-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-05` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require AR-05 && python3 scripts/check_rule_reads.py src/los/rules/ar05_hpml.py`. Result: pass (335 tests), 2026-12-04.
The batch draft was repaired: one lint fix (SIM102, nested `if` in the appraisal exemption). Function: `hpml(ctx, credit_request_id)`.

## Resume notes

(none)
