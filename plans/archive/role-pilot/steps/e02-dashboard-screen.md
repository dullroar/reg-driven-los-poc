---
id: e02-dashboard-screen
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-07T22:19:39Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Show the compliance dashboard: one row for each application, one mark for each regime

## Why

The compliance specialist must see at once which applications are out of compliance in one regime or more. The examiner must see the same page and change nothing.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, part 5, and `plans/archive/role-pilot/reference/decisions.md`, D-5.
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

2026-12-07. Command: `python3 scripts/dev.py test tests/web && python3 scripts/check_api_parity.py && python3 scripts/dev.py check`. Result: pass. The web tests gave 184 passed. The parity check gave 0 problems. The full check gave 2230 passed.

Decisions that later steps need:

- The page is `/compliance/dashboard`. The query `show=all` shows all applications. With no query, it shows the applications with a problem.
- The reasons are on the same page. The ID of each part is `reasons-<application_id>-<regime_id>`. Step `e03-compliance-file` can change the link of a cell to its page.
- A cell shows the shape only. The text of the mark stays in the page for a screen reader (`dashboard.css`).
- The two navigation tests in `tests/web/test_screen_helpers.py` do not pin the full list of entries. A new navigation entry does not break them.
- The step adds no table and no operation.

## Resume notes

No work remains. The notes below are the history of attempt 1. The orchestrator decision was applied on 2026-12-07.

2026-12-07. The work of this step is complete and committed. The gate does not pass. The cause is a file outside `touches`.

Failed check: `python3 scripts/dev.py check` gives 2 failed and 2228 passed. `python3 scripts/dev.py test tests/web` gives the same 2 failures. `python3 scripts/check_api_parity.py` gives 0 problems.

- `tests/web/test_screen_helpers.py::test_home_is_first_in_the_navigation`
- `tests/web/test_screen_helpers.py::test_a_number_in_a_nav_entry_gives_the_order`

The two tests compare the full list of navigation entries for `u-admin` and `u-officer`. This step must add the entry "Compliance dashboard" for each role that may call `regimes.dashboard`. These two users have such a role. Thus the lists of the tests are old.

Necessary decision: the orchestrator adds `tests/web/test_screen_helpers.py` to `touches`. No step in parallel may touch that file. Then make these two changes in the file:

1. In `test_home_is_first_in_the_navigation`, the list is `["Home", "Administration", "Applications", "Compliance dashboard", "Specification"]`.
2. In `test_a_number_in_a_nav_entry_gives_the_order`, the list is `["Home", "Early", "Applications", "Compliance dashboard", "Specification", "Late"]`.

Then run the gate. No other work remains.

Facts for the next agent and for later steps:

- The page is `/compliance/dashboard`. The query `show=all` shows all applications. With no query, it shows the applications with a problem.
- The reasons are on the same page. The ID of each part is `reasons-<application_id>-<regime_id>`. Step `e03-compliance-file` can change the link of a cell to its page.
- A cell shows the shape only. The text of the mark stays in the page for a screen reader (`dashboard.css`).
- A temporary browser check (not kept) measured the page at a width of 1200 pixels. The table did not scroll, and the header was on one line for the compliance user.
- The page shows the name of a credit request from `names.resolve`, because the `subject` of a reason holds an amount with no format.
- The step adds no table and no operation. Thus it has no CSV file in `system_tables.d` or `operation_roles.d`.

### Orchestrator decision, 2026-12-07 (after attempt 1)

`tests/web/test_screen_helpers.py` is now in `touches`. Do not only add "Compliance dashboard" to the two lists: later steps add more navigation entries (reports, the appraiser desk, help), and each would break these tests again. Change the two tests so that they prove their intent and do not pin the full list:

1. `test_home_is_first_in_the_navigation`: the first entry is "Home", and "Administration", "Applications", "Compliance dashboard" and "Specification" are among the entries of `u-admin`.
2. `test_a_number_in_a_nav_entry_gives_the_order`: the first entry is "Home", the second is "Early" (number 1) and the last is "Late" (number 900); "Applications" comes after "Early" and before "Late".

Keep the other tests of that file. In the tests of this step, prove that the entry "Compliance dashboard" shows for a role that may call `regimes.dashboard` and does not show for a role that may not (for example the appraiser). Then run the gate.
