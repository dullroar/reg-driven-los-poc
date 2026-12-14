---
id: 08-farm-values
status: pending
depends_on: [07c-originator, 07d-setting-reader]
touches:
  - src/los/rules/ar10_eligibility_class.py
  - src/los/rules/ar11_scope_of_financing.py
  - src/los/rules/ar12_territory.py
  - src/los/rules/ar13_collateral_evaluation_type.py
  - src/los/rules/ar13_income_capacity.py
  - src/los/rules/ar14_ybs.py
  - src/los/rules/ar15_lending_limit.py
  - src/los/rules/ar16_flood.py
  - src/los/rules/ar19_hvcre.py
  - src/los/rules/flood_escrow.py
  - src/los/rules/flood_escrow_projection.py
  - src/los/flood_facts.py
  - src/los/services/valuation.py
  - src/los/services/relationships.py
  - src/los/services/guarantees.py
  - src/los/reports/ybs.py
  - src/los/risk_rating.py
  - tests/rules/test_rdd_farm.py
  - docs/rdd-farm.csv
lane: none
gate: python3 scripts/dev.py test tests/rules/test_rdd_farm.py tests/rules/test_ar12.py tests/rules/test_ar13.py tests/rules/test_ar14.py tests/rules/test_ar15.py tests/rules/test_ar16.py tests/rules/test_ar19.py
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Finish the Farm Credit and valuation settings migration

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use the census to replace fixed agribusiness, classification, guarantee, territory, appraisal, flood and HVCRE choices including the flood escrow asset cutoff. AR-14 must expose an approximation for start year or stale income instead of presenting exact proof. Keep frozen history and separate program duties. Check overlapping income and ambiguous attribution. Record all reader IDs and remaining shared sites in the CSV fragment. Apply D05–D08, D11–D12, D15–D16 and D25 where relevant. Distinguish the fictional YBS screen from eligibility. Preserve the adopted guidance boundary separately from dated regulatory rows. Record per-decision tests in the farm fragment.

## Acceptance

Under a temporary release, mutate one setting per family and verify a changed decision and provenance. Check normal, missing, conflicting and just-over cases in regimes.md. Keep signed and locked data intact.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.
