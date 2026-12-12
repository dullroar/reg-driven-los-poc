---
id: c03-respa-duties
status: done
depends_on: [c02-respa-coverage]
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
gate: python3 scripts/dev.py test tests/deadlines tests/notices tests/workflow tests/api -k respa && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T19:57:51Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Build the RESPA deadlines, notices and gate conditions of origination

## Read first

- `plans/archive/demo-correctness/reference/respa-regulation-x.md`: the table of duties.
- Specification sections 7.2, 7.3 and 8, as step `c01-spec-respa` wrote them.
- `plans/archive/demo-correctness/records/new-ids.md`: the IDs of the RESPA deadlines and notices.
- `docs/extending.md`, the recipes "Add a deadline" and "Add a notice".

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Add each deadline as a row in `data/reference/deadline_rules/c03-respa-duties.csv`, or as a function when a row cannot say it.
- Add each notice: a row in `data/reference/notices.csv` and a template. Each template says in its last line that it is a summary for the demonstration and not the official form. A list of counseling organizations uses invented organizations with the word "(fictional)".
- The send of a notice records the event that its deadline needs. Add the gate conditions that the specification names.
- Each row gets the status after a denial or a withdrawal that the specification gives. Use the mechanism of step `s08-rights`.
- The role that sends each notice sees the task on its work list.

## Done when

- Each RESPA deadline has a test of the on-time act, the late act and the exempt loan.
- `python3 scripts/trace.py coverage` shows no RESPA ID as `missing`, except the escrow IDs that step `t07-escrow-estimate` builds. List those under "Record".

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
