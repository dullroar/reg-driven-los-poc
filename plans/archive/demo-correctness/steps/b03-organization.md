---
id: b03-organization
status: done
depends_on: [b02-guarantees]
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
gate: python3 scripts/dev.py test tests/api tests/reports tests/services -k 'office or originator or organization' && python3 scripts/trace.py require 028 114 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T16:39:33Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Record the institution, the office and the originator of an application

## Read first

- `plans/archive/demo-correctness/reference/fca-credit-structure.md`, the section on the originating institution, the branch and the loan officer.
- The specification text of step `b01-spec-credit-structure` on requirements 028 and 114.
- The record of step `s11-fig-layout`: the positions of the register that wait for the originator identifier.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Add offices as institution data, with a small fictional list. An application has an office and a loan officer as facts.
- A loan officer has an originator identifier. Use invented identifiers.
- The HMDA register reads the identifier where the guide demands it.
- Show the office on the application page and in the applications list.
- Remove the rows 028 and 114 from `docs/spec/deferred.csv`.

## Done when

- A register row of a loan with an originator has the identifier in the correct position.
- An application with no office is refused at the point that the specification names.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
