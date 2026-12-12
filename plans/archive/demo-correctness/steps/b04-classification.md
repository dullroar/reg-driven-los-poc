---
id: b04-classification
status: done
depends_on: [b03-organization]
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
gate: python3 scripts/dev.py test tests/api tests/reports tests/services -k 'classification or commodity or industry' && python3 scripts/trace.py require 041 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T16:56:58Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Classify each credit request by industry, commodity and business activity

## Read first

- `plans/archive/demo-correctness/reference/fca-credit-structure.md`, the section on classifications.
- The specification text of step `b01-spec-credit-structure` on requirement 041.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Add the code lists and the facts as the specification says. Give the seed and demonstration data a class.
- Add a report that sums the exposure by class. An examiner can read it. Add its operation and its roles file.
- Underwriting cannot finish a business or agricultural request with no class, if the specification says so.
- Remove the row 041 from `docs/spec/deferred.csv`.

## Done when

- The report shows each class of the demonstration portfolio with its exposure, and the sum equals the portfolio.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
