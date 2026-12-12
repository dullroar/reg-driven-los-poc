---
id: t06-loan-calculations
status: done
depends_on: [t05-apr-irregular]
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
gate: python3 scripts/dev.py test tests/calc tests/services -k 'finance_charge or amount_financed or total_of_payments or total_interest or projected' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T21:17:34Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Compute the finance charge, the amount financed, the total of payments and the projected payments

## Read first

- `plans/archive/demo-correctness/reference/apr-finance-charge-escrow.md`: the section on the finance charge. `plans/archive/demo-correctness/reference/trid-closing-disclosure.md`: the section on the loan calculations. `plans/archive/demo-correctness/reference/trid-loan-estimate.md`: the section on the projected payments table.
- The loan calculation text of the specification, as step `t01-spec-trid` wrote it.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Decide for each fee if it is a finance charge, from its facts and the table of the note. The fee keeps the reason.
- Compute the finance charge, the amount financed, the total of payments and the total interest percentage. Compute the projected payments by period, for a fixed rate and for an adjustable rate.
- Each amount is a derived fact with its inputs, so that an examiner can follow it.
- Apply the rounding rules of the notes only where a disclosure prints the amount.

## Done when

- For one fixed-rate and one adjustable-rate demonstration loan, a test confirms each amount with a calculation that the test writes out.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11: The driver ran the full gate above on `0114bd0` and merged it at `636d6f3`. The gate passed 15 focused tests, 4,707 tests and 23 subtests in the full suite, all 56 HTTP system cases (2,607 API calls), and the static checks. Demo preparation and protected pricing, fee and role tests also passed.
- The first full run found the same banned screen word in three roles' pricing fact pages. The retry uses the visible label “Loan calculations” and keeps the stored key and assertions. All six booked and other fact-page checks passed before the full rerun.
- The pricing calculation records fixed and adjustable schedules, the included amount and reason for a finance charge, each derived amount and the input fact versions. It keeps the actual nominal schedule distinct from ARM low and high ranges and separates exact values from display. The ordinary and capped official examples reproduce the published finance charges with the scheduled cent amounts.
- Review unsupported rate, fee and allocation shapes. Keep the Reg Z decision separate from FCA EIR and MLA MAPR. See the [calculation limits](../../../../docs/spec/issues/t06-calculation-scope.md) and [finance-charge evidence limits](../../../../docs/spec/issues/t06-finance-charge-evidence-limits.md).

## Resume notes

- Use the finance charge and payment rows in the [primary source check](../records/t-source-audit.md). Keep the contractual low/high projected-payment path separate from the rate assumptions used for the finance charge and total interest percentage. Read T05 before using dated advances or payments, and do not change its prepaid-charge evidence or FCA EIR and MLA MAPR behavior by accident.
