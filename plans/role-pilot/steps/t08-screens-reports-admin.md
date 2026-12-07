---
id: t08-screens-reports-admin
status: pending
depends_on: [t03-screen-helpers]
touches:
  - src/los/web/templates/reports
  - src/los/web/templates/admin
  - src/los/web/templates/facts
  - src/los/web/templates/spec
  - src/los/web/routes/reports.py
  - src/los/web/routes/admin.py
  - src/los/web/routes/facts.py
  - src/los/web/routes/spec.py
  - src/los/web/static/admin.css
  - tests/web/test_reports.py
  - tests/web/test_admin.py
  - tests/web/test_spec_pages.py
  - tests/web/test_text_reports_admin.py
  - data/reference/system_tables.d/t08-screens-reports-admin.csv
  - tests/api/operation_roles.d/t08-screens-reports-admin.csv
lane: none
gate: python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_terms.py src/los/web/templates/reports src/los/web/templates/admin src/los/web/templates/facts && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Apply the screen standard to the report, administration, fact and specification screens

## The findings (F-07, F-11, F-12, F-19)

Read `plans/role-pilot/reference/findings.md`, rows F-07, F-11, F-12 and F-19. This step applies the standard to the screens of one area.

## Read first

- `plans/role-pilot/reference/screen-standard.md`, parts 2 to 5.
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
- The HMDA register shows a column head in words for each field, and the rows in a table that a person can read without a scroll to the side for the main fields. Put the other fields in a part that opens.
- The page of an entity shows the name of the entity in words in the title, the label of each attribute, the source and the verification status in words, and the user by display name.
- The requirement numbers beside a field show as "Requirement 171", with the link.
- The pages that show the specification, the trace and the list of operations hold technical names by design. Mark those parts with `data-raw` so that the text test does not check them.
- The administration pages show an act only to an administrator. The clock form says which date the demonstration data expects.

## Do not change

- What an act does. The operations (but the files of `touches`). Templates of another area. Files outside `touches`. The `gate` command.

## Done when

- The text test of the area passes for each page of the area.
- `python3 scripts/check_terms.py` finds no forbidden word in the template folders of the area.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
