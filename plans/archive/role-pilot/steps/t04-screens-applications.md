---
id: t04-screens-applications
status: done
depends_on: [t03-screen-helpers, c04-application-number]
touches:
  - src/los/web/templates/applications
  - src/los/web/routes/applications.py
  - src/los/web/static/applications.css
  - src/los/operations/applications.py
  - tests/api/test_applications.py
  - tests/web/test_applications.py
  - tests/web/test_text_applications.py
  - data/reference/system_tables.d/t04-screens-applications.csv
  - tests/api/operation_roles.d/t04-screens-applications.csv
lane: app-screens
gate: python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_terms.py src/los/web/templates/applications && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T00:17:21Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Apply the screen standard to the application screens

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
- The list of applications shows the application number, the principal applicant, the status label, the amount, the assigned loan officer, the next legal deadline with its name, and the count of open tasks. Add a filter by status, a filter "My applications" and a search by number or name. The operation `applications.list` has the filters of steps `c03-assignment` and `c04-application-number`; add a filter by name to the operation if it has none.
- The panel "Conditions before closing" shows the states of step `b04-conditions-applicability` with words: "Does not apply", "Not determined yet", "Open", "Met", "Waived".
- The determinations panel shows the name of each rule, the outcome after an override, and the outcome of the rule when an override changed it.
- An application in a final status shows no act that changes it.

## Do not change

- What an act does. The operations (but the files of `touches`). Templates of another area. Files outside `touches`. The `gate` command.

## Done when

- The text test of the area passes for each page of the area.
- `python3 scripts/check_terms.py` finds no forbidden word in the template folders of the area.
- The gate passes.

## Record

Date: 2026-12-07. Gate: `python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_terms.py src/los/web/templates/applications && python3 scripts/check_api_parity.py && python3 scripts/dev.py check`. Result: passed (0 term problems, 0 parity problems, lint clean).

What later steps need:

- `applications.list` has the new query `q`: a part of the application number or of the principal applicant name. `next_deadline` has `title`. `applications.get` has `is_final`.
- The list page has the form fields `status`, `mine` and `q`.
- The filters `plain` (stored text and catalog text in screen words) and `words` (a code with no code set) are in `src/los/web/routes/applications.py`. They work in each template.
- A valuation card has the HTML ID `valuation-<id>`. The heading does not show the ID.
- An application in a final status shows no act. The "Applications" entry is not in the navigation of the Appraiser.
- The text test of the area is `tests/web/test_text_applications.py`.

Open points (the files are not in `touches`):

- `src/los/api/openapi.py` does not list `q` for `applications.list`. Add it before step `v02-sync-and-walk` makes `docs/openapi.json`.
- `tests/web/test_closing.py` expects the closing path on the overview of a Loan Officer. That role cannot open the closing screen. The panel shows text that is not active, and holds the path in `data-page`, which is not a link. A later step can change the test and remove `data-page`.
- `data/reference/terms.csv` has no exception for "state" as one of the United States. The `plain` filter changes the catalog wording, for example the label "State" shows as "One of the United States". Add the exception and remove these replacements. The other replacements in the filter need a correction of the source text (catalog, rules, deadline titles).
- `names.resolve` gives some long specification titles that are cut or hold a review mark, for example for AR-14 and EV-01.

## Resume notes

(none)
