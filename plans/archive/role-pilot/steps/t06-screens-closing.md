---
id: t06-screens-closing
status: done
depends_on: [t03-screen-helpers, d06-score-notices]
touches:
  - src/los/web/templates/closing
  - src/los/web/routes/closing.py
  - tests/web/test_closing.py
  - tests/web/test_text_closing.py
  - data/reference/system_tables.d/t06-screens-closing.csv
  - tests/api/operation_roles.d/t06-screens-closing.csv
lane: none
gate: python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_terms.py src/los/web/templates/closing && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T03:29:44Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Apply the screen standard to the closing, disbursement and booking screens

## The findings (F-07, F-11, F-12, F-19)

Read `plans/archive/role-pilot/reference/findings.md`, rows F-07, F-11, F-12 and F-19. This step applies the standard to the screens of one area.

## Read first

- `plans/archive/role-pilot/reference/screen-standard.md`, parts 2 to 5.
- The record of step `t03-screen-helpers`: the filters, `can`, the macro of the marks, the helper `tests/web/screen_text.py`.
- The templates and the route modules in `touches`.

## Change

- Write the text test first, in the new test file of `touches`. For each page of the area, sign in as a role that may open it, on a database that holds an application in each state (use the fixtures of `tests/web/conftest.py`; add a fixture when one is missing). The test passes when the helper of `tests/web/screen_text.py` finds no problem.
- Change each template of the area:
  - Each code value shows its label. Each user shows the display name. Each party, collateral, credit request and loan shows a name. An application shows its number and its principal applicant.
  - Each amount, rate, date and time uses its filter. No value shows as `None` or as an empty place.
  - Each ID of the specification shows with its name. Each obligation class shows in words.
  - One term for one thing, as the glossary says. Use "status", not "state". Use "outcome" for the value of a determination.
  - An act (a button, a form, a link to a form) shows only when `can` is true for its operation and the status of the application allows the act. Where the standard asks for it, show the reason in one sentence.
  - No link leads a role to a page that answers Error 403.
- Keep each `id` and `name` of a form field. The tests and the job aid walks use them.
- If a page needs a value that no operation gives, do not read the database from the screen. Use `names.resolve`. If that is not enough, write the need under "Resume notes".
- The booking page shows the act "Book the loan" only to a role that `loans.book` names (the closer, after step `c02-operation-roles`).
- A disbursement shows who authorized it and who released it, by display name, and says in one sentence why one user cannot do both acts (gate G-06).

## Do not change

- What an act does. The operations (but the files of `touches`). Templates of another area. Files outside `touches`. The `gate` command.

## Done when

- The text test of the area passes for each page of the area.
- `python3 scripts/check_terms.py` finds no forbidden word in the template folders of the area.
- The gate passes.

## Record

Date: 2026-12-07. Gate: `python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_terms.py src/los/web/templates/closing && python3 scripts/check_api_parity.py && python3 scripts/dev.py check`. Result: passed.

- 861 web and API tests passed. `check_terms.py` found 0 problems in 5 templates. `check_api_parity.py` found 0 problems.
- `dev.py check` passed: lint clean and 2714 tests. It ran as a separate command, because the whole gate takes more than 10 minutes.

No operation, table or role changed. Thus the two CSV files in `touches` were not necessary.

What later steps need:

- The origination snapshot page no longer shows the stored JSON, because the JSON holds codes and IDs. It shows the loan, the terms, the parties, the collateral and the determinations as text. The operation `loans.snapshot` still gives the complete record. The link text is "Origination snapshot".
- A disbursement shows "Status", with the value "Authorized" or "Released".
- The fields "Accrual basis" and "Payment frequency" are now lists. Their `id` and `name` did not change. A job aid walk must select a value.
- Acts and statuses: the executed terms in "Approved" or "Closing preparation"; consummation in "Closing preparation"; a disbursement in "Consummated" or "Funded"; booking in "Funded".
- The gate and error texts of the workflow hold IDs and codes. `src/los/web/routes/closing.py` puts them in the words of the screen, by the blocker code. A change to such a text or code needs a check of that module.
- `tests/web/test_closing.py` now expects the new words.

Open points, outside `touches`:

- `names.resolve` gives the name of AR-14 with a part of its review mark ("YBS [V for ..."). The closing screens cut the name at " [". Another screen that shows this name needs the same repair, or `names._short_title` needs it.
- The panel `applications/panels/50_closing.html` did not change.

## Resume notes

Orchestrator, 2026-12-07: the work of attempt 1 is complete. The driver's gate run passed the web and API tests, `check_terms` and `check_api_parity`, then hit the old 30-minute gate limit in the second full test run. The limit is now 60 minutes. Do not do the work again: run the gate once, write the result in "Record", and commit.

Attempt 2, 2026-12-07: nothing remains. Each part of the gate ran again, as a separate command, and passed: 861 web and API tests (9 minutes), `check_terms.py` (5 templates, 0 problems), `check_api_parity.py` (0 problems) and `dev.py check` (2714 tests, 10 minutes).
