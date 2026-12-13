---
id: 07b-year-end
status: pending
depends_on: [07a-revisions]
touches:
  - src/los/operations/jobs.py
  - src/los/services/daily.py
  - src/los/reports/hmda_completion.py
  - src/los/deadlines/**
  - src/los/operations/hmda.py
  - tests/api/test_rdd_year_end.py
  - docs/spec/issues/a16-hmda-reporting-year-event-production.md
  - src/los/api/openapi.py
  - src/los/api/app.py
  - docs/api.md
  - docs/openapi.json
  - tests/api/test_operation_roles.py
  - tests/api/operation_roles.d/rdd-acts.csv
  - src/los/db/**
  - data/reference/system_tables.d/rdd.csv
  - docs/data-dictionary.md
lane: none
gate: python3 scripts/dev.py test tests/api/test_rdd_year_end.py tests/api/test_a12_hmda_completion.py tests/api/test_operation_roles.py && python3 scripts/check_api_parity.py --docs && python3 scripts/gen_data_dictionary.py --check
requirements: [R5]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Produce the HMDA institution-year event through the daily job

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use D13. Let the existing administrator jobs.run_daily produce reporting_year_ended for each supported eligible missed institution-year once. Preserve event date separately from recorded time. Use institution scope through completion and the draft reporting deadline. Remove any dependency on an arbitrary application. No public submission or assumed eligibility. Use the operation registry, preserve all existing permissions and regenerate affected API and data dictionary files. Include populated database upgrade and replay tests for any schema changes.

## Acceptance

Test a year change, delayed first run, retry, concurrent runs, holiday or weekend deadlines, no applications, unknown scope and a nonreporter. Verify evidence and locked rows survive. Missing submission evidence stays distinct from a recorded filing.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.
