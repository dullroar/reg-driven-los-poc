---
id: 09a-mortgage-policy
status: blocked
depends_on: [07c-originator, 07f-setting-binding]
touches:
  - src/los/rules/ar05_hpml.py
  - src/los/rules/ar22_ability_to_repay.py
  - src/los/rules/atr_evidence_scope.py
  - src/los/calc/**
  - src/los/services/atr.py
  - src/los/services/pricing.py
  - tests/rules/test_mortgage_policy_rdd.py
  - docs/rdd-mortgage-policy.csv
lane: none
gate: python3 scripts/dev.py test tests/rules/test_mortgage_policy_rdd.py tests/rules/test_ar05.py tests/rules/test_ar22.py
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Read dated HPML and repayment settings

Read the local agent contract, the original [09-consumer-values step](09-consumer-values.md)
and its linked decisions, baseline inventory, reader census and regime
examples. Apply its original Work and Acceptance for the paths assigned
here. It retains the original combined gate and evidence consolidation.

Own HPML and ATR/QM settings and pricing calculations under D09, D10 and D17. Preserve APOR product, unit, source and date evidence and actual closing principal. No inherited small-creditor exemption or locally invented annual amount.

Reproduce the protected cases and reach each new check through the
normal rule or service. Use the checked reader, demonstrate real dated
selection and a changed-value effect, and retain source and applicability
holds. Record affected setting key, selected row, native reader and test,
with the unresolved scope, in `docs/rdd-mortgage-policy.csv`. Have the lead review any
additional writer or current release gap. Do not change protected
assertions or approve a missing setting.

## Resume notes

The isolated worker checkpoint is `f5ad337` on
`step/rdd-origination/09a-mortgage-policy`. Its exact host rule
gate passed 83 tests. The dated 2026 HPML boundary and historical
OI-02 result are preserved. Synthetic repins prove changed threshold
and the current evidence hold while actual source windows stay distinct.

An active LOS projection cannot select the needed ATR annual-tier
settings or 2027 asset row. There is no applicable 2027 HPML spread
source. A positive D09 exception needs an actual dated independent
review and scoped document evidence plus an authorized writer.
D17 also needs independent reconciliation inputs and the supporting act.

Preserve the exact gate and checkpoint. Resume the missing input,
authority and positive active results before family acceptance.
