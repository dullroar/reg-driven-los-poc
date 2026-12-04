---
id: b06-ar06-reg-b-notice-regime
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar06_reg_b_notice_regime.py
  - tests/rules/test_ar06.py
  - data/reference/attributes.d/b06-ar06-reg-b-notice-regime.csv
  - data/reference/parameters/b06-ar06-reg-b-notice-regime.csv
  - docs/spec/issues/b06-ar06-reg-b-notice-regime-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-06 && python3 scripts/check_rule_reads.py src/los/rules/ar06_reg_b_notice_regime.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b06-ar06-reg-b-notice-regime && python3 scripts/dev.py fmt
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:55:02Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-06: Regulation B notice regime

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-06; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-06.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar06_reg_b_notice_regime.py`: the function `reg_b_notice_regime(ctx, application_id)` with `@rule("AR-06", subject="application", depends_on=("AR-01",))` and `@implements("AR-06", "060", "061", "062", "063")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `regime_a`, `regime_b`, `regime_c`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `written_notice_with_reasons_floor` (bool, always true: 12 CFR 617.7300); `notice_days` (int or null: 30 for A and B; null for C, where the parameter `regime_c_notice_days` applies in the deadline step); `revenue_tested_party_ids` (list). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): the AR-01 outcome of each credit request of the application; each borrower row: `role`; its party: `gross_revenue_prior_fy`; parameter `reg_b_business_revenue_breakpoint`.
- Logic: No credit request: `indeterminate`. An AR-01 outcome `indeterminate` on any credit request: `indeterminate`.
- Logic: Any credit request with AR-01 `consumer`: `regime_a` (the most protective regime governs a mixed application; write an issue that states this assumption).
- Logic: Else test the revenue of each borrower party. `regime_c` only when each one has revenue over the breakpoint. Revenue at or below the breakpoint for any one: `regime_b`. A revenue that is absent gives `indeterminate`.
- `Result.cites`: 12 CFR 1002.9(a)(1), (a)(3)(i), (a)(3)(ii); 12 CFR 617.7300. `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar06.py`: `pytestmark = pytest.mark.spec("AR-06")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-06", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) Consumer: A. (2) Agricultural with revenue 1000000.00: B. With 1000000.01: C. (3) Two borrowers, one over and one under: B. (4) Mixed consumer and agricultural requests: A. (5) Revenue absent: indeterminate. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b06-ar06-reg-b-notice-regime.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b06-ar06-reg-b-notice-regime-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-06` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Gate (`python3 scripts/dev.py check && python3 scripts/trace.py require AR-06 && python3 scripts/check_rule_reads.py ...`): passed on 2026-12-04, 313 tests.
The batch draft was repaired: one line was too long. The issue file `b06-ar06-reg-b-notice-regime-mixed-application.md` was added. No borrower party gives `indeterminate`.

## Resume notes

(none)
