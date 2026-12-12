---
id: a07-hpml-status
status: done
depends_on: [s13-override]
touches:
  - src/los
  - data/reference
  - data/seed
  - data/demo
  - tests
  - test-cases
  - docs/spec/issues
  - docs/spec/deferred.csv
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
  - docs/glossary.md
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar05.py tests/workflow tests/api -k hpml && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T01:15:18Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Report the HPML status while the second appraisal is not decided

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-2. `plans/archive/demo-correctness/reference/consumer-rule-corrections.md`, section 5.
- Specification section 5, AR-05, as step `a01-spec-decisions` wrote it; AT-08.
- `docs/spec/issues/systest-o1-hpml-status-hidden.md`; system test case EC-02.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- AR-05 gives the HPML status from the coverage, the lien, the size and the rate spread. It does not wait for the facts of the second appraisal.
- The second-appraisal part is `pending` until its facts are on file. The screen and the API show both parts in plain words.
- Escrow (DL-17) and the first appraisal read the HPML status. G-05 still blocks while the second-appraisal part is `pending`.
- Change case EC-02 to prove the new behavior. Update the issue file.

## Done when

- With a rate spread of 1.500 and no seller facts, AR-05 says HPML and second appraisal pending.
- The compliance mark of `hpml` is `attention`, not `not_applicable`, in that state.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- The three test-only commits reproduced seven failures before implementation. At a spread of 1.500, AR-05 returned `indeterminate` when the seller evidence was missing. G-05 also had no distinct blocker for the pending or required second appraisal.
- The CFPB rule separates the HPML definition, escrow, appraisal exemptions and the resale appraisal. Where the definition is decided, missing duty evidence does not erase that outcome or make a duty inapplicable. A pending detail retains the missing fact reference for reevaluation.
- A recorded refinance does not need a resale appraisal even if an independent duty is still pending. No purpose record is not proof of a refinance. Dates outside the resale window can decide without a price comparison. The displayed reason says which facts or gap controls the result.
- The owner requires a hold while the second-appraisal status is pending. The model does not treat an override as appraisal evidence. Counts, dates, collateral and distinct recorded evaluators support the modeled check for required second appraisals. The full [§ 1026.35(c)(4)](https://www.consumerfinance.gov/rules-policy/regulations/1026/35/#c-4) diligence, comparative analysis, independence and fee evidence are separate from that check.

## Resume notes

(none)
