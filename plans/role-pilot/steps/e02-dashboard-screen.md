---
id: e02-dashboard-screen
status: pending
depends_on: [e01-regime-status, t03-screen-helpers]
touches:
  - src/los/web/routes/dashboard.py
  - src/los/web/templates/dashboard
  - src/los/web/static/dashboard.css
  - tests/web/test_dashboard.py
  - tests/web/test_text_dashboard.py
  - data/reference/system_tables.d/e02-dashboard-screen.csv
  - tests/api/operation_roles.d/e02-dashboard-screen.csv
  - tests/web/test_screen_helpers.py
lane: none
gate: python3 scripts/dev.py test tests/web && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Show the compliance dashboard: one row for each application, one mark for each regime

## Why

The compliance specialist must see at once which applications are out of compliance in one regime or more. The examiner must see the same page and change nothing.

## Read first

- `plans/role-pilot/reference/screen-standard.md`, part 5, and `plans/role-pilot/reference/decisions.md`, D-5.
- The record of step `e01-regime-status` (the operations `regimes.dashboard` and `regimes.status`) and of step `t03-screen-helpers` (the macro of the marks).
- One small route module, for example `src/los/web/routes/reports.py`, for the form of a module with `router` and `NAV`.

## Change

- Write the tests first.
- Add the page `/compliance/dashboard` with a `NAV` entry "Compliance dashboard" for each role that may call `regimes.dashboard`.
- One row for each application: the application number as a link, the principal applicant, the status, the assigned loan officer, then one cell for each regime in the order of `regimes.csv`. A cell holds the mark: the shape, the colour and a text that a screen reader reads. The column head is the short label of the regime, with the full label as a title.
- A cell with a red or yellow mark is a link to the reasons. Until step `e03-compliance-file` is done, the link goes to a part of this page that lists the reasons of that application.
- Above the table: a legend of the four marks, and one switch with two values: "Applications with a problem" (a red or a yellow mark in one regime or more) and "All applications". The first value is on at the first visit.
- Keep the page simple. It is one table. Do not add other filters, counts, charts or sort controls. The owner asked for one line for each application and one mark for each regime.
- The table stays readable at a width of 1200 pixels with 13 regimes. Use short labels in the column heads.
- Add the page to the text test.

## Do not change

- Files outside `touches`. The `gate` command.

## Done when

- A test proves one row for each application and the four marks, as the compliance user and as the examiner.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
