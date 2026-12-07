---
id: t07-screens-compliance
status: pending
depends_on: [t03-screen-helpers]
touches:
  - src/los/web/templates/compliance
  - src/los/web/templates/notices
  - src/los/web/routes/compliance.py
  - src/los/web/routes/notices.py
  - src/los/web/static/compliance.css
  - tests/web/test_compliance.py
  - tests/web/test_notices.py
  - tests/web/test_text_compliance.py
  - data/reference/system_tables.d/t07-screens-compliance.csv
  - tests/api/operation_roles.d/t07-screens-compliance.csv
lane: none
gate: python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_terms.py src/los/web/templates/compliance src/los/web/templates/notices && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Apply the screen standard to the determination, event, task, fee and notice screens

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
- The form of an override lets the user choose the new outcome from the outcomes that the rule can give. It does not ask the user to type a code. If no operation gives the outcomes of a rule, show the outcomes that are on file for that rule and write the limit in the record.
- The events page shows the name of each event type and the display name of the user.
- The labels of the fee types and of the delivery methods come from their code sets. Remove the copies in the route modules.
- A sent notice has the title "Sent notice", with the name of the notice.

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
