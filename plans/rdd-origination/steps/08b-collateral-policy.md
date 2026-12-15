---
id: 08b-collateral-policy
status: done
depends_on: [07c-originator, 07i-flood-order, 07q-continuity-guidance]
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
  - src/los/suite_data.py
  - src/los/workflow/gates/g05_g07.py
  - tests/rules/test_collateral_policy_rdd.py
  - tests/test_rdd_setting_reader.py
  - docs/rdd-continuity-decisions.json
  - docs/rdd-collateral-policy.csv
lane: none
gate: python3 scripts/dev.py test tests/rules/test_collateral_policy_rdd.py tests/rules/test_ar13.py tests/rules/test_ar13_income_capacity.py tests/rules/test_ar16.py tests/rules/test_ar19.py tests/rules/test_a04_flood_escrow_projection.py
requirements: [R1]
claimed_by: reconcile no-worker
claimed_at: "2026-12-15T17:22:11Z"
evidence: gate passed 2026-12-15 (driver-verified)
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

Preserve the standalone G-05 and G-06 coverage checks before D12 adoption. For active D12 cases, carry the recorded building category into the shared contents check when it needs to confirm the NFIP cap. The workflow gate must still reject missing, changed or inconsistent required evidence. Rerun `tests/workflow/test_s09_flood_coverage.py` with its existing assertions.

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

## Resolution directives (2026-12-15)

Unblocked by [07p-continuity-overlay](07p-continuity-overlay.md) and [regulatory-decisions.md](../reference/regulatory-decisions.md) Sections 1, 3, and 4.3:

- **Resolves the March 1, 2027 `test_known_siblings_open_during_separate_origination_hold` failure:** Through `src/los/suite_data.py` + continuity overlay, `12 CFR § 614.4930` (`fzd.*`) is continuously in force (`ongoing`) on March 1, 2027, so the protected March 1 fixture evaluates `designated_loan` cleanly without modifying the protected assertion, independently of D12's fresh-determination institutional policy effective `2027-03-03`.
- Read `cev.fca.*` (`12 CFR § 614.4260`: `$250k`/`$1M`), `hvcre.*` (`12 CFR §§ 628.2, 628.32(j)`: `2025-01-01` rule date, `2026-01-01` FCA enforcement extension per Oct 16, 2024 Info Memo, `150%` risk weight), `fzd.*` (`$5k`/1-yr small-loan, NFIP maxima, `$1B` small-lender cutoff, 10-day Interagency Flood Q&A notice benchmark), and `policy.native.flood_escrow_lender_profile` (`$2.45B >= $1B`, escrow required) through the continuity overlay.
- Apply D08 synthetic demo board adoption `BRD-2026-CEV-01` (`2026-01-01..ongoing`), Interagency Flood Q&A Multiple Buildings allocation with exact cent reconciliation, and D11/D12/D25 rules without blocking for a new Foundation release.
- Reconcile from checkpoint `493ce80e1a9631765edf6764b9643ab5d513b7bb` or current branch, run the exact gate plus the protected flood HTTP test (`test_known_siblings_open_during_separate_origination_hold`), and mark this step done when green.

### Separate CEV inputs

Admit `cev.fca.income_capacity_threshold` locally from the exact pinned source and the existing continuity record. Use it for the separate § 614.4265(c) test. Keep the transaction-value appraisal threshold and the income-capacity threshold as separate inputs, even when the values agree.

Add the dated `BRD-2026-CEV-01` synthetic board adoption to the local catalog and attach its provenance when evaluating the demonstration policy. Keep any distinct bank approval and evaluator acts subject to recorded evidence. The catalog amendment leaves the Foundation files unchanged.

### Verified collateral checkpoint

Terra completed the implementation at `9ebf3b00`. The exact rule gate passed
257 tests. The unchanged cross-building workflow suite
`tests/workflow/test_s09_flood_coverage.py` passed 58 tests. A host run of
`tests/api/test_rdd_flood_order.py`, `tests/api/test_headless_scenario.py`,
`tests/api/test_valuations.py`, and `tests/api/test_a12_valuation_completion.py`
passed 20 tests, including the protected March 1 case.

When current request and building evidence proves a pre-adoption flood
determination, later review uses that act date. A later replacement or
unproved completion retains the review hold. The D08 board record is
synthetic governance evidence. Separate evaluator and bank approvals still
require their own evidence. D25 uses the FCA implementation date for
new originations and retains the review boundary for material changes to
an existing exposure. [10-controls](10-controls.md) owns the shared D11
notice readers.
