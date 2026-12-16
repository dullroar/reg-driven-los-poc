---
id: 09a-mortgage-policy
status: done
depends_on: [07c-originator, 07f-setting-binding, 07q-continuity-guidance]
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
claimed_by: reconcile no-worker
claimed_at: "2026-12-15T17:38:30Z"
evidence: gate passed 2026-12-15 (driver-verified)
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

## Resolution directives (2026-12-15)

Unblocked by [07p-continuity-overlay](07p-continuity-overlay.md) and [regulatory-decisions.md](../reference/regulatory-decisions.md) Sections 1, 2, 3, and 4.4:

- Read `hpml.rate_spread_thresholds`, `hpml.resale_appraisal_conditions`, `atr.repayment.income_assets_evidence`, `atr.qm.portfolio.maximum_term_months` (`360`), `atr.qm.small_creditor.transfer_count` (`2000`), and `atr.qm.small_creditor.higher_priced_spread` (`3.5%`) through `src/los/suite_data.py` with the continuity overlay (`ongoing`).
- Read cross-consumer 2027 published `atr.qm.annual_amounts` (`91 FR 80837`: `$143,215 / $85,929 / $28,643 / $17,902`), `atr.qm.points_fees_tiers` (`$4,296 / $1,432`), `atr.qm.rate_spread_tiers`, `hpml.appraisal.small_loan_exemption` (`$35,500`), `hpml.fhfa.national_one_unit` (`$855,400`), and `atr.qm.small_creditor.asset_threshold` (`$2,785,000,000` for pre-`2027-04-01` apps per Comment 35(b)(2)(iii)-1.iii.E; `$2,885,000,000` BLS CPI-W +3.6% extrapolation for general 2027) from the continuity overlay.
- Apply `policy.native.hpml_small_creditor_escrow_exempt = false` (`2027-01-01..ongoing`, preserving 2026 historical OI-02 fixtures), D17 ongoing reconciliation tolerances (`0.05` pp DTI, `$0.50` residual), and the explicitly labeled Section 2 synthetic APOR schedule for March 2027 demo fixtures (retaining holds for missing/unverified APOR inputs).
- Reconcile from checkpoint `f5ad337` or current branch, run the exact gate, and mark this step done when green.

## Verification · 2026-12-15

The exact rule gate passed 90 tests at `b2d3f17a`. The four unchanged
AT-08 and AT-09 cases and 17 unchanged appraisal, pricing, repayment and
headless API cases passed at the same code revision. The last change moved
the existing annual reader annotation to the line that the checker reads.

The verified 2027 general QM tiers do not determine native portfolio QM.
Synthetic APOR is explicit fixture input. D17 worksheet comparison uses
both dated tolerances and retains a separate signed ability finding.
Tradeline reconciliation and independent second-review proof remain open.
Step 10 owns the shared actual-consummation HPML small-loan reader.
