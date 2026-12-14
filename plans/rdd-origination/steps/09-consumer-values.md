---
id: 09-consumer-values
status: pending
depends_on: [07c-originator, 07d-setting-reader]
touches:
  - src/los/rules/ar01_primary_purpose.py
  - src/los/rules/ar02_dwelling_flags.py
  - src/los/rules/ar03_reg_z_coverage.py
  - src/los/rules/ar04_trid_coverage.py
  - src/los/rules/ar05_hpml.py
  - src/los/rules/ar06_reg_b_notice_regime.py
  - src/los/rules/ar07_reg_b_appraisal_and_monitoring.py
  - src/los/rules/ar08_hmda.py
  - src/los/rules/ar09_fca_eir_disclosure.py
  - src/los/rules/ar20_respa_coverage.py
  - src/los/rules/ar21_mla_coverage.py
  - src/los/rules/ar22_ability_to_repay.py
  - src/los/rules/mla_annual_threshold_draft.py
  - src/los/rules/mla_asset_purchase_draft.py
  - src/los/rules/mla_check_timing_draft.py
  - src/los/rules/mla_order_period.py
  - src/los/rules/mla_personal_scope.py
  - src/los/rules/mla_terms_draft.py
  - src/los/rules/respa_lender.py
  - src/los/rules/respa_property.py
  - src/los/rules/respa_transaction.py
  - src/los/rules/atr_evidence_scope.py
  - src/los/calc
  - src/los/calc/__pycache__
  - src/los/services/atr.py
  - src/los/services/pricing.py
  - src/los/services/disclosures.py
  - src/los/monitoring.py
  - tests/rules/test_rdd_consumer.py
  - docs/rdd-consumer.csv
  - src/los/rules/ar17_fcra_adverse_action.py
  - src/los/rules/ar18_risk_based_pricing.py
lane: none
gate: python3 scripts/dev.py test tests/rules/test_rdd_consumer.py tests/rules/test_ar05.py tests/rules/test_ar22.py tests/test_monitoring.py && python3 scripts/check_rule_reads.py
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Finish the consumer and disclosure settings migration

## Inputs and boundaries

Read the root agent contract, this plan's goal, spec and [shared decisions](../reference/contract.md). Use [the review](../reference/assessment.md) and [edge cases](../reference/regimes.md) for this scope. Apply [the issue rules](../reference/alignment.md) and [lender decisions](../reference/lender-decisions.md) to the assigned [seed rows](../reference/issues.csv). The predecessors in the header supply the working files. Confirm their revisions. Trace the listed paths to the reader, generated copies and failure path before editing. If a path or expectation is missing, record the exact amendment needed. Preserve protected tests and all files outside scope.

## Work

Remove duplicate dates and values such as TIERS, ASSETS, default percentages, MLA annual oracle, order and reporting windows, RESPA lender number, Reg B days, FCRA pricing routes and bridge term. Verify actual callers before changing pure helper signatures. Distinguish test-only oracles from active readers. Bind any missing selectors and evidence choices to the release. Cover monetary precision, APR and APOR scope. List all reader IDs and leftover shared sites in the fragment. Apply D03–D04, D09–D10, D17–D19 and D22–D24 where relevant. No inherited HPML escrow exemption or undocumented electronic delivery. Record per-decision tests in the consumer fragment.

## Acceptance

Demonstrate no fallback on unavailable annual records. Verify boundary equality and both sides, scope changes and invalid evidence. New settings must alter the intended active route, with no role leak.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. For a new test module require actual executed assertions. Record any missing verification, remaining risk and next command. Do not claim completion on an empty discovery run. Keep the gate unchanged. Follow the driver for status and evidence.

## Resume notes

None yet.
