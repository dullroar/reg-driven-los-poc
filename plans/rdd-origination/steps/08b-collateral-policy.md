---
id: 08b-collateral-policy
status: pending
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

CEV appraisal, flood maxima and HVCRE definition use checked LOS settings on the selected dates. Matched, unbound and broken bindings remain distinct. Selected rows and bundle IDs are included in successful outcomes. The synthetic bound-release tests mutate each of the three families. A known flood notice remains visible while same-request origination proof remains held. Legacy standalone rule fixtures keep their previous behavior.

The local gate passed 248 tests before formatting. This checkpoint does not complete the original family acceptance: the sealed flood asset cutoff and lender profile are unavailable; the request-scoped flood origination evidence has no catalog or authorized writer; the closing gate needs the recorded building category to check contents; and HVCRE legal and risk-weight records do not cover later dates. D08 policy adoption and D11 notice timing, form and servicer readers remain open for the assigned integration writer. The covered CEV, NFIP and HVCRE rows are bounded snapshots, not authority for later dates. Do not treat the held fragment as conversion or approve any unsupported exception. The lead must rerun the exact host gate and the unchanged valuation revision HTTP regression.

The current worker checkpoint is `c3a16eb` on
`step/rdd-origination/08b-collateral-policy`. It retains the
protected historical behavior and proves dated current CEV, NFIP
and HVCRE choices with verified release mutation tests.

The verified release lacks the needed flood asset cutoff and known
lender profile. Later CEV/HVCRE dates have no matching authoritative
rows. Current flood can preserve the independent coverage outcome
while holding missing same-request origination proof. The authorized
writer, scope evidence and explicit building category at G-05 still
need integration, as do D08 adoption and D11 shared notice readers.

Resume only the 07i integration through the verified read path.
Keep actual source dates, the unsupported asset cutoff, building
category and the original family acceptance in scope for later review.
Preserve the exact original gate and this isolated checkpoint.
Keep these unproved decisions under review in the family acceptance.

07i integration reads the current scoped order through its existing verifier. The
read checks request, building, duty epoch, form and source fact versions and
writes no evidence. The rule reports a recorded order separately from the dated
coverage-law hold. A synthetic bound release exercises the combined positive
path; it does not establish a real 2027 legal row. Independent sibling duty
checks retain fact-version and exact occurrence validation. The 07i HTTP test
covers current, sibling, stale form and no-write reads.

The protected `test_known_siblings_open_during_separate_origination_hold` still
expects a positive AR-16 outcome for a matched release on 2027-03-01. The
D12 policy starts 2027-03-03 and the coverage row does not cover that fixture
date, so the new bound rule returns review. The assertion is unchanged and
this compatibility conflict remains unresolved; the HTTP host diagnostic was
two passed, one failed before the sibling regression additions. The original
08b rule gate passed 248 locally. A host rerun and resolution are required.
The flood asset cutoff and lender profile, G-05 building category, later
CEV/HVCRE sources, D08 adoption and D11 shared notice readers remain open.

The new sibling regression uses a labelled synthetic designated-property
assessment and synthetic verifier response, tied to the real seeded request,
building, form and their current fact versions. It isolates the changed
sibling gate; it does not establish the unavailable legal classification.
The separate HTTP test exercises the real recorded order verifier.
