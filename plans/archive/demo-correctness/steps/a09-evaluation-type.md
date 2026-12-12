---
id: a09-evaluation-type
status: done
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
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T02:08:25Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Limit the repayment-source test of AR-13 to business loans

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-5. `plans/archive/demo-correctness/reference/fca-duties-flood-territory-rights.md`, section D.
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

- The test-only baseline reproduced six failures. An unclaimed consumer request had no appraisal result without repayment evidence. The old rule could give the business exception on Regulation Z purpose alone. The report also marked a known evaluation type green while the separate income documentation duty was open.
- The appraisal exemption under § 614.4260(c)(2) needs the actual claim, a supported borrower category under § 614.4240(e), and the primary repayment evidence. The scope includes sale of any real estate, not only sale of the collateral. Other appraisal exemptions keep their own tests.
- The distinct property inquiry under § 614.4265(c) is not limited by loan purpose. The model reports applicability and missing property facts separately from the valuation type. It does not claim to verify the income analysis itself or add a new gate to credit or closing.
- An unclaimed exemption is not a missing fact. Recording the first claim still runs the rule again for the linked application. An acceptance test first records a licensed-or-certified result and then proves that the documented claim changes it to a valuation without a separate rule run.
- The first full gate found two form-help wording failures. The visible help now describes the supporting document in plain words. The stored record key and the protected text checks did not change.

## Resume notes

(none)
