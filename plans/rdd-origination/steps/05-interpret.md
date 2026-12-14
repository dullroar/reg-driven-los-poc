---
id: 05-interpret
status: done
depends_on: [04-history]
touches:
  - docs/spec/issues/**
  - docs/spec/rdd-suite.md
  - docs/institution/rdd-decisions.md
  - docs/rdd-mapping.csv
  - tests/tools/test_rdd_crosswalk.py
lane: none
gate: python3 scripts/check_issues.py && python3 scripts/dev.py test tests/tools/test_rdd_crosswalk.py
requirements: [R2]
claimed_by: codex cli-default
claimed_at: "2026-12-14T00:52:03Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Record the scoped LOS readings and tests to protect

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Write a dated supplement with issue IDs and authority links for the joined advisory operation and interpretations in assessment.md. Compare revision 5 with the release and all 19 transfer records. Record exact protections for baseline vs applicable limit, later trigger, N-05 scope, YBS evidence, same-stage audit, P-16 status, monitoring and duties that are one-sided. Give disputed branches conservative review outcomes. Map newly needed data and provenance to existing operations. Treat a conflict with the public spec as an explicit issue for the operator. Assign each of the 63 seeds in issues.csv to a worker and dated evidence test. Map D01–D25 to controls, workflow acts and review evidence. Resolve the OI-10 exclusion list, P-16 inventory and OI-02 supersession in current guidance. Keep historical records intact.

## Acceptance

Check every disputed row has authority, date meaning, native ID, fixture, result and fallback. No guesstimated text or automatic weakening of a gate. Preserve named deferrals until evidence justifies change.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.
