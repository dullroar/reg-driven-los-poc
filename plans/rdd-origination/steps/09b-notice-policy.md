---
id: 09b-notice-policy
status: done
depends_on: [07c-originator, 07f-setting-binding, 07p-continuity-overlay]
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
  - src/los/services/credit_bureau.py
  - src/los/notices/render.py
  - src/los/reports/hmda_transmittal.py
  - src/los/suite_data.py
  - src/los/monitoring.py
  - src/los/rules/ar17_fcra_adverse_action.py
  - src/los/rules/ar18_risk_based_pricing.py
  - tests/rules/test_notice_policy_rdd.py
  - docs/rdd-notice-policy.csv
lane: none
gate: python3 scripts/dev.py test tests/rules/test_notice_policy_rdd.py tests/rules/test_ar04.py tests/rules/test_ar06.py tests/rules/test_ar07.py tests/rules/test_ar08.py tests/rules/test_ar17.py tests/rules/test_ar18.py
requirements: [R1]
claimed_by: reconcile no-worker
claimed_at: "2026-12-15T17:48:20Z"
evidence: gate passed 2026-12-15 (driver-verified)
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

The isolated worker checkpoint is `2efce3b` on
`step/rdd-origination/09b-notice-policy`. It checks supported
dated Regulation B rows, D03 policy, historical callers and
per-consumer proposed score notices. It preserves review for
unproved actual delivery and legal timing.

## Resolution directives (2026-12-15)

Unblocked by [07p-continuity-overlay](07p-continuity-overlay.md) and [regulatory-decisions.md](../reference/regulatory-decisions.md) Sections 1, 3, and 4.5:

- Read `ecoa.*` (`12 CFR §§ 1002.9, 1002.14`), `vmi.dwelling.maximum_units` (`12 CFR § 1002.13`), `fcra.*` (`15 U.S.C. §§ 1681b, 1681m`, `12 CFR §§ 1022.70–1022.75`), `trid.*` (`12 CFR §§ 1026.19, 1026.2(a)(6)`), and `hmda.*` (`12 CFR Part 1003`) through `src/los/suite_data.py` with the continuity overlay (`ongoing`).
- Apply the harmonized Regulation B business-day calendar per Section 4.5 (`authority_class: regulatory_alignment_policy`, aligned with `12 CFR § 1026.2(a)(6)` / `§ 1024.2`): creditor-open business days (D19 / OI-04) for `§ 1002.14(a)(2)` valuation notice after application, and specific business days (excluding Sundays and federal holidays) for `§ 1002.14(a)(1)` pre-consummation valuation delivery/waiver.
- Apply `policy.native.ecoa_agency_name_address` (official FCA McLean address) and `policy.native.credit_bureau_*` / `hmda_*` demo-profile settings (`demo_identity: true`). Note any remaining shared-workflow writer changes for `10-controls` without blocking this policy step.
- Use the notice renderer, simulated bureau report and HMDA transmittal profile for the three identity paths. Omit or hold unavailable identity values according to the existing caller contract. Admit only exact pinned source keys that these rules use in scope. Keep the source-only depository asset estimate outside the nondepository LOS scope.
- Reconcile from checkpoint `2efce3b` or current branch, run the exact gate, and mark this step done when green.

## Verification · 2026-12-15

At `0978ea0a` the exact rule gate passed 205 tests. The direct notice,
bureau and transmittal checks passed 26 tests. The unchanged API replay
passed 52 cases for TRID, score notices, monitoring, HMDA and booking.

The rule records separate Regulation B calendar classes. Step 10 owns
their use in shared deadlines and the TRID loan estimate clock. The HMDA
transmittal omits synthetic and unknown identity values. The notice
fragment records unproved delivery and actual filing separately.
