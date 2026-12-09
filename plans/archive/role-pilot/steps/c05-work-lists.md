---
id: c05-work-lists
status: done
depends_on: [c04-application-number, e01-regime-status]
touches:
  - src/los/operations/worklists.py
  - src/los/reports/worklists.py
  - tests/api/test_worklists.py
  - tests/reports/test_worklists.py
  - data/reference/system_tables.d/c05-work-lists.csv
  - tests/api/operation_roles.d/c05-work-lists.csv
  - src/los/operations/registry.py
lane: none
gate: python3 scripts/dev.py test tests/api tests/reports && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T23:08:49Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Add one operation that gives each user the work lists of their roles

## Why

The owner wants a start screen for each role that says "these are your open loans". Today the home page is the same list of pages for each role (finding F-15), and no operation reads the work of a user.

## Read first

- `plans/archive/role-pilot/reference/decisions.md`, D-1 and D-5.
- `src/los/operations/applications.py` (`applications.list`), `src/los/operations/events.py` (`tasks.list`), `src/los/operations/extra_d03.py` (`valuations.list`), `src/los/operations/disbursements.py`.
- The record of step `e01-regime-status`: the function that gives the compliance marks of an application.
- `plans/archive/los-poc/architecture.md`, the layers: an operation is thin, and the logic is in a module below it.

## Change

- Write the tests first, with applications in different states.
- Add the operation `worklists.mine` (`GET /worklists/mine`, each role). It gives a list of sections for the roles of the acting user. Each section has a title, a sentence that says what the list is, the columns and the rows. Each row has the application ID, the application number, the principal applicant, the status and the worst compliance mark of the application.

| Role | Section | Rows |
| --- | --- | --- |
| Loan Officer | My open applications | The open applications with this user as the assigned officer, with the next legal deadline and the count of open tasks. |
| Customer Service Representative | Applications that wait for data or a notice | The open applications with this user as the assigned representative that have a missing item, an open task or a notice that is due. |
| Credit Analyst | Applications to analyse | Each application in the status `complete` or `underwriting`, with the amount and the days from the day it became complete. |
| Approver | Decisions that wait for an approver | Each application in underwriting that has a recommendation or an exception that waits. |
| Appraiser | Valuations to complete | Each valuation that is ordered from the evaluator party of this user and is not complete. The row has the collateral and the property address. It has no amount of the credit and no status of the decision. |
| Closer | Applications to close and loans to book | Each application in the states of closing, and each loan that is not booked. |
| Funding Authorizer, Funding Releaser | Disbursements that wait | Each disbursement that waits for the act of that role. |
| Compliance Specialist, Examiner | Applications with a mark "Out of compliance" or "Attention" | Each such application, with the regimes that have the mark. |
| Administrator | none | An empty list of sections. |

- Use the status names of `src/los/workflow/states.py`. Do not invent a status.
- Put the logic in `src/los/reports/worklists.py`. The operation calls it.

## Do not change

- The operations that exist. The screens (step `c06-home-work-lists`). Files outside `touches`. The `gate` command.

## Done when

- A test for each role proves the rows of its section.
- The gate passes.

## Record

Gate, 2026-12-07:
`python3 scripts/dev.py test tests/api tests/reports && python3 scripts/check_api_parity.py && python3 scripts/dev.py check`

Result: passed. The tests of `tests/api` and `tests/reports`: 399 pass. `check_api_parity`: 0 problems. `check`: lint passes, 2284 tests pass.

`worklists.mine` is in `APPRAISER_READS` in `src/los/operations/registry.py`. Step `c07-appraiser-desk` adds its own name to the same list.

Decisions that later steps need:

- `worklists.mine` (`GET /worklists/mine`) gives `{"sections": [{"section_id", "title", "description", "columns", "rows"}]}`. The section IDs are `officer`, `representative`, `analyst`, `approver`, `appraiser`, `closer`, `authorizer`, `releaser`, `compliance`.
- The operation names no roles. The step adds no table and no column. Thus the step has no file in `operation_roles.d` or `system_tables.d`.
- A row of the section `appraiser` has no `status` and no `worst_mark`. The two can show the credit decision. It has the principal applicant, as the step says for each row. The owner can remove the name: decision D-1 does not give it to the appraiser, and `names.resolve` does not give the name of an application to the appraiser.
- The funding roles have one section each, with different titles.

Readings that the step text does not give:

- An open application has no final status. A `denied` application is final. Thus the representative does not see a denial notice that is due. The owner can change this reading.
- A notice is due when an open legal deadline ends with a notice, a disclosure or a copy. The list is `NOTICE_STOPS` and `NOTICE_RULES` in `src/los/reports/worklists.py`.
- The product records no recommendation. The standard results on file are the recommendation for the section of the approver. Step `d04-scorecard` adds a recommendation of the scorecard, which this section does not read.
- The states of closing are `closing_prep`, `consummated` and `funded`.
- For the funding authorizer, a loan with no disbursement waits, and a disbursement with a payee that is not verified waits. A later draw on a loan that has a disbursement does not show.

## Resume notes

None. Attempt 1 stopped because `registry.py` was not in `touches`. The orchestrator added it, and attempt 2 completed the step.
