---
id: d02-credit-report-screens
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-08T04:44:55Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Show the credit reports of a party, and let a user get one from the simulated bureau

## The finding (F-17, medium)

Read `plans/archive/role-pilot/reference/findings.md`, row F-17. No screen shows a credit score. The form "Add: credit report" asks the user to type the report.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md` and `plans/archive/role-pilot/reference/decisions.md`, D-3.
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

2026-12-07. The gate passes.

- Command: the `gate` command of this file, after `python3 scripts/dev.py fmt`.
- Result: 406 tests of `tests/web` pass. `check_api_parity` finds 0 problems. `python3 scripts/dev.py check` passes with 2800 tests.
- The step added no operation, no table and no column. Thus it has no file in `data/reference/system_tables.d/` or `tests/api/operation_roles.d/`.

Decisions that later steps need:

- The page is `/applications/{application_id}/parties/{party_id}/credit-reports`. In the parties table, the link "Credit reports" is in the column "Credit". Each role that can call `credit_reports.list` sees it, also on a final application.
- The form "Get a credit report" and the link "Record a report by hand" do not show on a final application.
- A party that is a legal entity keeps the link "Credit report" in the column "Add". It has no link to the new page.
- The form by hand has the default source "From a third party". After a save, it goes back to the credit reports page. It records a report with no score, as before.
- A screen adds "(fictional)" only to a bureau name that is a value of the parameter `credit_bureau_name`. A name that a user typed gets no mark.
- One key factor says "recent requests for the credit report". The glossary does not permit "requests", so the new page shows "recent inquiries about the credit report". The stored fact and the file `data/reference/credit_bureau_factors.csv` do not change. Other screens and the notices can still show the stored words. A later step can change the text in that file.

## Resume notes

(none)
