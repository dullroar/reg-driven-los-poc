---
id: 09a-mortgage-policy
status: pending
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

The active matched-release HPML spread uses the dated source row.
The 2026-10-07 boundary and the historical OI-02 Y row pass. A
synthetic repin changes the spread decision. Its added 2027 row is test
data, not an authority. The current D09 branch holds a claimed small
creditor exception because no scoped and independently reviewed
exception evidence is available. Other exemption paths stay separate.

The matched QM path no longer reads native fee and asset defaults.
The installed release does not admit its annual fee amounts or tier
table to LOS and has no current 2027 asset row. The current 2026
source snapshots do not form a complete QM legal window. D17 lacks
the independent reconciliation evidence and writer needed for its
policy tests. A separate change must add a scoped exception review
record, authenticated independent reviewer, dated document and
operation before a positive D09 claim can be proved. The original
acceptance remains open; preserve the gate and historical fixtures.
