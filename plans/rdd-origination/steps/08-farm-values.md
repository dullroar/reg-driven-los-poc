---
id: 08-farm-values
status: done
depends_on: [08a-farm-policy, 08b-collateral-policy, 08d-d16-warning-proof]
touches:
  - tests/rules/test_rdd_farm.py
  - docs/rdd-farm.csv
lane: none
gate: python3 scripts/dev.py test tests/rules/test_rdd_farm.py tests/rules/test_ar12.py tests/rules/test_ar13.py tests/rules/test_ar14.py tests/rules/test_ar15.py tests/rules/test_ar16.py tests/rules/test_ar19.py
requirements: [R1]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-15T17:25:58Z"
evidence: gate passed 2026-12-15 (driver-verified)
---

# Finish the Farm Credit and valuation settings migration

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Consolidate `docs/rdd-farm-policy.csv`, `docs/rdd-collateral-policy.csv` into this step's original
combined reader fragment. Reconcile per-decision coverage and add its
shared scenario tests. The preceding step files own the native paths
described below and must meet their relevant requirements. Keep the
original combined gate.


Use the census to replace fixed agribusiness, classification, guarantee, territory, appraisal, flood and HVCRE choices including the flood escrow asset cutoff. AR-14 must expose an approximation for start year or stale income instead of presenting exact proof. Keep frozen history and separate program duties. Check overlapping income and ambiguous attribution. Record all reader IDs and remaining shared sites in the CSV fragment. Apply D05–D08, D11–D12, D15–D16 and D25 where relevant. Distinguish the fictional YBS screen from eligibility. Preserve the adopted guidance boundary separately from dated regulatory rows. Record per-decision tests in the farm fragment.

## Acceptance

Under a temporary release, mutate one setting per family and verify a changed decision and provenance. Check normal, missing, conflicting and just-over cases in regimes.md. Keep signed and locked data intact.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

The combined fragment retains predecessor reader IDs and their scoped limits.
The cross-family test module reuses predecessor proofs for YBS, territory,
eligibility, lending limit, appraisal and flood; those are not independent new
proofs. It adds a synthetic HVCRE mutation with its exact review result and
source identity. D16 warning proof remains in `tests/test_suite_projection.py`.
No-peer clearance, part-time approval, complete portfolio, signed normal-year
income, D11 notice and existing-exposure material-change review remain separate.
