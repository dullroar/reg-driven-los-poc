---
id: 01-import
status: done
depends_on: []
touches:
  - scripts/import_rdd.py
  - scripts/AGENTS.md
  - src/los/suite_data.py
  - tests/test_suite_import.py
lane: none
gate: python3 scripts/dev.py test tests/test_suite_import.py
requirements: [R1]
claimed_by: codex cli-default
claimed_at: "2026-12-14T00:10:48Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Build an offline importer against the released contract

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Read the foundation release manifest, contract and consumer view in the staged export. Implement the exact install and check interface from contract.md. Test in temporary roots with fixture bundles. Pin the selected revision and digest as well as verifying content. Reject unsafe paths, symlinks, unexpected data, dirty replacements, unsupported versions and digest changes. No automatic downloads. Rebuild indexes. The install step alone owns the actual imported bytes.

## Acceptance

A good import is idempotent and offline, bad input cannot corrupt a working release, an interrupted staging operation leaves the old release usable, and a previous verified version can be selected. Tests pass before the real bundle is installed.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.
