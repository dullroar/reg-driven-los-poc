---
id: 10c-farm-rule-readers
status: done
depends_on: [08-farm-values]
touches:
  - scripts/check_rdd_coverage.py
  - src/los/rdd_reader_deltas.json
  - src/los/rules/ar11_scope_of_financing.py
  - src/los/rules/ar12_territory.py
  - src/los/rules/ar14_ybs.py
  - src/los/rules/ar15_lending_limit.py
  - src/los/rules/base.py
  - src/los/rules/sources.py
  - src/los/review/llim.py
  - src/los/review/ybs_owners.py
  - src/los/services/ybs_owners.py
  - tests/controls/test_ic7_local_release.py
  - tests/rules/test_rdd_farm_rule_readers.py
lane: none
gate: python3 scripts/check_rule_reads.py && python3 scripts/dev.py test tests/rules/test_rdd_farm_rule_readers.py tests/rules/test_farm_policy_rdd.py tests/rules/test_ar10.py tests/rules/test_ar11.py tests/rules/test_ar12.py tests/rules/test_ar14.py tests/rules/test_ar15.py
requirements: [R1]
claimed_by: Terra, verified by Sol
claimed_at: "2026-12-16T00:08:25Z"
evidence: Verified ce78d0a8. Exact gate passed 239 tests. Lint and 4 IC-7/YBS tests passed. Paired BRR timing passed at Compliance 54bd4faa. Ralph full check passed. All prior test IDs retained and 17 added.
---

# Bind remaining Farm Credit, eligibility, territory, YBS and lending-limit readers

## Inputs and boundaries

Read [shared decisions](../reference/contract.md), [lender decisions](../reference/lender-decisions.md), [regulatory-decisions.md](../reference/regulatory-decisions.md) (especially Sections 1, 3, 4.1–4.2, and 5), and [08-farm-values](08-farm-values.md). Preserve every existing test assertion, historical replay, and legacy-binding fallback. Update the exact reader receipt for the groups this step changes, keep them held, and update only the receipt hash in `scripts/check_rdd_coverage.py`. Keep the mapping ledger for [10-controls](10-controls.md).

## Work

Resolve the 37 held farm-domain keys (77 held setting and decision rows)
assigned to this step. Verify the LOS boundary for BRR. For the other keys,
complete the dated readers and source tests in `tests/rules/test_rdd_farm_rule_readers.py`.

1. **BRR (`src/los/rules/fca_rights_scope.py`):**
   - Keep the origination scope. Prove that missing secondary-market designation and sale facts do not exclude an otherwise covered producer request. Preserve the separate rural-home exclusion. Record `brr.secondary_market.designation_period` as a verified boundary at the controls join. Use the independent Compliance evaluator for the synthetic proof at 179 and 180 elapsed days and for actual sale.
2. **ELIG & Rural Home Cap (`src/los/rules/ar10_eligibility_class.py`, `src/los/rules/ar11_scope_of_financing.py`):**
   - Complete checked dated reader proofs (active, mutated value, missing/out-of-window hold, preserving legal scope caveats) for `elig.farm_related_service.income_share`, `elig.processing_marketing.direct_extension`, `elig.processing_marketing.ownership`, `elig.rural_area.population`, `elig.rural_home.direct_lender_portfolio_cap`, `policy.native.outstanding_loans_prior_fye`, and `policy.native.rural_home_loans_outstanding`.
   - Use the existing AR-10 readers for the four eligibility checks. Prove the dated selection and holds through the rule evaluator.
   - Bind D15 scope/evidence policy checks in `ar11_scope_of_financing.py` for `lender.d15.coverage_separation`, `lender.d15.measure_evidence`, `lender.d15.other_needs_cap`, and `lender.d15.repayment_source_verification` (noting that `lender.d15.part_time_approval` remains owned by `10-controls` in `src/los/workflow/gates/g01_g04.py`). Require explicit review holds when measure, repayment-source, or cap evidence is missing or policy is unavailable; never reuse this screen as Reg Z or HMDA coverage.
3. **TERR (`src/los/rules/ar12_territory.py`):**
   - Bind and test `lender.d05.dated_charter`, `lender.d05.each_peer_notice_concurrence`, `lender.d05.peer_search_scope`, `lender.d05.policy_authorization`, and `lender.d05.silence_is_not_concurrence` at the evaluation date. Require dated charter evidence, peer notice or affirmative written concurrence (never treating silence as concurrence), peer search scope, and board policy authorization; hold when evidence or active policy is missing while keeping pre-adoption and legacy fixtures intact.
