---
id: c05-work-lists
status: pending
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
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Add one operation that gives each user the work lists of their roles

## Why

The owner wants a start screen for each role that says "these are your open loans". Today the home page is the same list of pages for each role (finding F-15), and no operation reads the work of a user.

## Read first

- `plans/role-pilot/reference/decisions.md`, D-1 and D-5.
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

(none yet)

## Resume notes

(none)
