---
id: 03-project
status: pending
depends_on: [02-pin]
touches:
  - Dockerfile.demo
  - scripts/project_rdd.py
  - scripts/check_rdd_coverage.py
  - scripts/AGENTS.md
  - data/reference/**
  - docs/institution/decisions.csv
  - docs/institution/decisions.md
  - docs/rdd-mapping.csv
  - src/los/suite_data.py
  - src/los/params.py
  - src/los/db/loader.py
  - tests/test_suite_projection.py
  - tests/test_params.py
  - scripts/check_parameters.py
lane: none
gate: python3 scripts/project_rdd.py --check && python3 scripts/check_parameters.py && python3 scripts/check_rdd_coverage.py --inventory && python3 scripts/dev.py test tests/test_suite_projection.py tests/test_params.py
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Make LOS reference data a checked projection

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Generate compatibility CSV and JSON inputs, including all reference tables and institution decisions, from the one verified release. Preserve catalog types, readers and IC-7, existing mark types and trace to richer provenance. Verify projected files at load. Make python3 scripts/project_rdd.py --write and --check reproducible, including unexpected extra files. Inventory all settings from contract.md with exact reader and test paths in docs/rdd-mapping.csv. --inventory must reject unclassified candidates. --strict must reject any unconverted reader. Keep unrelated schema and taxonomy files hand-maintained only if no configurable values remain in them. Refresh indexes.

## Acceptance

Round trip all existing dated rows with inclusive edges, year changes, missing year, unit errors and unknowns. Reject dirty CSV, unsupported mark, omitted decision and a new hardcoded threshold. Keep every older parameter and reference check at least as strong.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

- Failing command: `python3 scripts/check_rdd_coverage.py --strict` (exit 1, 415 setting evidence rows are not converted).
- Working revision: `a56b6f2476e1` plus this partial change.
- Observed phase: implementation.
- Saved work: 86 exported reference files are checked against the release. Five sealed local reference files and two historical inputs are digest checked. The role-wide delegation rows are reconciled. The P-5 income limit is generated from the registry. The inventory records held settings and registry decision evidence.
- Missing permission or path: none.
- Next verification: reconcile held readers with their tests, then run the exact gate and `python3 scripts/check_rdd_coverage.py --strict`.

The registry selector has date, unit, ambiguity and unknown tests. The P-5 parameter loader reads a generated registry value. Other existing readers do not use the selector yet. Exact reader and test mapping, full value and mark validation, and end-to-end drift tests remain. The historical decision ledger and actor-scoped delegations are retained as digest-bound inputs, not generated projections. Confirm their treatment against acceptance. No coverage claim is made for the unconverted readers.

The demo image includes `suite.lock.json` and `suite_data/`. The protected container context test ran after that change.
