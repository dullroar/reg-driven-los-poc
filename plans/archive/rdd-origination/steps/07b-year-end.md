---
id: 07b-year-end
status: done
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
claimed_by: codex cli-default
claimed_at: "2026-12-14T02:23:47Z"
evidence: gate passed 2026-12-14 (driver-verified)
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

The daily job now records a separate institution-year event and draft deadline for explicitly attested synthetic reporter scope. Compliance users can record an external submission attestation for the same institution and year. These attestations do not verify legal eligibility or a filing. Legacy year-only evidence remains separate. The annual LAR is still global and is outside this step.

The empty-application and populated upgrade replay test passed locally. It preserves locked register data and legacy evidence. The API and dictionary checks and context checks passed. The sandbox HTTP test stalled in the test client; run the exact gate on the host. The host diagnostic passed the first four HTTP cases before the final evidence-label and replay assertions were added. Verify the committed head with the exact gate before release.
