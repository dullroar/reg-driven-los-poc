---
id: 08b-collateral-policy
status: blocked
depends_on: [07c-originator, 07i-flood-order]
touches:
  - src/los/rules/base.py
  - src/los/rules/sources.py
  - src/los/services/flood_completion.py
  - src/los/deadlines/flood_duties.py
  - tests/api/test_rdd_flood_order.py
  - src/los/rules/ar13_collateral_evaluation_type.py
  - src/los/rules/ar13_income_capacity.py
  - src/los/rules/ar16_flood.py
  - src/los/rules/ar19_hvcre.py
  - src/los/rules/flood_escrow.py
  - src/los/rules/flood_escrow_projection.py
  - src/los/flood_facts.py
  - src/los/services/valuation.py
  - tests/rules/test_collateral_policy_rdd.py
  - docs/rdd-collateral-policy.csv
lane: none
gate: python3 scripts/dev.py test tests/rules/test_collateral_policy_rdd.py tests/rules/test_ar13.py tests/rules/test_ar13_income_capacity.py tests/rules/test_ar16.py tests/rules/test_ar19.py tests/rules/test_a04_flood_escrow_projection.py
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Read dated valuation, flood and HVCRE choices

Read the local agent contract, the original [08-farm-values step](08-farm-values.md)
and its linked decisions, baseline inventory, reader census and regime
examples. Apply its original Work and Acceptance for the paths assigned
here. It retains the original combined gate and evidence consolidation.

Own CEV, FZD and HVCRE native readers. Exercise D08, D11, D12 and D25 with verified dates and property evidence. Preserve immutable valuation revisions, separate flood duties, and counsel holds. Do not invent missing flood asset or HVCRE settings.

Reproduce the protected cases and reach each new check through the
normal rule or service. Use the checked reader, demonstrate real dated
selection and a changed-value effect, and retain source and applicability
holds. Record affected setting key, selected row, native reader and test,
with the unresolved scope, in `docs/rdd-collateral-policy.csv`. Have the lead review any
additional writer or current release gap. Do not change protected
assertions or approve a missing setting.

## Resume notes

The retained checkpoint is `493ce80e1a9631765edf6764b9643ab5d513b7bb` on
`step/rdd-origination/08b-collateral-policy`. The exact rule gate passed
248 tests on the host. Eight valuation and revision HTTP tests passed.
The flood HTTP suite passed three tests and
failed the unchanged `test_known_siblings_open_during_separate_origination_hold`.
Its matched March 1, 2027 fixture expects `designated_loan`. D12 starts
March 3 and the verified legal coverage row does not cover March 1.
The candidate retains the source hold. Preserve the protected assertion.

The candidate reads the recorded 07i order by request, building, duty
epoch, form and source versions. A successful HTTP order remains visible
alongside a separate legal-source hold. A labeled synthetic test covers
the sibling support and stale fact versions. The flood asset cutoff and
lender profile, G-05 building category, later CEV and HVCRE sources,
D08 adoption and D11 shared notice readers still need verification.

Resume with admissible sources and the remaining native evidence.
Rerun the original focused gate and the protected HTTP test before
the original family acceptance.
