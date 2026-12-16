---
id: 03-project
status: done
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
claimed_by: codex cli-default
claimed_at: "2026-12-14T00:29:56Z"
evidence: gate passed 2026-12-14 (driver-verified)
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

The exact gate ran 18 tests. The protected container and parameter-check tests ran 51 tests. The context checks also ran. The demo image includes `suite.lock.json` and `suite_data/` for the load-time verification.

The projection checks 86 exported reference files. It checks five sealed local reference files and two historical inputs by digest. The historical decision ledger and actor-scoped delegations are not generated. The role-wide delegation rows are reconciled with the registry. The lead accepted this staged treatment for this step.

The P-5 income limit is generated from the registry. An isolated test changes the registry value, detects drift, regenerates the file and reads the new value through the parameter loader. The selector also has date, unit, ambiguity and unknown tests.

The inventory has 614 rows: 415 held setting evidence rows covering 263 settings, and 199 registry decision evidence rows. `python3 scripts/check_rdd_coverage.py --strict` returns exit 1 for the 415 held rows. Steps 08 through 10 own the remaining reader conversion, exact test mapping and mutation proof. Full value and mark validation and end-to-end drift tests also remain for those readers.

The static check compares rule and deadline literals, comparisons and fallbacks with the frozen candidate multiset. It checks that named evidence paths exist. For an explicitly mapped row it checks that the reader and test function symbols exist. These checks do not prove that a test exercises a reader or that a reader selects the correct value.
