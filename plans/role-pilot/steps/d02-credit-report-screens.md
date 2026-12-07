---
id: d02-credit-report-screens
status: pending
depends_on: [d01-bureau, c07-appraiser-desk]
touches:
  - src/los/web/routes/applications.py
  - src/los/web/templates/applications/show.html
  - src/los/web/templates/applications/credit_reports.html
  - tests/web/test_credit_reports.py
  - tests/web/test_text_applications.py
  - data/reference/system_tables.d/d02-credit-report-screens.csv
  - tests/api/operation_roles.d/d02-credit-report-screens.csv
lane: app-screens
gate: python3 scripts/dev.py test tests/web && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Show the credit reports of a party, and let a user get one from the simulated bureau

## The finding (F-17, medium)

Read `plans/role-pilot/reference/findings.md`, row F-17. No screen shows a credit score. The form "Add: credit report" asks the user to type the report.

## Read first

- `plans/role-pilot/reference/screen-standard.md` and `plans/role-pilot/reference/decisions.md`, D-3.
- The record of step `d01-bureau` (the operations `credit_reports.pull` and `credit_reports.list`).
- `src/los/web/routes/applications.py` (the child links of a party) and `src/los/web/templates/applications/show.html`.

## Change

- Write the tests first.
- In the row of a party that is an individual, replace the link "Credit report" with a link "Credit reports" to a new page.
- The new page lists the reports of the party: the bureau with the word "(fictional)", the date, the permissible purpose, each score with its range and its key factors, and if the report was used in a decision or in the pricing.
- A form "Get a credit report" on that page asks for the permissible purpose and calls `credit_reports.pull`. It shows only to a role that may call the operation. The page says in one sentence that the bureau is a simulator and how the tax ID sets the score.
- Keep a way to record a report from another source by hand, as a link "Record a report by hand" to the form that exists. Its default source must not be "Stated by the applicant".
- Add the pages to the text test.

## Do not change

- Files outside `touches`. The `gate` command.

## Done when

- A test proves that a loan officer gets a report on the screen and sees the score.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
