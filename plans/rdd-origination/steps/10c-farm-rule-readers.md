---
id: 10c-farm-rule-readers
status: pending
depends_on: [08-farm-values]
touches:
  - src/los/rules/ar10_eligibility_class.py
  - src/los/rules/ar11_scope_of_financing.py
  - src/los/rules/ar12_territory.py
  - src/los/rules/ar14_ybs.py
  - src/los/rules/ar15_lending_limit.py
  - src/los/rules/base.py
  - src/los/rules/fca_rights_scope.py
  - src/los/rules/sources.py
  - src/los/review/llim.py
  - src/los/review/ybs_owners.py
  - src/los/services/ybs_owners.py
  - tests/rules/test_rdd_farm_rule_readers.py
lane: none
gate: python3 scripts/check_rule_reads.py && python3 scripts/dev.py test tests/rules/test_rdd_farm_rule_readers.py tests/rules/test_farm_policy_rdd.py tests/rules/test_ar10.py tests/rules/test_ar11.py tests/rules/test_ar12.py tests/rules/test_ar14.py tests/rules/test_ar15.py
requirements: [R1]
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Bind remaining Farm Credit, eligibility, territory, YBS and lending-limit readers

## Inputs and boundaries

Read [shared decisions](../reference/contract.md), [lender decisions](../reference/lender-decisions.md), [regulatory-decisions.md](../reference/regulatory-decisions.md) (especially Sections 1, 3, 4.1–4.2, and 5), and [08-farm-values](08-farm-values.md). Preserve every existing test assertion, historical replay, and legacy-binding fallback. Do NOT edit `docs/rdd-mapping.csv`, `src/los/rdd_reader_deltas.json`, `scripts/check_rdd_coverage.py`, or any file outside `touches` — [10-controls](10-controls.md) reconciles the mapping ledger and reader delta receipt hashes after this step merges.

## Work

Complete dated checked readers and executed regression/mutation/missing-source tests in `tests/rules/test_rdd_farm_rule_readers.py` for the 37 held farm-domain keys (77 held setting/decision rows) whose readers live outside `10-controls`:

1. **BRR (`src/los/rules/fca_rights_scope.py`):**
   - Bind `brr.secondary_market.designation_period` (180-day designation window per `12 CFR § 617.7015(b)`) through the checked dated reader when matched, preserving legacy behavior and holding missing/out-of-window rows. Prove elapsed Day 179 (exempt) vs Day 180 (Day 181 onward: rights attach), mutated period, and missing source.
2. **ELIG & Rural Home Cap (`src/los/rules/ar10_eligibility_class.py`, `src/los/rules/ar11_scope_of_financing.py`):**
   - Complete checked dated reader proofs (active, mutated value, missing/out-of-window hold, preserving legal scope caveats) for `elig.farm_related_service.income_share`, `elig.processing_marketing.direct_extension`, `elig.processing_marketing.ownership`, `elig.rural_area.population`, `elig.rural_home.direct_lender_portfolio_cap`, `policy.native.outstanding_loans_prior_fye`, and `policy.native.rural_home_loans_outstanding`.
   - Bind D15 scope/evidence policy checks in `ar11_scope_of_financing.py` for `lender.d15.coverage_separation`, `lender.d15.measure_evidence`, `lender.d15.other_needs_cap`, and `lender.d15.repayment_source_verification` (noting that `lender.d15.part_time_approval` remains owned by `10-controls` in `src/los/workflow/gates/g01_g04.py`). Require explicit review holds when measure, repayment-source, or cap evidence is missing or policy is unavailable; never reuse this screen as Reg Z or HMDA coverage.
3. **TERR (`src/los/rules/ar12_territory.py`):**
   - Bind and test `lender.d05.dated_charter`, `lender.d05.each_peer_notice_concurrence`, `lender.d05.peer_search_scope`, `lender.d05.policy_authorization`, and `lender.d05.silence_is_not_concurrence` at the evaluation date. Require dated charter evidence, peer notice or affirmative written concurrence (never treating silence as concurrence), peer search scope, and board policy authorization; hold when evidence or active policy is missing while keeping pre-adoption and legacy fixtures intact.
4. **YBS (`src/los/rules/ar14_ybs.py`, `src/los/review/ybs_owners.py`):**
   - Bind and test D06 keys (`lender.d06.exception_review`, `lender.d06.new_operation_projection`, `lender.d06.normal_year_assessment`, `lender.d06.origination_measurement`, `lender.d06.unique_normal_income`) and D07 entity keys (`lender.d07.active_producer`, `lender.d07.complete_owners`, `lender.d07.complex_structure_review`, `lender.d07.control_votes`, `lender.d07.entity_income`, `lender.d07.material_owner`, `lender.d07.natural_person_limit`, `lender.d07.no_credit_denial`, `lender.d07.one_owner_method`).
   - Drive numeric entity thresholds (`5` natural persons, `>50%` control votes, `>=10%` material owner) from the checked dated settings with changed-value tests (`9.99%` vs `10%`, `50%` vs `50.01%`, `5` vs `6` persons), and emit structured review flags/holds when signed normal-year assessment, unique income reconciliation, complete owner inventory, or complex-structure review is absent — never blocking credit eligibility under Part 613.
5. **LLIM (`src/los/rules/ar15_lending_limit.py`, `src/los/review/llim.py`):**
   - Complete checked reader and mutation/hold tests for `llim.related_borrower.attribution` (preserving distinct receipts-obligation and debt-service dependency checks), `lender.d16.exclusion_review`, `lender.d16.separate_legal_limit`, `lender.d16.signed_finance_reconciliation`, `lender.d16.unique_portfolio`, and `policy.native.lending_limit_base_as_of`. Enforce explicit review holds when abundance-of-caution exclusion analysis, dated signed finance reconciliation, or unique portfolio evidence is absent while preserving the separate 10% warning vs 15% legal limit behavior.

## Acceptance

Every one of the 37 assigned keys has a checked dated reader in the listed `src/los/` modules and an executed test function in `tests/rules/test_rdd_farm_rule_readers.py` proving active selection, changed-value effect (or policy enforcement), and missing/out-of-window hold behavior while keeping all existing `test_ar10`–`test_ar15` and `test_farm_policy_rdd` tests green.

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

BRR needs a scope decision. The [LOS transfer issue](../../../docs/spec/issues/audit-brr-transfer-boundaries.md)
excludes loan designation and sale. The current `decision_scope` reader has no
recorded designation date or sale evidence. Keep the existing rights handling
until the owner chooses the LOS boundary check or approves a new recorded fact
path. The separate Compliance evaluator passed its synthetic elapsed-day 179,
elapsed-day 180 and actual-sale test at `5494e73a`. That test uses the separate
reviewer's loan facts. Continue the other Farm Credit readers while BRR waits.

Terra saved the reader work at `e3fcb63e` on the 10c step branch. The exact
gate passed 239 tests. The BRR test confirms that missing designation and
sale facts do not create an exclusion. The booked owner test checks the
voting candidate with dated evidence and holds a changed owner source. The matched
lending-limit test retains a proved lower bound when the two receipts proofs
are missing. The D07 synthetic rows can be selected for an active date.
The policy adoption reader cannot establish a pre-adoption date for those
rows. Keep the result under review when there is no applicable source.
