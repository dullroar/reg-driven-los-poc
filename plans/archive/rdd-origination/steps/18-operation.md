---
id: 18-operation
status: done
depends_on: [17-client]
touches:
  - src/los/operations/compliance_review.py
  - src/los/api/app.py
  - src/los/api/openapi.py
  - tests/api/test_compliance_review.py
  - tests/api/test_operation_roles.py
  - tests/api/operation_roles.d/rdd-review.csv
  - docs/api.md
  - docs/openapi.json
lane: none
gate: python3 scripts/dev.py test tests/api/test_compliance_review.py tests/api/test_operation_roles.py && python3 scripts/check_api_parity.py --docs --require compliance_review.get
requirements: [R3]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-16T13:40:00Z"
evidence: gate passed 2026-12-16 at tree ffa105f942a0 (driver-verified)
---

# Expose the restricted read through operations and HTTP

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Add the exact GET operation from contract.md. Use existing registry role controls and file checks before calling the client. Refuse unknown users, role override, mismatched requests and ambiguous dual-role claims. Preserve examiner read-only semantics. No changes to READ_ONLY_POSTS. Use current snapshot and clock. Add no-store and typed sanitized results. Update API examples and regenerate both copies with python3 scripts/dev.py run -- python scripts/gen_api_docs.py. Add the operation marker and extend incidental role inventory without removing any earlier protection.

## Acceptance

Call without screens for all roles, wrong IDs, unauthorized claims and valid partial results. Confirm no mutations or child call on refusal. Compare database before and after both successful calls. Verify stale input cannot display results.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.

### Resolution directives · 2026-12-16

The `compliance_review.get` operation, role/file checks, `Cache-Control: no-store`, sanitized failure handling, and API docs parity are implemented and pass the unchanged header gate on `5f68b89f`. After `17-client` is `done`, re-verify the unchanged gate and all required negative/role/no-mutation assertions, then mark `18-operation` `done`.

## Closure evidence

The worker reran the unchanged operation gate and API parity. A separate 27-test run at candidate 57234a54 also verified refusals before the reviewer call, correct routing for the assigned officer and examiner, no-store on successful reads, and identical serialized database contents. The integrated gate exercises the existing API and role tests.
