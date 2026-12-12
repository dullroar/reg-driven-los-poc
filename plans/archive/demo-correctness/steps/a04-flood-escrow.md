---
id: a04-flood-escrow
status: done
depends_on: [s09-flood]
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
gate: python3 scripts/dev.py test tests/rules/test_ar16.py tests/notices tests/api -k escrow && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T22:19:33Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Decide flood escrow once for the loan, with each exception of the regulation

## Read first

- `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-8. `plans/archive/demo-correctness/reference/fca-duties-flood-territory-rights.md`, section A.5 (12 CFR 614.4935) and section B (the escrow category).
- Specification section 5, AR-16, and the text on N-07 in section 8.
- `docs/spec/issues/systest-s01-flood-escrow.md` and `docs/spec/issues/f02-review-rules-fca-flood-building-data.md`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Join the escrow result of each collateral link into one result for the loan, as the specification says. The same collateral in another grouping gives the same result.
- Give the attribute its value when AR-16 is `indeterminate` and when an override is approved.
- Make the code set `escrow_exception_basis` equal to the specification. Each exception has a test.
- Send N-07 when escrow is required or may become required, as the specification says. DL-29 reads it.
- Update the two issue files: say what is built.

## Done when

- A loan with two collateral links, one with an exception and one without, gives the result that the specification states, in both orders.
- Each exception of 12 CFR 614.4935 in the note turns escrow off in a test, and no other value does.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- Read D-8 in the [primary source check](../records/a01-source-audit.md). An exception turns escrow off only for the coverage it excepts. Add a case with an excepted association policy and a required additional borrower policy. The loan still requires escrow for the latter unless another exception applies.
- Follow AT-31 and § 614.4935(b). A current exception that may cease under paragraph (a)(3) can make the conditional N-07 due with N-06 now. Do not wait for the escrow account to become required. This is different from a missing fact that makes AR-16 indeterminate.
