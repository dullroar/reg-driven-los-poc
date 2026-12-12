---
id: b02-guarantees
status: done
depends_on: [b01-spec-credit-structure]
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
gate: python3 scripts/dev.py test tests/rules tests/api tests/services -k guarantee && python3 scripts/trace.py require 027 && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T16:17:23Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Record guarantees and apply them to the signature rule and the lending limit

## Read first

- `plans/archive/demo-correctness/reference/fca-credit-structure.md`, the section on guarantees.
- The specification text of step `b01-spec-credit-structure` on requirement 027 and AR-15.
- `plans/archive/demo-correctness/records/new-ids.md`.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Add the operations that record, change and end a guarantee. Add the roles in `tests/api/operation_roles.d/b02-guarantees.csv`.
- Build the signature rule: the product refuses or flags a required guarantee that Regulation B does not allow, as the specification says.
- AR-15 reads the guarantee as the specification says.
- Show the guarantees of an application on its page. Follow the screen standard.
- Remove the row 027 from `docs/spec/deferred.csv`.

## Done when

- Each acceptance test of the specification for guarantees passes.
- `python3 scripts/trace.py require 027` passes with code and a test, not only a catalog row.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
