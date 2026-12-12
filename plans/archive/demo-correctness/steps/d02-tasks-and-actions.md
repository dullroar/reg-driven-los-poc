---
id: d02-tasks-and-actions
status: done
depends_on: [d01-plain-rule-pages]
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
  - docs/job-aids
lane: none
gate: python3 scripts/dev.py test tests/web tests/api -k 'task or hidden or relied' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T15:20:54Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Make open tasks plain, hide acts that a role cannot do, and let a user ask another role

## Read first

- `plans/archive/role-pilot/records/container-audit.md`, the list "Ideas for the owner (not built)": ideas 2, 3, 6 and 9.
- `plans/archive/role-pilot/reference/screen-standard.md`. `plans/archive/role-pilot/reference/role-matrix.md`.
- `src/los/reports/worklists.py`, `src/los/workflow/tasks.py` and the application pages.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- Each open task says in plain words what to do, links to the field or the page where the user does it, and names the roles that can do it.
- A page does not show a button or a form that the role of the user cannot use (for example "Record the value" and "Request an override"). The form for a compensating control shows only when the two-duties rule fired. The operation still checks the role: the page only hides.
- Next to a missing fact or a blocked gate, the user can make a task for the role that can clear it ("Ask the Loan Officer"). The task shows on the work list of that role with the name of the user who asked.
- "Relied on" is a state of a valuation. The page shows it, and the button is off after the act.
- Add the roles of each new operation in `tests/api/operation_roles.d/d02-tasks-and-actions.csv`.

## Done when

- For each role, a test finds no button that the role matrix does not allow on the main pages.
- A task that one role makes for another shows on the work list of the other role.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11: The driver ran the full gate above on `20a29af`. It passed 61 focused tests, 4,540 full-suite tests, 23 subtests, and all 56 HTTP system cases. The scope and secret checks passed.
- The two approved fixture repairs keep the existing assertions. They supply an office for the role-matrix cases and trigger the separation-of-duties refusal instead of an authority refusal. Separate tests cover the request when the office is missing and the hidden form when authority is missing.
- An assigned role task is a referral. It does not clear the missing fact or gate. The work list shows the requester and links to the action.

## Resume notes

(none)
