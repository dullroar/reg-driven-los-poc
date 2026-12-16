---
id: 10d-collateral-rule-readers
status: done
depends_on: [08-farm-values, 10c-farm-rule-readers]
touches:
  - scripts/check_rdd_coverage.py
  - src/los/rdd_reader_deltas.json
  - src/los/rules/ar13_collateral_evaluation_type.py
  - src/los/rules/ar16_flood.py
  - src/los/rules/flood_escrow.py
  - src/los/review/fzd.py
  - tests/rules/test_collateral_policy_rdd.py
  - tests/rules/test_rdd_collateral_rule_readers.py
lane: none
gate: python3 scripts/check_rule_reads.py && python3 scripts/dev.py test tests/rules/test_rdd_collateral_rule_readers.py tests/rules/test_collateral_policy_rdd.py tests/rules/test_ar13.py tests/rules/test_ar16.py tests/rules/test_ar16_escrow.py tests/rules/test_ar16_loan_flood.py
requirements: [R1]
claimed_by: Terra, verified by Sol
claimed_at: "2026-12-16T00:09:06Z"
evidence: Verified code candidate da14ce07. Exact gate passed 207 tests and checked 24 rule files with no problems. Lint and 8 flood mapping tests passed. Ralph full check pending.
---

# Bind remaining valuation and flood rule readers

## Inputs and boundaries

Read [shared decisions](../reference/contract.md), [lender decisions](../reference/lender-decisions.md), [regulatory-decisions.md](../reference/regulatory-decisions.md) (especially Sections 1, 3, 4.3, and 5), and [08-farm-values](08-farm-values.md). Preserve every existing test assertion, historical replay, and legacy-binding fallback. Update the exact reader receipt for the groups this step changes, keep them held, and update only the receipt hash in `scripts/check_rdd_coverage.py`. Keep the mapping ledger for [10-controls](10-controls.md).

## Work

Complete dated checked readers and executed regression/mutation/missing-source tests in `tests/rules/test_rdd_collateral_rule_readers.py` for the 9 held collateral/flood keys (17 held setting/decision rows) whose readers live outside `10-controls`:

1. **CEV (`src/los/rules/ar13_collateral_evaluation_type.py`):**
   - Bind and test `lender.d08.minimum_information_program` (`not offered`) at the evaluation date. Confirm the lender does not offer a minimum-information program under the active policy, preserve stricter legal triggers, and hold when the active policy is missing or mutated while keeping pre-adoption and legacy replay intact.
2. **FZD Coverage, Maxima, Term & Cap (`src/los/rules/ar16_flood.py`, `src/los/review/fzd.py`):**
   - Complete checked dated reader proofs (active, mutated value, missing/out-of-window hold) for `fzd.coverage_minimum`, `fzd.nfip.regular_program_maxima` (covering all residential, other-residential, and non-residential building/contents maxima), `fzd.small_loan.original_term` (1-year small-loan exemption bound alongside `$5,000` principal), and `policy.native.flood_cap_at_insurable_value`.
   - Bind and test D12 policy controls in `ar16_flood.py` / `review/fzd.py` for `lender.d12.building_contents_allocations`, `lender.d12.disputed_policy_review`, and `lender.d12.mandatory_acceptance`. Keep the allocation evidence separate and hold missing policy sources or a missing pledge schedule. Preserve mandatory private-flood acceptance rights under `12 CFR § 614.4930(c)`. Step [10-controls](10-controls.md) owns the closing checks for explicit allocations and qualified review of a disputed private or mutual-aid policy.
3. **Flood Escrow Applicability (`src/los/rules/flood_escrow.py`):**
   - Bind and test `fzd.flood_escrow.applicability` (`made, increased, extended or renewed` triggering events and statutory applicability) through the checked dated reader at the event date, preserving existing `test_ar16_escrow.py` assertions and holding when the source is missing or out of window.

## Acceptance

Every one of the 9 assigned keys has a checked dated reader in the listed `src/los/` modules and an executed test function in `tests/rules/test_rdd_collateral_rule_readers.py` proving active selection, changed-value effect (or policy enforcement), and missing/out-of-window hold behavior while keeping all existing `test_ar13`, `test_ar16*`, and `test_collateral_policy_rdd` tests green.

The exact Bash gate is in the header. Use isolated temporary files and synthetic data. Keep the gate unchanged. Follow the driver for status and evidence.

## Fixture scope amendment

Three existing AR-13 tests construct a matched release source with a dated
setting lookup. This source has no policy adoption lookup. The D08 reader needs
this lookup to confirm a date before adoption or to check the active rule.
Connect these test sources to `read_los_policy_adoption` with the same database
and release root as their setting lookup. Keep all test inputs and assertions.
The new reader tests still cover a source with no policy proof.

The existing March projection test assumes the dated maximum is absent so it
can exercise the marked synthetic fallback. Step 07p now supplies an approved
continuity row at that date. Baseline repair `460643ad` omits this row only in
the fallback test. It keeps the assertions and the December source. A separate
test proves the ordinary March continuity row is used with its provenance.
Run `python3 scripts/dev.py test tests/review/test_fzd_mapping.py` as well as
the unchanged gate.

## Resume notes

Terra saved the reader and test work at `ce4ca9a7` on the 10d step branch.
The exact gate passed 207 tests. The flood mapping tests passed eight tests.
The required full driver check must pass before merge. The reader keeps
documented contents values with their recorded source. The local flood rule
checks the dated NFIP categories. Closing evidence work remains in 10-controls.
