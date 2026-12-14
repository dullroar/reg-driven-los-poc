---
id: 06-pricing
status: done
depends_on: [05-interpret]
touches:
  - src/los/rules/ar05_hpml.py
  - src/los/rules/ar13_collateral_evaluation_type.py
  - src/los/rules/base.py
  - src/los/rules/engine.py
  - src/los/rules/sources.py
  - src/los/services/pricing.py
  - src/los/services/valuation.py
  - src/los/deadlines/**
  - src/los/workflow/gates/**
  - src/los/operations/valuations.py
  - src/los/operations/applications.py
  - src/los/api/openapi.py
  - data/reference/attributes.d/rdd-pricing.csv
  - data/reference/entities.d/rdd-pricing.csv
  - tests/rules/test_ar05*.py
  - tests/api/test_hpml_pending_appraisal.py
  - tests/api/test_rdd_pricing.py
  - tests/workflow/test_hpml_closing_evidence.py
  - tests/api/operation_roles.d/rdd-pricing.csv
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar05.py tests/api/test_rdd_pricing.py tests/api/test_hpml_pending_appraisal.py tests/workflow/test_hpml_closing_evidence.py && python3 scripts/check_api_parity.py --docs && python3 scripts/check_rule_reads.py
requirements: [R2]
claimed_by: codex cli-default
claimed_at: "2026-12-14T01:11:11Z"
evidence: gate passed 2026-12-14 (driver-verified)
---

# Repair HPML branching and its downstream obligations

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Use exact principal and source at the correct stage. Select a verified limit for year, geography and units or require sourced evidence. Reject lower, stale or mismatched values. Missing support above the baseline stays indeterminate until resolved. Keep planned amounts provisional and recheck at consummation. Carry the actual later DL-15 trigger only with history. Preserve earlier conservative operational protections. Test recalculation through AR-13, G-05 and copy clocks. Use a typed evidence action if needed and regenerate API and dictionary outputs using python3 scripts/dev.py run -- python scripts/gen_api_docs.py and python3 scripts/gen_data_dictionary.py. Preserve the existing jumbo boundary and note-precedence assertions by supplying the missing proof in those fixtures.

## Acceptance

Run the two assessment probes, baseline at equality, the true jumbo branch, a high-cost example and a stale reference. Revised terms cannot inherit a no-second-appraisal decision. Demonstrate a real duty or visible hold rather than changing just the label.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.
