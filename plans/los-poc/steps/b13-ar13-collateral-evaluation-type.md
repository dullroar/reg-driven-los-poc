---
id: b13-ar13-collateral-evaluation-type
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar13_collateral_evaluation_type.py
  - tests/rules/test_ar13.py
  - data/reference/attributes.d/b13-ar13-collateral-evaluation-type.csv
  - data/reference/parameters/b13-ar13-collateral-evaluation-type.csv
  - docs/spec/issues/b13-ar13-collateral-evaluation-type-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-13 && python3 scripts/check_rule_reads.py src/los/rules/ar13_collateral_evaluation_type.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b13-ar13-collateral-evaluation-type && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T17:55:31Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-13: Collateral evaluation type

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-13; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-13.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar13_collateral_evaluation_type.py`: the function `collateral_evaluation_type(ctx, collateral_link_id)` with `@rule("AR-13", subject="collateral_link", depends_on=("AR-01", "AR-05"))` and `@implements("AR-13", "016", "053")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `appraisal_certified`, `appraisal_licensed_or_certified`, `valuation`, `not_real_estate`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `transaction_value` (text); `exemption_basis` (text or empty); `hpml_appraisal_applies` (bool); `interior_visit_required` (bool); `second_appraisal_required` (bool); `income_capacity_documentation_required` (bool). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): `collateral`: `collateral_type`, `attached_to_real_property`; `collateral_link`: `taken_in_abundance_of_caution` (default false), `appraisal_exemption_claimed` (default None); the parent `credit_request`: `transaction_value` (default: the loan amount); the AR-01 outcome and the AR-05 result of the credit request; the `repayment_source` child with `rank` 1: `depends_on_collateral_sale`, `depends_on_real_estate_rental`; parameters: `fca_appraisal_certified_threshold`, `fca_appraisal_licensed_threshold`, `fca_business_loan_appraisal_exemption`.
- Logic: Not real estate (the real property list of AR-04, with a manufactured home only when attached): `not_real_estate`.
- Logic: By value: over the certified threshold gives `appraisal_certified`; over the licensed threshold gives `appraisal_licensed_or_certified`; at or below it gives `valuation`.
- Logic: Exemptions change the result to `valuation` and set `exemption_basis`: (a) `business_loan_not_real_estate_dependent`: AR-01 is `business_commercial` or `agricultural`, the value is at or below the business-loan parameter, and the rank 1 repayment source does not depend on the sale or the cash rental of real estate (both facts must be known `N`); (b) the code in `appraisal_exemption_claimed`. A claim of `abundance_of_caution` is valid only when `taken_in_abundance_of_caution` is true; an invalid claim gives no exemption.
- Logic: The stricter rule wins: when the AR-05 details have `appraisal_required` true and this collateral is `principal_dwelling_collateral_id`, the outcome is at least `appraisal_licensed_or_certified`, `hpml_appraisal_applies` and `interior_visit_required` are true, and `second_appraisal_required` is copied.
- Logic: `income_capacity_documentation_required`: the value is over the licensed threshold and the rank 1 repayment source depends on the sale or the rental of real estate (12 CFR 614.4265(c)).
- Logic: AR-05 `indeterminate` gives `indeterminate` when the collateral type is `dwelling_1_4` or `manufactured_home`. For the other types, use the AR-05 result only when it names this collateral.
- `Result.cites`: 12 CFR 614.4260(b), (c); 12 CFR 614.4265(c); 12 CFR 1026.35(c)(3). `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar13.py`: `pytestmark = pytest.mark.spec("AR-13")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-13", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) AT-14 values: 250000.00 gives `valuation`; 250000.01 gives `appraisal_licensed_or_certified`; 1000000.00 the same; 1000000.01 gives `appraisal_certified`. Do not use the `AT-14` mark. (2) A business loan of 900000.00 that does not depend on real estate: `valuation` with the basis. The same loan when the rank 1 source depends on cash rental: no exemption. (3) An abundance-of-caution claim with and without the flag. (4) An HPML with an appraisal required on a 200000.00 loan: at least licensed, interior visit required. (5) Equipment: `not_real_estate`. (6) A 300000.00 loan whose repayment depends on rental: income capacity documentation required. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b13-ar13-collateral-evaluation-type.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b13-ar13-collateral-evaluation-type-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-13` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say if the batch draft passed as it was, was repaired, or was replaced.

## Resume notes

(none)
