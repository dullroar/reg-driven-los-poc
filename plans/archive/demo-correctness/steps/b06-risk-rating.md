---
id: b06-risk-rating
status: done
depends_on: [b05-hvcre-reclassification]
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
gate: python3 scripts/dev.py test tests/api tests/services tests/controls -k 'rating' && python3 scripts/trace.py require 042 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T17:43:08Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Use one risk-rating scale of 14 grades

## Read first

- `plans/archive/demo-correctness/reference/fca-credit-structure.md`, the section on the credit risk rating scale.
- Specification section 3.11 with the text of step `b01-spec-credit-structure`.
- `docs/spec/issues/c08-decision-risk-rating-scale.md`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Make the code set of the rating 14 grades. Add the table that maps each grade to its class.
- A decision writes the fact `credit_decision.risk_rating` for each grade. Remove the case that keeps the rating only in the event.
- The delegations, the scorecard, the reports and the screens use the same scale and show the class.
- Change the seed and demonstration data that hold a rating.

## Done when

- A decision with grade 11 stores the fact and shows its class.
- No code path accepts a grade that the code set does not hold.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
