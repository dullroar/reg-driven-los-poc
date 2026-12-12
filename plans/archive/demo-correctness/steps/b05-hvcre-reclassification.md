---
id: b05-hvcre-reclassification
status: done
depends_on: [b04-classification]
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
gate: python3 scripts/dev.py test tests/rules/test_ar19.py tests/api tests/services -k reclass && python3 scripts/trace.py require 150 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T17:29:23Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Reclassify an HVCRE exposure with evidence

## Read first

- `plans/archive/demo-correctness/reference/fca-credit-structure.md`, the section on HVCRE reclassification.
- Specification section 5, AR-19, with the text of step `b01-spec-credit-structure` on requirement 150.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Add the operation that records a reclassification: the two conditions, the evidence of each, the person and the date. A second user approves it if the specification says so.
- The act runs AR-19 again. The risk weight changes only when both conditions have evidence.
- The history keeps the old determination. A booked loan shows the old and the new class.
- Remove the row 150 from `docs/spec/deferred.csv`.

## Done when

- A reclassification with one condition is refused. With two conditions the risk weight changes.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
