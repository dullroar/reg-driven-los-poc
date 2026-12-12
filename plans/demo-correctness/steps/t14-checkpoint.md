---
id: t14-checkpoint
status: pending
depends_on: [t13-disclosure-screens]
touches:
  - src/los
  - data/reference
  - data/seed
  - data/demo
  - tests
  - test-cases
  - docs/spec/issues
  - docs/spec/deferred.csv
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
  - docs/glossary.md
  - README.md
  - docs/README.md
  - docs/what-this-proves.md
  - docs/extending.md
  - docs/demo-script.md
  - docs/regulatory-reporting.md
  - docs/architecture.md
  - docs/run-with-docker.md
  - docs/traceability.md
  - docs/walkthrough
  - docs/job-aids
  - plans/demo-correctness/records
lane: none
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates && python3 scripts/check_docs.py reader && python3 scripts/check_docs.py walkthrough && python3 scripts/check_context.py && test -s test-cases/results/cycle-8-summary.md
agent: codex
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Checkpoint T: make the documents, the walks and the system test current after TRID and ability to repay

## Read first

- The record of each step from `t01` to `t13`.
- `test-cases/README.md`; `docs/job-aids/README.md`; `docs/extending.md`, Part 1 item 5.

## Change

- Run each command of the gate. Repair the cause of each failure in the smallest way.
- Make `docs/traceability.md` again. Make the numbers and the limits of `docs/what-this-proves.md` true: the disclosures have the content and not the official layout.
- Run the walks. Change the walk files, the job aid text and the images where a screen changed.
- Add black-box cases to `test-cases/`: a tolerance excess with its refund, an irregular APR, a corrected Closing Disclosure with a new waiting period, a debt-to-income ratio, and a loan that fails the qualified mortgage test. Write `test-cases/results/cycle-8-run.md` and `test-cases/results/cycle-8-summary.md`.
- Do not change the specification. Write an issue file if it is wrong.

## Done when

- Each command of the gate passes.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- The December 12, 2026 precheck on the disclosure-screen candidate found 28 acceptance IDs without test markers. `python3 scripts/trace.py coverage --strict` reported 190 of 218 done. `python3 scripts/trace.py reqs --strict` passed with 213 built and 27 deferred.
- Compare each missing ID with its full acceptance row in specification section 11. Some examples already have tests in `tests/calc/test_t04_tolerance.py`, `tests/calc/test_t05_appendix_j.py`, `tests/calc/test_t06_loan_calculations.py`, `tests/services/test_t08_loan_estimate_calculations.py`, `tests/services/test_t09_closing_cash_comparison.py`, and `tests/rules/test_ar22.py`. Use a marker where the test proves the example. Add an assertion or a case where evidence is missing.
- The reader check found 57 stale lines in `docs/traceability.md`. The walkthrough check found stale excerpts in chapters 02, 03 and 04. Run both checks again after the acceptance tests and document updates.
