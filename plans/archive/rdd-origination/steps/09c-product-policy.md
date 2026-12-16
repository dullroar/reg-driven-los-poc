---
id: 09c-product-policy
status: done
depends_on: [07c-originator, 07j-policy-adoption, 07p-continuity-overlay]
touches:
  - src/los/workflow/gates/mla_coverage_draft.py
  - src/los/rules/ar20_respa_coverage.py
  - src/los/rules/ar21_mla_coverage.py
  - src/los/rules/mla_annual_threshold_draft.py
  - src/los/rules/mla_asset_purchase_draft.py
  - src/los/rules/mla_check_timing_draft.py
  - src/los/rules/mla_order_period.py
  - src/los/rules/mla_personal_scope.py
  - src/los/rules/mla_terms_draft.py
  - src/los/rules/respa_lender.py
  - src/los/rules/respa_property.py
  - src/los/rules/respa_transaction.py
  - tests/rules/test_product_policy_rdd.py
  - docs/rdd-product-policy.csv
lane: none
gate: python3 scripts/dev.py test tests/rules/test_product_policy_rdd.py tests/rules/test_ar20.py tests/rules/test_mla_order_period.py tests/rules/test_mla_annual_threshold_draft.py tests/rules/test_mla_check_timing_draft.py
requirements: [R1]
claimed_by: reconcile no-worker
claimed_at: "2026-12-15T17:56:09Z"
evidence: gate passed 2026-12-15 (driver-verified)
---

# Read dated RESPA and military-credit settings

Read the local agent contract, the original [09-consumer-values step](09-consumer-values.md)
and its linked decisions, baseline inventory, reader census and regime
examples. Apply its original Work and Acceptance for the paths assigned
here. It retains the original combined gate and evidence consolidation.

Own RESPA and MLA rules and read-only helper values. Verify actual callers, avoid legacy literal fallbacks, preserve true scope and unsupported exemptions and term evidence, and distinguish test-only tables from active routes.

Reproduce the protected cases and reach each new check through the
normal rule or service. Use the checked reader, demonstrate real dated
selection and a changed-value effect, and retain source and applicability
holds. Record affected setting key, selected row, native reader and test,
with the unresolved scope, in `docs/rdd-product-policy.csv`. Have the lead review any
additional writer or current release gap. Do not change protected
assertions or approve a missing setting.

## Resume notes

The clean worker checkpoint is `a7515fa` on
`step/rdd-origination/09c-product-policy`. It proves dated
components, including the recorded MLA order/status boundary
and checked synthetic RESPA lender-volume mutations.

The current LOS projection excludes the authentic lender volume
and the applicable MLA compliance-date row. The legal dates do
not overlap with the known MLA status/limit row. The current checks
retain overall uncertainty rather than rely on old numeric defaults.
The fee guard, MLA spouse and coverage operation callers, and
MAPR and loan-term proof still need the shared workflow or source
changes listed in the reader fragment.

The retained compatibility checkpoint is `5c4753d89eb4491085dc3788170765f05d72e194`.
The exact focused gate passed 28 tests. The unchanged MLA API and
headless suites passed 11 cases and failed two booking cases, both at
the existing AR-20 assertion following the lender and property acts.
Both had already passed G-03. The cases originate on March 1, 2027.
An attested direct FCA lender connection is visible, but the matched
release lacks an admitted general RESPA coverage row for that date.
The RESPA source snapshots are December 7, 2026. The D24 adoption
applies to MLA. Preserve the AR-20 hold and the protected assertions.

## Resolution directives (2026-12-15)

Unblocked by [07p-continuity-overlay](07p-continuity-overlay.md) and [regulatory-decisions.md](../reference/regulatory-decisions.md) Sections 1 and 4.6:

- **Resolves the March 1, 2027 AR-20 booking failures:** Through `src/los/suite_data.py` + continuity overlay, `12 CFR Part 1024` (`respa.lender.annual_volume`, `respa.initial_escrow_statement.timing`, `respa.temporary_and_vacant.coverage`, FCS direct-lender federal connection) is continuously in force (`ongoing`) on March 1 and March 3, 2027, so the protected AR-20 booking assertions pass without loosening any assertion.
- **Resolves the MLA disjoint-date deadlock:** `mla.active_duty.order_period`, `mla.consumer_credit.installments`, `mla.compliance_dates`, `mla.mapr.maximum` (`36%`), and `mla.safe_harbor.*` (`32 CFR §§ 232.3, 232.4, 232.5, 232.13`) all apply continuously from `2016-10-03` (`ongoing`) and are exposed to BOTH LOS and Compliance.
- Note any remaining shared-workflow callers for `10-controls` without blocking this policy step. Reconcile from checkpoint `5c4753d89eb4491085dc3788170765f05d72e194` or current branch, run the exact gate plus the unchanged MLA API and headless replays, and mark this step done when green.

## Verification · 2026-12-15

At `ce96e2c0` the exact gate passed 34 tests. The unchanged offline
RESPA, MLA and headless API replay passed 43 tests. Both March 1 booking
cases accept the recorded direct FCA lender connection. The volume path
still requires the checked row for the attested event date.

MLA uses an actual recorded loan date when available. The pre-closing
date remains provisional. The typed timing oracle retains review for
unverified status. Step 10 owns the shared fee guard, escrow timing,
MAPR calculation and trusted status-source operation work.
