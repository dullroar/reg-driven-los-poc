---
id: a09-evaluation-type
status: pending
depends_on: [a08-joint-intent]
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
gate: python3 scripts/dev.py test tests/rules/test_ar13.py && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Limit the repayment-source test of AR-13 to business loans

## Read first

- `plans/demo-correctness/reference/owner-decisions.md`, row D-5. `plans/demo-correctness/reference/fca-duties-flood-territory-rights.md`, section D.
- Specification section 5, AR-13, as step `a01-spec-decisions` wrote it.
- `docs/spec/issues/systest-o4-consumer-repayment-source.md`; system test case HP-01.

## Change

- Write the tests first.
- AR-13 reads the primary repayment source only for a business loan. A consumer loan gets its evaluation type with no repayment source on file.
- Keep the income documentation rule for the loans that the specification names.
- Change case HP-01 and the `expected.csv` files of the seed scenarios that change. Update the issue file.

## Done when

- A consumer home loan of 285,000 USD with no repayment source gets an evaluation type, not `indeterminate`.
- A business loan with no repayment source is still `indeterminate`.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
