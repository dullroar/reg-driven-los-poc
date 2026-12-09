---
id: a03-denied-rows
status: pending
depends_on: [s08-rights]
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
gate: python3 scripts/dev.py test tests/deadlines tests/api tests/reports -k 'denied or withdrawn or reversed' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Give seven deadline rows their status after a denial or a withdrawal

## Read first

- `plans/demo-correctness/reference/owner-decisions.md`, row D-7. `plans/demo-correctness/reference/fca-duties-flood-territory-rights.md`, section A.
- Specification section 7.2: the text that step `a01-spec-decisions` wrote for DL-17, DL-26, DL-27, DL-28, DL-29, DL-33 and DL-34.
- The record of step `s08-rights`: the place where the status changes after a denial, a withdrawal and a reversal.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Build the status of each of the seven rows as the specification says. Use the mechanism of step `s08-rights`. Do not add a second mechanism.
- A row that becomes `not_applicable` leaves the work list and keeps its history. A row that stays due stays on the work list.
- A reversed denial opens again each row that the specification names.
- The compliance mark of each regime (`hpml`, `flood`, `territory`, `lending_limit`) reads the new statuses.

## Done when

- For each of the seven rows, one test for a denial, one for a withdrawal and one for a reversed denial prove the status that the specification gives.
- The dashboard mark of a denied application shows no missed deadline for a duty that no longer exists.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
