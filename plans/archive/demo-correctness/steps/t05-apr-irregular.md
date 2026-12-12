---
id: t05-apr-irregular
status: done
depends_on: [t04-tolerance]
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
gate: python3 scripts/dev.py test tests/calc -k 'apr or appendix_j' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T20:25:10Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Compute the APR for odd periods, irregular schedules and several advances

## Read first

- `plans/archive/demo-correctness/reference/apr-finance-charge-escrow.md`: the sections on Appendix J, on the accuracy tolerance and on construction loans, and each official test vector.
- The APR text of the specification, as step `t01-spec-trid` wrote it.
- `src/los/calc/apr.py`, `src/los/calc/cashflow.py` and `docs/spec/issues/c01-calc-apr-scope.md`.

## Change

- Write the tests first. Each official test vector of the note is one test. Do not invent a vector.
- Extend the APR function to the general equation of Appendix J: several advances, an odd first period, an odd final payment and irregular payments. Count the unit periods and the odd days as the note says.
- The regular case gives the same result as before to the stored precision.
- A function says if a disclosed APR is inside the tolerance of a regular or an irregular transaction.
- The pricing service uses the new function for a loan with an odd first period and for a multiple-advance loan.
- Update the issue file.

## Done when

- Each official vector passes inside the precision that the appendix demands.
- The old regular-case tests pass with no change of an expected value.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11: The driver ran the full gate above on `e8942d2` and merged it at `7ca5cb2`. The gate passed 53 focused APR tests, 4,692 tests and 23 subtests in the full suite, all 56 HTTP system cases (2,607 API calls), and the static checks. A separate host run passed 46 pricing, API and role checks. Demo preparation also passed.
- The first gate exhausted the RAM-backed pytest scratch volume. The retry kept the same commit and check, after clearing inactive scratch from completed runs. The launcher now removes its own scratch on exit and keeps the driver logs.
- All 21 Appendix J examples pass at the stated two-place precision. Keep the calculation exact before comparison or display. The student-loan example has a second mathematical root, so the test identifies the published root with an explicit bracket. Pricing requires enough dated evidence to establish a common unit and a unique supported root. It sends ambiguous, interleaved or unsupported schedules to review. Keep these limits in [the APR issue](../../../../docs/spec/issues/c01-calc-apr-scope.md).

## Resume notes

(none)
