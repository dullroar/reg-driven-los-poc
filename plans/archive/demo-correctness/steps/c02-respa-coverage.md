---
id: c02-respa-coverage
status: done
depends_on: [c01-spec-respa]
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
gate: python3 scripts/dev.py test tests/rules tests/reports tests/api -k respa && python3 scripts/trace.py require AR-20 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T19:13:53Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Decide RESPA coverage and show its compliance mark

## Read first

- `plans/archive/demo-correctness/reference/respa-regulation-x.md`: the decision table and the test cases.
- Specification section 5, AR-20, and section 7.5, as step `c01-spec-respa` wrote them.
- `docs/extending.md`, the recipe "Add a rule"; `src/los/rules/ar04_trid_coverage.py` as a model.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Write the rule module `src/los/rules/ar20_respa_coverage.py` and its test file `tests/rules/test_ar20.py`. Test each row of the decision table and each boundary on both sides (for example the acreage).
- Add the facts that the rule reads and that the catalog does not hold yet.
- Add the regime `respa` to `data/reference/regimes.csv` and its outcomes to `data/reference/regime_outcomes.csv`. The dashboard shows the new mark.
- Give each seed scenario its expected AR-20 result. Give the demonstration portfolio one covered loan and one exempt loan.

## Done when

- Each test case of the note for coverage passes as a test.
- The dashboard has the RESPA mark for each application.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
