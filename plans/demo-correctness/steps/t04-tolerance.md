---
id: t04-tolerance
status: done
depends_on: [t03-fee-model]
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
gate: python3 scripts/dev.py test tests/calc tests/workflow tests/deadlines tests/api -k tolerance && python3 scripts/trace.py require 077 078 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T19:49:55Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Compute the closing-cost tolerances and the refund

## Read first

- `plans/demo-correctness/reference/owner-decisions.md`, row D-1. `plans/demo-correctness/reference/trid-loan-estimate.md`: the section on tolerances and its test cases. `plans/demo-correctness/reference/trid-closing-disclosure.md`: the section on refunds.
- The tolerance text of the specification, as step `t01-spec-trid` wrote it.
- `src/los/deadlines/trid.py` (DL-07a) and the event EV-16.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Write a calculation module in `src/los/calc/` with `@implements("077")`. It takes the baseline estimate, the valid revisions and the final charges. It gives the excess of each zero-tolerance charge and of the 10 percent group, and the total refund. Use `Decimal`.
- A revised estimate changes the baseline of a charge only for a reason that the specification allows, and only when the revision was on time.
- At the Closing Disclosure and at consummation the product shows the result. An excess records EV-16 and opens DL-07a. The record of the refund meets it.
- Each test case of the note is a test, with its numbers.

## Done when

- `python3 scripts/trace.py require 077 078` passes with code and tests.
- A loan with an excess of 150.00 USD shows a refund duty of 150.00 USD and a due date 60 days after consummation.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

- The excess can be shown before consummation. It must not create EV-16. EV-16 records actual consummation. At that event, use the computed excess to open DL-07a. Meeting DL-07a needs both the refund and delivery or mailing of the corrected disclosure. See the baseline and cure row of the [primary source check](../records/t-source-audit.md).
