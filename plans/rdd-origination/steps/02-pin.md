---
id: 02-pin
status: done
depends_on: [01-import]
touches:
  - suite.lock.json
  - suite_data/**
lane: none
gate: python3 scripts/import_rdd.py --check
requirements: [R1]
agent: operator
claimed_by: operator
claimed_at: "2026-12-14T00:11:36Z"
evidence: gate passed 2026-12-14 (operator step, driver-verified)
---

# Install the operator-verified foundation export

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Operator only. In the plan branch confirm RDD_BUNDLE against the lead’s verified revision and digest. Run python3 scripts/import_rdd.py --install. Review and commit only the generated lock and verified data. Check ignored files and archive size. No other repository edits. Resume the driver.

## Acceptance

A fresh step worktree can verify the full imported release without sibling directories. Record the exact revision and digest in review evidence. Any missing prerequisite stays pending.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.
