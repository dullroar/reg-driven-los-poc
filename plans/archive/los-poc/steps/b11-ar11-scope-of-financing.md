---
id: b11-ar11-scope-of-financing
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar11_scope_of_financing.py
  - tests/rules/test_ar11.py
  - data/reference/attributes.d/b11-ar11-scope-of-financing.csv
  - data/reference/parameters/b11-ar11-scope-of-financing.csv
  - docs/spec/issues/b11-ar11-scope-of-financing-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-11 && python3 scripts/check_rule_reads.py src/los/rules/ar11_scope_of_financing.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b11-ar11-scope-of-financing && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T17:55:08Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-11: Scope of financing

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-11; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-11.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar11_scope_of_financing.py`: the function `scope_of_financing(ctx, application_id)` with `@rule("AR-11", subject="application", depends_on=("AR-10",))` and `@implements("AR-11", "085", "086", "087")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `full_time`, `part_time`, `essentially_other_than_farming`, `not_applicable`, `prohibited_speculation`, `portfolio_cap_exceeded`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `permitted_purposes` (list: `all_creditworthy_needs`; or `agricultural`, `mortgage`, `family`; or `agricultural`); `purpose_allocation_ids_outside_scope` (list); `agricultural_income_share` (text or empty); `rural_home_cap_used_pct` (text or empty). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): the AR-10 result of the application (`outcome`, `details["party_id"]`); `application`: `speculation_attestation`; `party`: `farming_posture`; the `income_line` children of the newest `financial_statement` of the party (by `period_end`): `amount`, `agricultural`; each `purpose_allocation` of each credit request: `purpose_class`, `use_of_proceeds`; for a rural home: the loan amounts; parameters `rural_home_portfolio_cap_pct`, `outstanding_loans_prior_fye`, `rural_home_loans_outstanding`.
- Logic: AR-10 `indeterminate`: `indeterminate`. AR-10 `ineligible`, `processing_marketing` or `farm_related_service`: `not_applicable`.
- Logic: AR-10 `rural_home`: `portfolio_cap_exceeded` when `rural_home_loans_outstanding` plus the loan amounts is over the cap percent of `outstanding_loans_prior_fye`; else `not_applicable`. Put the used percent in the details. (`rural_home_loans_outstanding` is a parameter that stands in for a portfolio query.)
- Logic: AR-10 `farmer_rancher_aquatic`: `speculation_attestation` `N` gives `prohibited_speculation`; absent or `Unknown` gives `indeterminate`. Then the outcome is the `farming_posture` of the principal applicant.
- Logic: `permitted_purposes` by posture, as the specification says. `purpose_allocation_ids_outside_scope`: for `essentially_other_than_farming`, each allocation whose `purpose_class` is not `agricultural`; for `part_time`, each allocation with `purpose_class` `business_commercial`; for `full_time`, none.
- Logic: `agricultural_income_share`: agricultural income lines divided by all income lines, when a statement exists. It is information for the file; the posture is the underwriter's recorded classification. Write an issue: the specification gives no numeric test for the three postures.
- Logic: The district limit for processing and marketing loans is tracked by the funding bank. Say in a comment that the proof of concept does not check it, and name it in the issue.
- `Result.cites`: 12 CFR 613.3005, 613.3030(d)(2), 613.3010(b). `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar11.py`: `pytestmark = pytest.mark.spec("AR-11")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-11", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) Each of the three postures with its permitted purposes. (2) Attestation `N`: prohibited. Attestation absent: indeterminate. (3) A part-time farmer with a business purpose allocation: that ID is outside the scope. (4) A processing and marketing applicant: `not_applicable`. (5) Rural home under the cap, and over the cap (exactly at the cap passes). (6) Income share 0.6000 from two lines. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b11-ar11-scope-of-financing.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b11-ar11-scope-of-financing-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-11` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say if the batch draft passed as it was, was repaired, or was replaced.

## Resume notes

(none)
