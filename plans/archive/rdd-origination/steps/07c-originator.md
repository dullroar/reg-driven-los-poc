---
id: 07c-originator
status: done
depends_on: [07b-year-end]
touches:
  - src/los/operations/originators.py
  - src/los/reports/hmda_originator.py
  - src/los/reports/hmda_register_evidence.py
  - src/los/reports/hmda.py
  - tests/api/test_rdd_originator.py
  - docs/spec/issues/b03-originator-evidence-correction.md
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
gate: python3 scripts/dev.py test tests/api/test_rdd_originator.py tests/api/test_b03_originator_recording.py tests/api/test_hmda_lock_decisions.py tests/api/test_operation_roles.py && python3 scripts/check_api_parity.py --docs && python3 scripts/gen_data_dictionary.py --check
requirements: [R5]
claimed_by: codex cli-default
claimed_at: "2026-12-14T02:32:28Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Correct originator evidence without rewriting a locked register

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use D14 with the existing authorized compliance role. Add explicit supersession for the involved originator at action date. Require source, reason, prior evidence, different reviewer and request identity. Recompute only the open row. On a locked record preserve the original and record a pending amendment separately. Keep registry and purchased-loan limits explicit. Use the operation registry, preserve all existing permissions and regenerate affected API and data dictionary files. Include populated database upgrade and replay tests for any schema changes.

## Acceptance

Exercise valid correction, stale or competing claims, self-approval, unsupported NA, later reassignment, missing source and a locked register. Check retained IDs and exact original lock bytes through HTTP.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The correction binds the application, request, action date fact, prior and successor involvement fact versions, independent reviewer, source and reason. An open correction rebuilds only the request. A locked correction stays pending. The correction retains original row and lineage bytes and exposes only their digests. Other rows and immutable completion snapshots remain unchanged. Conflicting primaries, unsupported identifier exceptions and registry or purchased-loan review remain holds.

The host diagnostic passed seven HTTP cases with digest-only reads and action-date version binding. API parity and dictionary checks passed locally. Run the exact host gate on the committed head before release. The sandbox HTTP client can stall.
