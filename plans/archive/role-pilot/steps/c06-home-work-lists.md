---
id: c06-home-work-lists
status: done
depends_on: [c05-work-lists, t03-screen-helpers]
touches:
  - src/los/web/routes/home.py
  - src/los/web/templates/home
  - src/los/web/static/home.css
  - tests/web/test_home.py
  - tests/web/test_text_home.py
  - data/reference/system_tables.d/c06-home-work-lists.csv
  - tests/api/operation_roles.d/c06-home-work-lists.csv
lane: none
gate: python3 scripts/dev.py test tests/web && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T23:37:47Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Show the work lists of the user on the home page

## Why

After sign-in, each role sees the same list of pages (finding F-15). The home page must show the work of the user: "these are your open applications".

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`.
- The record of step `c05-work-lists` (the operation `worklists.mine`) and of step `t03-screen-helpers` (the filters, the helper for the compliance marks, the helper for the text test).
- `src/los/web/routes/home.py`, `src/los/web/templates/home/index.html`.

## Change

- Write the tests first, in `tests/web/test_home.py`, and the text test in `tests/web/test_text_home.py` with the helper of step `t03-screen-helpers`.
- The home page shows one table for each section of `worklists.mine`. Each row links to the application. The compliance mark is a shape with a text (the standard, part 5).
- Above the tables: the name and the role label of the user, and a link to the job aid of the role (`/help`, made by step `h01-start-page`; write the link so that the page works when that step is not done yet).
- When a section has no row, say so in one sentence: "You have no open application."
- Keep the list of pages below the tables, with a title "Other pages".
- The appraiser sees no link to the applications list.

## Do not change

- The sign-in page (step `h01-start-page`). Files outside `touches`. The `gate` command.

## Done when

- A test for each of the six job roles proves the tables of the home page.
- The gate passes.

## Record

Gate, 2026-12-07:
`python3 scripts/dev.py test tests/web && python3 scripts/check_api_parity.py && python3 scripts/dev.py check`

Result: passed. `tests/web`: 230 tests pass. `check_api_parity`: 0 problems. `check`: lint passes, 2569 tests pass.

The step adds no operation, no table and no column. Thus it has no file in `operation_roles.d` or `system_tables.d`.

Decisions that later steps need:

- The home page has one `section` element for each section of `worklists.mine`, with `class="work"` and `data-section`. Each row has `data-application`.
- The link to the job aid is `/help`. It gives 404 until step `h01-start-page` makes the page.
- A row links to the application only when the role can read the application. Thus a row of the appraiser has no link. The appraiser desk of step `c07-appraiser-desk` is not linked from the rows. A later step can add that link.
- The home page removes "Applications" from its header for a user who cannot list the applications. The header of other pages still shows it to the appraiser. The fix is in the `NAV` entry of `src/los/web/routes/applications.py`, which is in `touches` of `c07-appraiser-desk`.
- `src/los/web/routes/home.py` changes some words for the screen standard: the description of the approver section, and the titles of DL-11 and DL-25. The sources are outside `touches` (`src/los/reports/worklists.py` and the deadline rules). Step `k01-walk-findings` can move the words to the sources.

## Resume notes

(none)
