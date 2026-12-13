---
id: 11-snapshot
status: pending
depends_on: [10-controls]
touches:
  - src/los/review/__init__.py
  - src/los/review/snapshot.py
  - src/los/review/evidence.py
  - tests/review/test_snapshot.py
lane: none
gate: python3 scripts/dev.py test tests/review/test_snapshot.py
requirements: [R2]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Build a minimized, dated snapshot of one credit request

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use the normal read services, retained IDs and clock. Read reference/case-inputs.csv and verify conditional and nested fields against the release. A pre-decision file cannot invent a TRID consummation or an HMDA action date. Preserve the incomplete case and a specific reason, keeping usable domains live. Scope one application, selected credit request and optional loan. Build typed fact references, missing reasons, versions, parties, role-neutral comparison keys, release compatibility and canonical digest. Preserve precise timestamps. Reject cross-file scope and avoid a database read lock during the child call. Recheck freshness afterward. No full compliance_file serialization, private store bypass or applicant data dumps.

## Acceptance

Test two requests, one joint borrower, no booked loan, changed pricing, late backfill, frozen register, ambiguous document and mismatched policy. Reject poisoned input. Plant forbidden values and assert absence at field and text level. Repeated reads leave database and restricted access logs unchanged.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.
