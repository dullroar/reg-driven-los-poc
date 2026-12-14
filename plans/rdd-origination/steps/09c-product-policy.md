---
id: 09c-product-policy
status: pending
depends_on: [07c-originator, 07j-policy-adoption]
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
claimed_by: ""
claimed_at: ""
evidence: ""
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

AR-20 selects the lender-volume row only with a dated event in the
document-backed staff attestation. Independent event verification
remains open. The installed row is Compliance-only. The volume-only path
therefore holds, while separate documented federal connections remain
visible. A lender limb does not prove the full current coverage scope.
AR-21 selects the 2026-12-07 order row and the dated D24 controls.
The 2027 legal source is absent. The fictional method is not a safe
harbor, and an active D24 does not rely on a staff-only method.

The focused gate passed locally. Synthetic checked repins demonstrate
the strict 30/31-day and volume boundaries and changed values. These
fixtures are not legal sources. The existing fee guard and two MLA
operation callers still use legacy helper interfaces without a checked
release context. Step 10 must own those shared-path changes. The MLA
annual and check-timing modules are pure test oracles with no current
production caller. The positive current legal and policy integration
and all original family acceptance remain open.

The compatibility checkpoint preserves the native dwelling outcome and
fictional status details. The shared gate keeps unavailable legal source
or policy in review. The unchanged MLA API suite passed ten cases on
the host. Two historical headless booking cases still stop at the MLA
review gate. They need the authenticated policy adoption reader and a
proved application inception date. They are not marked passed here.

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

Resume only the historical compatibility correction against 07j.
Retain this checkpoint and original combined acceptance. Use
applicable source and verified acts before claiming the complete
coverage outcomes.

The historical operational bridge now uses the authenticated D24
schedule with the recorded application and request inception and the
exact request's current material facts. A later sibling does not change
that scope. A new request, later material change or unavailable binding
stays in review. The native record keeps its unavailable legal-source
status. The exact host and headless replay remain for the lead.
