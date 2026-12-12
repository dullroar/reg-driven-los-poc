---
id: a06-register-lineage
status: done
depends_on: [a05-hmda-lock]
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
lane: none
gate: python3 scripts/dev.py test tests/reports tests/controls tests/api -k 'lineage or version' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T00:30:40Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Keep the version IDs that built each locked register row

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-9.
- Specification section 10, IC-4.
- `docs/spec/issues/f05-review-data-controls-report-lineage.md`; `src/los/reports/lineage.py`; `src/los/reports/hmda.py`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- When a quarter is locked, store with each register row the fact, parameter and determination version IDs that built each field.
- The lineage of a locked row reads the stored IDs. A later change of a fact does not change the lineage or the row.
- Describe each new table and column in `data/reference/system_tables.d/a06-register-lineage.csv`.
- Update the issue file.

## Done when

- A test locks a quarter, changes a fact, and reads the same row and the same lineage as before.
- The control test of IC-4 covers the HMDA register and has no exception for it.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- The test ran first and reproduced drift. After the quarter locked, the old lineage query returned the later census tract instead of the tract stored in the row.
- Capture evidence at build time, in the transaction that stores the row. The lock checks the capture. It does not re-read current data to fill lineage. Previously locked rows without a capture stay unchanged and report lineage as unavailable.
- The stored version IDs do not grant access to monitoring records. A read of a locked monitoring value requires the same role and access log as any other monitoring read.

## Resume notes

(none)
