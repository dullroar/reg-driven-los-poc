---
id: b09-ar09-fca-eir-disclosure
status: done
depends_on: [b00-wave-rules]
touches:
  - src/los/rules/ar09_fca_eir_disclosure.py
  - tests/rules/test_ar09.py
  - data/reference/attributes.d/b09-ar09-fca-eir-disclosure.csv
  - data/reference/parameters/b09-ar09-fca-eir-disclosure.csv
  - docs/spec/issues/b09-ar09-fca-eir-disclosure-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require AR-09 && python3 scripts/check_rule_reads.py src/los/rules/ar09_fca_eir_disclosure.py
agent: script
fallback: claude
run: python3 tools/batch_wave.py apply --wave plans/los-poc/waves/rules.json --step b09-ar09-fca-eir-disclosure && python3 scripts/dev.py fmt
claimed_by: script cli-default
claimed_at: "2026-12-04T17:55:08Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# AR-09: FCA effective interest rate disclosure

One applicability rule of specification section 5: a pure function and its tests. On the first attempt a script copies the batch drafts into place (`tools/batch_wave.py apply`) and formats them. If the gate then passes, the step is done with no agent. If you are an agent, the drafts did not pass or did not exist: the files in your worktree can be drafts. Do not trust them. Read the rule in the specification, repair or replace the module and the tests, and make the gate pass. Notes from the drafter, if any, are in `plans/los-poc/drafts/rules/<unit>/NOTES.md`.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 5, rule AR-09; the parameters of section 1 that it names; the acceptance tests of section 11 that name AR-09.
- `plans/los-poc/architecture.md`: sections 4, 6, 8 and 9.
- `src/los/rules/base.py`, `src/los/rules/ar03_reg_z_coverage.py`, `tests/rules/test_ar03.py`: the contract and the worked example.
- `data/reference/attributes.csv`, `data/reference/attributes.d/a09-rules-base.csv`, `data/reference/parameters/base.csv`: the names you can read.

## Change

- `src/los/rules/ar09_fca_eir_disclosure.py`: the function `fca_eir_disclosure(ctx, credit_request_id)` with `@rule("AR-09", subject="credit_request", depends_on=("AR-03",))` and `@implements("AR-09", "071", "093")`. Follow the form of `src/los/rules/ar03_reg_z_coverage.py`: module docstring with the rule in short form, outcome constants, the tuple `OUTCOMES`, one function.
- Outcomes (the constant values, exactly): `required`, `not_required`, and `indeterminate`.
- `Result.details` keys (exactly; gates, screens and reports read them): `existing_borrower_trigger` (bool); `allocation_method` (text or empty: the parameter `eir_allocation_method`, when the application has more than one credit request). Put a `Decimal` in `details` as text and a date as ISO text.
- Facts and parameters to read (names from the catalog): the AR-03 outcome of the credit request; `credit_request`: `existing_borrower_new_note` (default false); the count of credit requests of the application; parameter `eir_allocation_method` (only when the count is over 1).
- Logic: `required` when the AR-03 outcome starts with `exempt`. `not_required` when it is `covered` (the Regulation Z disclosures apply). `indeterminate` when AR-03 is `indeterminate`.
- Logic: The rule decides only that the disclosure is required. The calculation of the rate is in `src/los/calc/` (another step).
- `Result.cites`: 12 CFR 617.7105, 617.7125, 617.7130. `Result.rationale`: one or two plain sentences that a loan officer can read.
- `tests/rules/test_ar09.py`: `pytestmark = pytest.mark.spec("AR-09")`. Build each context with `RuleContext.for_test(...)` and call `evaluate("AR-09", ctx, subject_id)`. Write a small helper in the test file that builds the usual context, so that each test changes one thing. Required tests: (1) Exempt by purpose: required. (2) Exempt because no borrower is a natural person: required. (3) Covered: not required. (4) Two credit requests: the allocation method is in the details. (5) AR-03 indeterminate. Also: one test that a missing required fact gives `indeterminate` and names the fact in `missing_facts`.
- If the rule needs a fact that no catalog file has, add it in `data/reference/attributes.d/b09-ar09-fca-eir-disclosure.csv` and write an issue. If the specification is silent or unclear on a point, build the more restrictive reading, mark the place with a comment, and write `docs/spec/issues/b09-ar09-fca-eir-disclosure-<short-name>.md`.

## Do not change

- `src/los/rules/base.py` and the other rule modules.
- The shared catalog files (`attributes.csv`, `attributes.d/a09-rules-base.csv`, `parameters/base.csv`).
- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- a09-rules-base: the rule contract, AR-01, AR-03, the extra attributes of the rules.
- b00-wave-rules: the batch drafts and their record.

## Done when

- `python3 scripts/trace.py require AR-09` passes.
- Each row of the rule in the specification has a test. Each threshold has a test on both sides.
- The module imports nothing from `los.db`, `los.facts`, `los.clock` or `sqlite3`.
- The gate passes.

## Record

Write the gate command, the result and the date here when the gate passes. Add each decision that a later step needs (names, signatures, file shapes). Say if the batch draft passed as it was, was repaired, or was replaced.

## Resume notes

(none)
