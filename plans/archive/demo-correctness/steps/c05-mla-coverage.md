---
id: c05-mla-coverage
status: done
depends_on: [c04-spec-mla]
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
gate: python3 scripts/dev.py test tests/rules tests/reports tests/api -k 'mla or covered_borrower' && python3 scripts/trace.py require AR-21 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T21:44:47Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Decide Military Lending Act coverage from a recorded covered-borrower check

## Read first

- `plans/archive/demo-correctness/reference/military-lending-act.md`: the decision table, the section on the identification of a covered borrower, and the test cases.
- Specification section 5, AR-21, as step `c04-spec-mla` wrote it.
- `src/los/services/credit_bureau.py` (the fictional bureau) and `docs/institution/decisions.md`, P-14.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Add the operation that records a covered-borrower check with its method, source, date and result. The fictional bureau can give the result with a credit report. Add the roles file.
- Write the rule module `src/los/rules/ar21_mla_coverage.py` and `tests/rules/test_ar21.py`. With no check on file for credit that can be covered, the rule answers `indeterminate`.
- A check that is too old or too late for the safe harbor shows as a problem, as the specification says.
- Add the regime `mla` to the reference data. The dashboard shows the mark.
- Give the demonstration portfolio one covered borrower on a consumer loan that is not secured by a dwelling. All names are invented.

## Done when

- Each coverage test case of the note passes as a test.
- A home loan to a covered borrower is outside the Military Lending Act in a test.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
