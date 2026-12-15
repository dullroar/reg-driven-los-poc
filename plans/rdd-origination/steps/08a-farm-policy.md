---
id: 08a-farm-policy
status: done
depends_on: [07c-originator, 07f-setting-binding, 07q-continuity-guidance]
touches:
  - src/los/rules/ar10_eligibility_class.py
  - src/los/rules/ar11_scope_of_financing.py
  - src/los/rules/ar12_territory.py
  - src/los/rules/ar14_ybs.py
  - src/los/rules/ar15_lending_limit.py
  - src/los/services/relationships.py
  - src/los/services/guarantees.py
  - src/los/reports/ybs.py
  - src/los/risk_rating.py
  - src/los/suite_data.py
  - tests/rules/test_farm_policy_rdd.py
  - tests/test_rdd_setting_reader.py
  - docs/rdd-farm-policy.csv
lane: none
gate: python3 scripts/dev.py test tests/rules/test_farm_policy_rdd.py tests/rules/test_ar10.py tests/rules/test_ar11.py tests/rules/test_ar12.py tests/rules/test_ar14.py tests/rules/test_ar15.py
requirements: [R1]
claimed_by: reconcile no-worker
claimed_at: "2026-12-15T17:00:43Z"
evidence: gate passed 2026-12-15 (driver-verified)
---

# Read dated Farm Credit, eligibility and YBS choices

Read the local agent contract, the original [08-farm-values step](08-farm-values.md)
and its linked decisions, baseline inventory, reader census and regime
examples. Apply its original Work and Acceptance for the paths assigned
here. It retains the original combined gate and evidence consolidation.

Own ELIG, TERR, LLIM and YBS settings and the narrow supported D05–D07 and D15–D16 native reader behavior. Use dated portfolio and income evidence and preserve historical classifications and the distinction between legal and lender routes.

Reproduce the protected cases and reach each new check through the
normal rule or service. Use the checked reader, demonstrate real dated
selection and a changed-value effect, and retain source and applicability
holds. Record affected setting key, selected row, native reader and test,
with the unresolved scope, in `docs/rdd-farm-policy.csv`. Have the lead review any
additional writer or current release gap. Do not change protected
assertions or approve a missing setting.

## Resume notes

The clean worker checkpoint is `94848d4` on
`step/rdd-origination/08a-farm-policy`. The local dated rule
checks and mutation evidence are retained in the scoped reader
fragment, along with the protected historical behavior.

The approved charter and farm-credit authorities have narrow
2026 source windows. There is no matching 2027 legal lending-limit
row for the March base. Existing model and shared gates do not
prove D05 no-peer search, D15 separate aggregate and second review,
signed normal-year or complete entity ownership, and independent
portfolio evidence. Candidate observations stay separate from final
eligibility and booked flags.

Recorded D15 worksheet and independent screen review are available through
`los.operations.d15`; they are separate from the standalone AR-11 classification.
Part-time separate credit approval remains a workflow boundary. D05 no-peer
signoff remains a separate territory workflow boundary. AR-15's dated threshold
and native result do not prove complete independently reconciled portfolio data.
YBS income and experience flags retain separate normal-year and start-date review.

Independent host replay reported 10 passes across `tests/api/test_headless_scenario.py`,
`tests/api/test_elig_transfer.py`, `tests/api/test_b03_organization.py`, and
`tests/api/test_d15_operations.py` (unchanged modules).

## Resolution directives (2026-12-15)

Unblocked by [07p-continuity-overlay](07p-continuity-overlay.md) and [regulatory-decisions.md](../reference/regulatory-decisions.md) Sections 1, 3, and 4.2:

- Read `llim.borrower.maximum_fraction` (`15%`, `12 CFR § 614.4353`), `llim.exposure_and_base`, `llim.related_borrower.attribution`, `elig.*` (`12 CFR §§ 613.3005–613.3030`), `terr.chartered_territory.conditions` (`12 CFR § 614.4070`), and `ybs.fca.small_income_guidance` (`FCA BL-040 Revised`) through `src/los/suite_data.py` with the continuity overlay (`ongoing`).
- Use the resolved `policy.native.chartered_territory` (`2025-01-01..ongoing`) and `policy.native.lending_limit_base` (`$200,000,000`, `2026-01-01..2027-07-01`, with out-of-window negative test retained for `>= 2027-07-01`).
- Apply `12 CFR § 614.4150` as standing FCA underwriting authority (`ongoing`, abundance-of-caution denied unless documented and independently approved per D16). Verify D05 no-peer search sign-off (`no_peer_search_signed_by`), D15 dual-metric (`>50%` request AND `>50%` aggregate + second approval for part-time operations), and D06/D07 YBS evidence with structured review holds when case facts are omitted — do NOT block waiting for a new Foundation release.
- Reconcile from checkpoint `94848d4` or current branch, run the exact gate, and mark this step done when green.

### Reader and compatibility evidence

The pinned release omits `value` on some `unknown` rows. Accept that representation when checking for a local overlay fallback. Reject an unknown row with a non-null value. Prove this with the March charter, flood escrow profile and HPML exemption settings. Preserve the original binding, dates and digest checks.

Retain the native classification and workflow outcomes for the demonstrated facts. Keep the D15 worksheet and its independent review in the existing D15 operations. Keep evidence gaps for the separate review visible in the native results. Run the unchanged AT-10 through AT-13, G-01 through G-04, and headless booking tests in addition to this step's gate.
