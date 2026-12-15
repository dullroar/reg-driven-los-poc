---
id: 09d-protected-replay
status: done
depends_on: [08-farm-values, 09a-mortgage-policy, 09b-notice-policy]
touches:
  - src/los/rules/ar05_hpml.py
  - src/los/rules/ar14_ybs.py
  - src/los/rules/ar19_hvcre.py
  - src/los/workflow/gates/g05_g07.py
  - src/los/deadlines/flood_sibling_evidence.py
  - docs/rdd-farm.csv
  - docs/rdd-mortgage-policy.csv
  - tests/rules/test_farm_policy_rdd.py
  - tests/rules/test_collateral_policy_rdd.py
  - tests/rules/test_mortgage_policy_rdd.py
lane: none
gate: python3 scripts/dev.py test tests/acceptance/test_at_15.py tests/workflow/test_closing.py tests/workflow/test_gates_g05_g07.py tests/workflow/test_hpml_closing_evidence.py tests/rules/test_farm_policy_rdd.py tests/rules/test_collateral_policy_rdd.py tests/rules/test_mortgage_policy_rdd.py && python3 scripts/check_rule_reads.py
requirements: [R1]
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-15T18:09:12Z"
evidence: gate passed 2026-12-15 (driver-verified)
---

# Verify the existing workflow with dated policy readers

Read the root contract, the predecessor steps and their verified source
decisions. A broad offline replay at `b0c28ed8` passed 1,532 tests and failed
the five cases below. All five unchanged cases pass at `fa944b01`. Correct
the handoffs in the product code. Keep protected assertions and binding
checks in force.

- `test_ybs_uses_actual_loan_day_and_frozen_booking_snapshot` holds the
  entire result because its sole statement has no period end. Preserve
  the independently dated age flag and original local report. Allow a
  sole undated statement only as an explicit local proxy. An eligible
  dated statement takes priority. Keep completed-year and normal-year
  evidence in review and do not admit a dated future statement.
- `test_g06_contributed_capital_must_be_verified_before_a_non_nominal_advance`
  and `test_g06_a_nominal_advance_needs_no_verified_capital` have no recorded
  consummation date. Use actual linked evidence when present, then the
  declared planned date for provisional work. Keep selection of the
  applicable date pending when neither establishes it. Preserve the
  separately documented contributed-capital assessment where it gives
  the same classification without an origination-date assertion. Keep
  the evidence for the non-nominal-advance check. Make the two existing
  legacy HVCRE definition parameter reads explicit for the rule checker.
- `test_g05_blocked_until_policy_and_n06_receipt[policy_and_receipt]`
  records an exact March 1 policy act and a March 3 receipt. Preserve the
  documented building insurance duty and keep any newly applicable
  contents review as a separate closing check. Keep policy, allocation,
  scope, date and later material-change checks on both paths.
- `test_subordinate_result_proves_amount_does_not_control_classification`
  exposes a legacy-only parameter verification in G05. Verify the matched
  spread row and the original lien and pricing facts. Keep first-lien
  executed-principal checks and invalidation after material facts change.

Run the exact gate. Add focused negative tests for new compatibility paths.
The separate G05 actual-consummation small-loan exemption reader stays in
step 10. Replay unchanged API booking and the broad offline suite before
merge. Record source rows, limits and verification without changing the
Foundation payload or protected tests.

## Verification · 2026-12-15

The complete offline rule, workflow and acceptance replay with targeted
flood, HPML and headless booking API cases passed 1,575 tests at
`2b5cfa33`. The five original failing cases passed without test changes.
The rule reader checker found no problems in 24 rule files. The flood
policy fallback checks both recorded and occurred time before adoption.

The local YBS proxy and HVCRE candidate preserve separate evidence gaps.
The updated farm fragment keeps each predecessor reader and test entry.
