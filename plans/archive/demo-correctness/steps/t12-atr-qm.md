---
id: t12-atr-qm
status: done
depends_on: [t11-dti]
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
  - docs/institution
lane: none
gate: python3 scripts/dev.py test tests/rules tests/workflow tests/api -k 'atr or qualified_mortgage or points_and_fees' && python3 scripts/trace.py require AR-22 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T08:43:12Z"
evidence: gate passed 2026-12-12 (driver-verified)
---

# Decide ability to repay and the qualified mortgage status

## Read first

- `plans/archive/demo-correctness/reference/ability-to-repay-qm.md`: each section and the test cases.
- Specification section 5, AR-22, and the gate text, as step `t02-spec-atr` wrote them.
- `src/los/rules/ar05_hpml.py`; `docs/extending.md`, the recipe "Add a rule".

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Write the rule module `src/los/rules/ar22_ability_to_repay.py` and `tests/rules/test_ar22.py`. The rule answers `indeterminate` while one of the eight factors has no verified record.
- Decide the small creditor portfolio qualified mortgage: each condition of the specification, the points and fees test with the parameter of the year, and the product features.
- Decide safe harbor or rebuttable presumption.
- Add the parameters in `data/reference/parameters/t12-atr-qm.csv` with their sources and marks, and the decisions in `docs/institution/decisions.csv`.
- G-03 and G-05 read the rule as the specification says. AR-05 reads the result for the appraisal exemption.
- The decision page shows the result, the factors and the missing records in plain words.

## Done when

- Each test case of the note passes as a test.
- A covered loan with no verified income cannot be approved.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- On December 12, 2026, the owner approved two assertion updates. The retention table has 14 rules, including the new ATR and QM rule. The booked-home Regulation Z compliance file has determinations for AR-03, AR-04 and AR-22. Both focused tests and `python3 scripts/check_context.py` passed.
- On December 12, 2026, the driver ran the gate above on `0ef666e`. The 25 focused tests passed, and the trace check found AR-22. Lint and format passed. The full suite passed 4,919 tests and 23 subtests. The catalog, parameters, rule reads, issues, API parity and generated documents passed. All 56 HTTP cases passed with 2,661 API calls. The driver merged the step at `0d497ad`.

## Resume notes

- Use the ability-to-repay row of the [primary source check](../records/t-source-audit.md). Missing required evidence is indeterminate. A factor that does not apply or qualifies for a documented verification alternative is not missing evidence.
- On December 11, 2026 local time, the first driver gate on `5d5ce69` passed 25 selected tests and trace AR-22. The full suite reported 51 failures and 10 setup errors. The log is preserved in the driver runtime at `logs/gate-t12-atr-qm-attempt-1-5d5ce69.out`.
- Repairs through `c151343` documented ability to repay in legacy covered offer fixtures, registered AR-22 in Regulation Z reporting, and rendered evidence in screen terminology. All 56 HTTP cases passed (2,661 API calls). The targeted rerun passed 57 of 60 first-gate cases. Both remaining screen cases then passed their targeted rerun.
