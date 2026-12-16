---
id: 11-snapshot
status: done
depends_on: [10-controls]
touches:
  - src/los/review/__init__.py
  - src/los/review/snapshot.py
  - src/los/review/evidence.py
  - tests/review/test_snapshot.py
lane: none
gate: python3 scripts/dev.py test tests/review/test_snapshot.py
requirements: [R2]
claimed_by: "Codex"
claimed_at: "2026-12-16T01:55:09Z"
evidence: "Commit d0c2e37e. Exact snapshot gate passed 23 tests; full lint passed. The scoped review regression passed with transport and live-local tests excluded."
---

# Build a minimized, dated snapshot of one credit request

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use the normal read services, retained IDs and clock. Read reference/case-inputs.csv and verify conditional and nested fields against the release. A pre-decision file cannot invent a TRID consummation or an HMDA action date. Preserve the incomplete case and a specific reason, keeping usable domains live. Scope one application, selected credit request and optional loan. Build typed fact references, missing reasons, versions, parties, role-neutral comparison keys, release compatibility and canonical digest. Preserve precise timestamps. Reject cross-file scope and avoid a database read lock during the child call. Recheck freshness afterward. No full compliance_file serialization, private store bypass or applicant data dumps.

## Acceptance

Test two requests, one joint borrower, no booked loan, changed pricing, late backfill, frozen register, ambiguous document and mismatched policy. Reject poisoned input. Plant forbidden values and assert absence at field and text level. Repeated reads leave database and restricted access logs unchanged.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Evidence

The exact snapshot gate passed 23 tests offline at `d0c2e37e`. Full project
lint passed. The review suite passed with the transport and live-local modules
excluded; no live reviewer was called. Tests cover scoped requests and a joint
borrower, no loan, repricing, recorded late backfill, release and local policy
mismatch, contradictory source documents, poisoned data, read-only snapshots,
and freshness after the child call. A real locked register row remains unchanged
and cannot create an unbooked action. A separate synthetic locked-row source
exercises the positive HMDA spread and stale lineage behavior.

The pinned 1.1 wire has no field-level reason on a ready case. The snapshot
withholds ambiguous or late facts and their source references while retaining
usable sibling facts. Missing whole domains carry an explicit reason. Before
transport, the snapshot checks bounded wire evidence and native property names
and primitive types against the authenticated release. Native semantic
constraints such as enum, range and conditional rules remain reviewer checks.

The separate full check passed on `df5199e6`. It ran 26 catalog tests and
6,150 remaining tests, with 20 skips and 23 subtests. The test ID comparison
retained all 6,177 prior IDs and added 19. The live paired check is recorded
in [21-joined-proof](21-joined-proof.md).
