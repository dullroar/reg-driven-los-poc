---
id: 10e-consumer-rule-readers
status: done
depends_on: [09-consumer-values, 10d-collateral-rule-readers]
touches:
  - scripts/check_rdd_coverage.py
  - src/los/rdd_reader_deltas.json
  - src/los/rules/ar06_reg_b_notice_regime.py
  - src/los/rules/ar07_reg_b_appraisal_and_monitoring.py
  - src/los/rules/ar08_hmda.py
  - src/los/rules/ar18_risk_based_pricing.py
  - src/los/rules/ar21_mla_coverage.py
  - src/los/rules/ar22_ability_to_repay.py
  - src/los/review/hmda.py
  - tests/rules/test_notice_policy_rdd.py
  - tests/rules/test_rdd_consumer_rule_readers.py
lane: none
gate: python3 scripts/check_rule_reads.py && python3 scripts/dev.py test tests/rules/test_rdd_consumer_rule_readers.py tests/rules/test_notice_policy_rdd.py tests/rules/test_mortgage_policy_rdd.py tests/rules/test_product_policy_rdd.py tests/rules/test_ar06.py tests/rules/test_ar07.py tests/rules/test_ar08.py tests/rules/test_ar18.py tests/rules/test_ar22.py tests/rules/test_mla_order_period.py
requirements: [R1]
claimed_by: Terra, verified by Sol
claimed_at: "2026-12-16T00:27:09Z"
evidence: Verified code candidate b5d3efc8. Exact gate passed 213 tests and checked 24 rule files with no problems. Lint passed.
---

# Bind remaining ECOA, VMI, FCRA, HMDA, ATR and MLA rule readers

## Inputs and boundaries

Read [shared decisions](../reference/contract.md), [lender decisions](../reference/lender-decisions.md), [regulatory-decisions.md](../reference/regulatory-decisions.md) (especially Sections 1, 2, 3, 4.4–4.6, and 5), and [09-consumer-values](09-consumer-values.md). Preserve every existing test assertion, historical replay, and legacy-binding fallback. Update the exact reader receipt for the groups this step changes, keep them held, and update only the receipt hash in `scripts/check_rdd_coverage.py`. Keep the mapping ledger for [10-controls](10-controls.md).

## Work

Complete dated checked readers and executed regression/mutation/missing-source tests in `tests/rules/test_rdd_consumer_rule_readers.py` for the 23 held consumer-domain keys (49 held setting/decision rows) whose readers live outside `10-controls`:

1. **ECOA / Regulation B (`src/los/rules/ar06_reg_b_notice_regime.py`, `src/los/rules/ar07_reg_b_appraisal_and_monitoring.py`):**
   - Complete checked dated reader proofs (active, mutated value, missing/out-of-window hold) for `ecoa.action_notice_timing`, `ecoa.business_notice.reasons_request_days` (60 days), `ecoa.business_notice.revenue_boundary` (`$1,000,000`), `ecoa.valuation_copy_requirements` (first-lien dwelling scope in AR-07, coordinating with `deadlines/engine.py`), and `policy.native.regime_c_notice_days` (30 days).
   - Complete checked policy and regression proofs in `ar06_reg_b_notice_regime.py` for `lender.d03.independent_counteroffer_clock` and `lender.d03.written_all_business_sizes`, preserving pre-adoption and legacy behavior.
2. **VMI / Marital-Status Inquiries (`src/los/rules/ar07_reg_b_appraisal_and_monitoring.py`):**
   - Bind and test D23 policy controls (`lender.d23.lawful_marital_basis`, `lender.d23.marital_terms`, `lender.d23.no_narrative_answers`, `lender.d23.uncertain_inquiry_review`, `lender.d23.voluntary_response`) at the evaluation date. Require documented lawful basis before marital-status inquiry for individual unsecured credit, restrict permitted terms to `married`/`unmarried`/`separated`, keep responses voluntary, forbid narrative monitoring answers, and escalate uncertain scope for review without inventing an answer.
3. **HMDA (`src/los/rules/ar08_hmda.py`, `src/los/review/hmda.py`):**
   - Complete checked dated reader and mutation/hold tests for `hmda.excluded.small_amount`, `policy.native.hmda_reporter_closed_end`, and `policy.native.hmda_reporter_open_end`.
   - Bind and test D13 policy controls (`lender.d13.draft_only`, `lender.d13.no_partial_exemption`, `lender.d13.quarterly_annual_review`) in `ar08_hmda.py` / `review/hmda.py`: keep HMDA reporting draft-only with synthetic identifier boundary, refuse partial-exemption claims, and record compliance-specialist quarterly/annual review scope without fabricating live filing.
4. **FCRA Risk-Based Pricing (`src/los/rules/ar18_risk_based_pricing.py`):**
   - Bind and test `lender.d18.no_assumed_proxy` at the evaluation date, refusing assumed cutoff-score proxies or prescreen exceptions and holding missing/mutated policy while preserving existing `test_ar18.py` behavior.
5. **MLA Order Period (`src/los/rules/ar21_mla_coverage.py`, `src/los/rules/mla_order_period.py`):**
   - Bind and test `mla.active_duty.order_period` (30-day active-duty order threshold) through the checked dated reader with mutated-threshold and missing-source tests while keeping covered-status safe-harbor verification explicitly separate.
6. **ATR / Small-Creditor QM (`src/los/rules/ar22_ability_to_repay.py`):**
   - Complete checked dated reader and mutation/hold proofs for `atr.qm.small_creditor.asset_threshold` (covering 2025/2026 published rows, 2027 pre-April-1 prior-year grace vs general 2027 CPI-W continuity row, and Jan 1–6 boundary), `policy.native.qualified_mortgage_lending`, and `lender.d17.documented_portfolio_qm` (requiring documented small-creditor portfolio QM support and never implying a safe harbor from an unsupported QM flag).

## Acceptance

Every one of the 23 assigned keys has a checked dated reader in the listed `src/los/` modules and an executed test function in `tests/rules/test_rdd_consumer_rule_readers.py` proving active selection, changed-value effect (or policy enforcement), and missing/out-of-window hold behavior while keeping all existing `test_ar06`, `test_ar07`, `test_ar08`, `test_ar18`, `test_ar22`, `test_mla_order_period`, and `test_*_policy_rdd` tests green.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. Keep the gate unchanged. Follow the driver for status and evidence.

The existing MLA order-period helper already uses the dated threshold. Prove
its effects through AR-21, including missing or changed rows and separate
safe-harbor evidence. AR-21 records the selected source in its scope result.

## Fixture scope amendment

The existing HMDA amount test replaces every selected setting with a dollar
amount, then removes every setting. This also replaces or removes the separate
reporter evidence when AR-08 reads it. The operator approved these two fixture changes. Apply both only to
`hmda.excluded.small_amount`. Keep the normal dated source for the reporter
settings and preserve all existing assertions. The new reader tests cover
invalid and missing reporter evidence separately.

## Resume notes

Terra saved the reader and test work at `b987aaa3` on the 10e step branch.
The exact gate passed 213 tests. The ATR tests check the dated rows, a repinned
asset threshold, and the policy hold through normal evaluation. The required
full driver check must pass before merge.
