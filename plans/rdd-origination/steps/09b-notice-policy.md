---
id: 09b-notice-policy
status: pending
depends_on: [07c-originator, 07f-setting-binding]
touches:
  - src/los/rules/ar01_primary_purpose.py
  - src/los/rules/ar02_dwelling_flags.py
  - src/los/rules/ar03_reg_z_coverage.py
  - src/los/rules/ar04_trid_coverage.py
  - src/los/rules/ar06_reg_b_notice_regime.py
  - src/los/rules/ar07_reg_b_appraisal_and_monitoring.py
  - src/los/rules/ar08_hmda.py
  - src/los/rules/ar09_fca_eir_disclosure.py
  - src/los/services/disclosures.py
  - src/los/monitoring.py
  - src/los/rules/ar17_fcra_adverse_action.py
  - src/los/rules/ar18_risk_based_pricing.py
  - tests/rules/test_notice_policy_rdd.py
  - docs/rdd-notice-policy.csv
lane: none
gate: python3 scripts/dev.py test tests/rules/test_notice_policy_rdd.py tests/rules/test_ar04.py tests/rules/test_ar06.py tests/rules/test_ar07.py tests/rules/test_ar08.py tests/rules/test_ar17.py tests/rules/test_ar18.py
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Read dated coverage and notice settings

Read the local agent contract, the original [09-consumer-values step](09-consumer-values.md)
and its linked decisions, baseline inventory, reader census and regime
examples. Apply its original Work and Acceptance for the paths assigned
here. It retains the original combined gate and evidence consolidation.

Own AR-01 through AR-04, AR-06 through AR-09, FCRA rules, native disclosure service and monitoring. Preserve scope isolation, distinct requested and decision amount, per-person proof, protected responses and existing originator evidence. Separate changed shared-workflow writer needs for 10.

Reproduce the protected cases and reach each new check through the
normal rule or service. Use the checked reader, demonstrate real dated
selection and a changed-value effect, and retain source and applicability
holds. Record affected setting key, selected row, native reader and test,
with the unresolved scope, in `docs/rdd-notice-policy.csv`. Have the lead review any
additional writer or current release gap. Do not change protected
assertions or approve a missing setting.

## Resume notes

The Reg B regime uses matched dated source rows for the completed-application and counteroffer periods and the business revenue threshold. The separate adverse-action period and all selected row, bundle, selector, unit and window provenance remain visible. Without an applicable legal row the rule holds its clock while retaining the independent written-reasons floor. A bound 2026 source and synthetic changed releases are tested. The 2027 D03 policy rows are shown separately and do not establish the unavailable 2027 legal clock.

AR-18 keeps existing per-consumer notice routes available as proposals and exposes policy selection, unproved delivery and missing legal timing. Its existing outcome is also an operational route enum, so later consumers must not treat that enum alone as proof of a legal exception. Existing monitoring role protections and per-applicant refusal are tested without placing responses in the result. The original acceptance remains open for D03 decision and deadline writers, D04 queued cancellation and separate receipt/effect, and D23 written inquiry source and lawful marital inquiry evidence. D18 FCRA legal timing and VMI dwelling rows are Compliance-only snapshots; no 2027 LOS legal source is claimed. Step 10 owns the shared workflow, consent and calendar writers. The local exact gate passed 198 tests; the lead must run the exact host gate and both protected HTTP score notice and score-basis suites before promotion.