4. **YBS (`src/los/rules/ar14_ybs.py`, `src/los/review/ybs_owners.py`):**
   - Bind and test D06 keys (`lender.d06.exception_review`, `lender.d06.new_operation_projection`, `lender.d06.normal_year_assessment`, `lender.d06.origination_measurement`, `lender.d06.unique_normal_income`) and D07 entity keys (`lender.d07.active_producer`, `lender.d07.complete_owners`, `lender.d07.complex_structure_review`, `lender.d07.control_votes`, `lender.d07.entity_income`, `lender.d07.material_owner`, `lender.d07.natural_person_limit`, `lender.d07.no_credit_denial`, `lender.d07.one_owner_method`).
   - Drive numeric entity thresholds (`5` natural persons, `>50%` control votes, `>=10%` material owner) from the checked dated settings with changed-value tests (`9.99%` vs `10%`, `50%` vs `50.01%`, `5` vs `6` persons), and emit structured review flags/holds when signed normal-year assessment, unique income reconciliation, complete owner inventory, or complex-structure review is absent — never blocking credit eligibility under Part 613.
5. **LLIM (`src/los/rules/ar15_lending_limit.py`, `src/los/review/llim.py`):**
   - Complete checked reader and mutation/hold tests for `llim.related_borrower.attribution` (preserving distinct receipts-obligation and debt-service dependency checks), `lender.d16.exclusion_review`, `lender.d16.separate_legal_limit`, `lender.d16.signed_finance_reconciliation`, `lender.d16.unique_portfolio`, and `policy.native.lending_limit_base_as_of`. Enforce explicit review holds when abundance-of-caution exclusion analysis, dated signed finance reconciliation, or unique portfolio evidence is absent while preserving the separate 10% warning vs 15% legal limit behavior.
   - Preserve the bound IC-7 behavior from the plan baseline. Extend the local-release test to show that standalone AR-15 uses the approved divergent base and retains the D16 evidence holds. Run the local-release test in addition to the unchanged gate.

## Acceptance

For the 36 active keys, prove dated selection, changed-value effect or policy
enforcement, and missing or out-of-window behavior. Execute the BRR boundary
test and the separate Compliance timing test. Preserve all existing
`test_ar10`–`test_ar15` and `test_farm_policy_rdd` tests.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. Keep the gate unchanged. Follow the driver for status and evidence.

## D07 evidence scope amendment

The rule reads fact values and versions. The booked review already verifies
the owner inventory document, ownership dates, loan event and source versions.
Move that existing check to the owner inventory service and reuse it from the
review mapper and a narrow rule source method. Return scoped owner values only.
Use them for the dated numeric reporting candidate. Keep the candidate under
review when the inventory, source versions, or required review are missing.
Preserve the wire contract, native classification and credit decisions. Run
`python3 scripts/dev.py test tests/review/test_ybs_owner_inventory.py` as well
as the unchanged gate.

## Resume notes

The owner approved the origination boundary. The
[LOS transfer issue](../../../../docs/spec/issues/audit-brr-transfer-boundaries.md)
excludes loan designation and sale. Keep existing rights handling. The separate
Compliance evaluator passed `BRRContinuityTests.test_designation_boundaries_and_sale_on_demo_date`
at `5494e73a` using its synthetic loan facts.

Terra saved the reader work at `e3fcb63e` on the 10c step branch. The exact
gate passed 239 tests. `test_brr_missing_secondary_market_facts_preserves_request_scope`
proves the approved LOS boundary. The booked owner test checks the
voting candidate with dated evidence and holds a changed owner source. The matched
lending-limit test retains a proved lower bound when the two receipts proofs
are missing. The D07 synthetic rows can be selected for an active date.
The policy adoption reader cannot establish a pre-adoption date for those
rows. Keep the result under review when there is no applicable source.

Candidate `6ca1096d` (`candidate/rdd-origination-10c-ic7`) adds the IC-7 D16
local-release test on top of the reconciled farm readers and passes `dev.py lint`.
Reconcile and merge `10c` onto `plan/rdd-origination` after the baseline repair
batch in [10-controls](10-controls.md) passes `scripts/dev.py check`, carrying
`6ca1096d`'s local-release test so `10d` (`edcd4a2c`) and `10e` (`8f7d5256`)
merge cleanly in order.
