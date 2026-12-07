---
id: c06-home-work-lists
status: pending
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
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Show the work lists of the user on the home page

## Why

After sign-in, each role sees the same list of pages (finding F-15). The home page must show the work of the user: "these are your open applications".

## Read first

- `plans/role-pilot/reference/screen-standard.md`.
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

(none yet)

## Resume notes

(none)
