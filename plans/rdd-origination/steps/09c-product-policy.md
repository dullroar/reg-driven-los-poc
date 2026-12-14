---
id: 09c-product-policy
status: pending
depends_on: [07c-originator, 07f-setting-binding]
touches:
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

None yet.
