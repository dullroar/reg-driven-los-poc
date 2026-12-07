---
id: b16-ar16-flood
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar16_flood.py
  - tests/rules/test_ar16.py
  - data/reference/attributes.d/b16-ar16-flood.csv
  - data/reference/parameters/b16-ar16-flood.csv
  - docs/spec/issues/b16-ar16-flood-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-16 && python3 scripts/check_rule_reads.py src/los/rules/ar16_flood.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b16-ar16-flood && python3 scripts/dev.py fmt
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:56:47Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-16: Flood determination, insurance and escrow

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-16; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-16.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar16_flood.py`: the function `flood(ctx, collateral_link_id)` with `@rule("AR-16", subject="collateral_link", depends_on=("AR-01", "AR-02"))` and `@implements("AR-16", "151", "156", "157", "160", "164")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `no_structure`, `determination_required`, `not_in_sfha`, `in_sfha_no_nfip`, `designated_loan`, `exempt`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `required_coverage` (text or empty); `notice_required` (bool: the structure is in an SFHA); `escrow_required` (bool); `escrow_exception` (text or empty); `exemption` (text or empty); `nfip_limit_key` (text or empty); `flood_determination_id` (text or empty). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): `collateral`: `has_structure`, `collateral_type`, `residential_units`, `state_owned_self_insured`, `association_paid_flood_policy` (flags default false); `structure` children: `residential_use`, `detached_from_primary_residence`, `insurable_value`; the `flood_determination` child of the collateral with the latest `determination_date`: `in_sfha`, `community_participates`; the parent `credit_request`: the loan amount, `term_months`, `home_equity_line` (default false); `collateral_link`: `lien_position`, `senior_lien_flood_coverage_adequate`; the AR-01 outcome of the credit request; the AR-02 result of the collateral (`details["residential_improved_real_estate_flood"]`); parameters: `flood_small_loan_amount`, `flood_small_loan_term_months`, `flood_cap_at_insurable_value`, `nfip_limit.<year>.<key>` (the year of `ctx.as_of`; build the name in the code with `# check_rule_reads: ignore` and the reason).
- Logic: `has_structure` `N`: `no_structure`. No flood determination row: `determination_required` (a completed form is needed first, wherever the property is).
- Logic: `in_sfha` `N`: `not_in_sfha`. `in_sfha` `Y` and `community_participates` `N`: `in_sfha_no_nfip` with `notice_required` true and no insurance requirement.
- Logic: Both `Y`: a designated loan, unless exempt (first match): `state_owned_self_insured`; `small_loan` (amount at or below the parameter and term at or below the parameter); `detached_non_residential_structure` (the collateral has structures, and each one is detached from the primary residence and not residential). An exemption gives `exempt` with `notice_required` still true.
- Logic: `required_coverage` for a designated loan: the lesser of the loan amount and the NFIP limit; when the parameter `flood_cap_at_insurable_value` is true, also the sum of the `insurable_value` of the structures. NFIP key: `residential_1_4_building` for 1 to 4 residential units, `other_residential_building` for 5 or more, else `non_residential_building`.
- Logic: Escrow: required for a designated loan when the AR-02 flood flag is true or the collateral type is `manufactured_home`, unless (first match): `business_or_agricultural_purpose` (AR-01 is not `consumer`), `subordinate_lien_senior_coverage` (`lien_position` over 1 and the senior coverage fact is `Y`), `association_policy`, `home_equity_line`, `term_12_months_or_less`. A nonperforming loan is not an origination case; say so in a comment.
- Logic: A private policy and its acceptance are checked at the closing gate, not here.
- `Result.cites`: 12 CFR 614.4930, 614.4932, 614.4935, 614.4940, 614.4955. `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar16.py`: `pytestmark = pytest.mark.spec("AR-16")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-16", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) AT-15 values: a building in an SFHA, the community participates, loan 400000.00, NFIP limit 250000.00 for a single home: `designated_loan` with coverage 250000.00; with a limit of 500000.00 the coverage is 400000.00. Do not use the `AT-15` mark. (2) No structure. (3) A structure with no determination. (4) Not in an SFHA. (5) In an SFHA, no participation: notice required, no coverage. (6) Small loan 5000.00 for 12 months: exempt; 5000.01: designated. (7) A detached machine shed only: exempt. (8) Insurable value cap on and off. (9) A consumer home loan: escrow required. Each escrow exception. (10) `in_sfha` `Unknown`: indeterminate. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b16-ar16-flood.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b16-ar16-flood-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-16` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require AR-16 && python3 scripts/check_rule_reads.py src/los/rules/ar16_flood.py`. Result: pass (691 tests), 2026-12-04.
The batch draft was repaired: one lint error (SIM102, nested `if`) was fixed. Signature: `flood(ctx, collateral_link_id)`.

## Resume notes

(none)
