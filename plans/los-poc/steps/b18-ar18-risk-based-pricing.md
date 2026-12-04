---
id: b18-ar18-risk-based-pricing
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar18_risk_based_pricing.py
  - tests/rules/test_ar18.py
  - data/reference/attributes.d/b18-ar18-risk-based-pricing.csv
  - data/reference/parameters/b18-ar18-risk-based-pricing.csv
  - docs/spec/issues/b18-ar18-risk-based-pricing-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-18 && python3 scripts/check_rule_reads.py src/los/rules/ar18_risk_based_pricing.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b18-ar18-risk-based-pricing && python3 scripts/dev.py fmt
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:58:40Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-18: Risk-based pricing notice

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-18; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-18.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar18_risk_based_pricing.py`: the function `risk_based_pricing(ctx, credit_request_id)` with `@rule("AR-18", subject="credit_request", depends_on=("AR-01",))` and `@implements("AR-18", "076", "174", "175")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `notice_required`, `score_disclosure_exception`, `not_applicable`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `reason` (text: `business_or_agricultural_credit`, `no_consumer_report_used_in_pricing`, `terms_not_materially_less_favorable`, or empty); `credit_report_ids` (sorted list of the reports used in pricing). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): the AR-01 outcome of the credit request; the `credit_report` children of each borrower party: `used_in_pricing`; each linked collateral: `collateral_type`, `residential_units`, `attached_to_real_property`; the `pricing_terms` child with the latest `rate_set_date`: `materially_less_favorable_terms`.
- Logic: AR-01 `agricultural` or `business_commercial`: `not_applicable`. AR-01 `indeterminate`: `indeterminate`.
- Logic: No report with `used_in_pricing` true: `not_applicable`.
- Logic: The credit is secured by residential real property with 1 to 4 units: `score_disclosure_exception` (12 CFR 1022.74(d)). The proof of concept uses the exception whenever it is available, as most mortgage lenders do; write an issue, because the specification marks the exception **[U]**.
- Logic: Else `materially_less_favorable_terms` `Y` gives `notice_required`; `N` gives `not_applicable` with the reason; absent or `Unknown` gives `indeterminate`.
- `Result.cites`: 12 CFR 1022.72(a), 1022.73(c)(1), 1022.74(d). `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar18.py`: `pytestmark = pytest.mark.spec("AR-18")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-18", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) An agricultural loan. (2) A consumer home loan with a report used in pricing: the exception. (3) A consumer loan on a vehicle (`equipment`) with less favorable terms: notice required. With terms not less favorable: not applicable. (4) No report used in pricing. (5) The terms fact is absent on an unsecured consumer loan: indeterminate. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b18-ar18-risk-based-pricing.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b18-ar18-risk-based-pricing-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-18` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require AR-18 && python3 scripts/check_rule_reads.py src/los/rules/ar18_risk_based_pricing.py`. Result: pass (724 tests), 2026-12-04.
The batch draft was repaired: one long line, and an `Unknown` terms fact now gives `indeterminate`. Issue: `docs/spec/issues/b18-ar18-risk-based-pricing-score-exception.md`.

## Resume notes

(none)
