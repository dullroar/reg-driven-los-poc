---
id: t07-screens-compliance
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-08T06:11:40Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Apply the screen standard to the determination, event, task, fee and notice screens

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

Date: 2026-12-07. Gate, run as four commands: `python3 scripts/dev.py test tests/web tests/api` (passed), `python3 scripts/check_terms.py src/los/web/templates/compliance src/los/web/templates/notices` (0 problems), `python3 scripts/check_api_parity.py` (0 problems), `python3 scripts/dev.py check` (passed, 2826 tests).

What later steps need:

- The macros `requirement(spec_id)` and `notice(notice_id, title)` are in `templates/compliance/_macros.html`. Import them `with context`.
- The button of the override form is now "Request an override".
- A user who cannot approve an override sees no approval form. The user who asked for it sees none too.
- The determination, fee and override acts do not show on an application with a final status. A task can still be closed and a notice can still be sent, because the product permits it.
- The preview of a notice that a control refuses now answers 409, not 403. A 403 stays for a refusal by role. The API did not change.
- The table "Facts that the rule read" now shows the value of each fact. Before, it showed the number of the fact version.
- The text of a notice (preview and sent) and its fingerprint have `data-raw`. The screen standard does not apply to the text of a notice.

Limits (each one needs a file outside `touches`):

- No operation gives the outcomes that a rule can give. The override form offers each outcome that a determination of that rule has on any application. An outcome that no application has is not in the list. The page reads the determinations of each application, so it gets slower as the number of applications grows.
- No code set holds the delivery methods. Their labels stay in one list in `routes/notices.py`. A second list is in `routes/decision.py` and a third in `compliance_file/show.html`.
- No operation gives the name of an event type that has no requirement ID. The events page shows its code as words.
- No data file gives a label for a parameter. The determination page shows the name of the parameter as words, for example "Rural home portfolio cap pct".
- `N-08-LE` and `N-08-CD` have no ID in the specification. The screens name them and link to the trace page of `N-08`.
- The routes of this area use `plain`, `words` and `_known_names` of `routes/applications.py`.

## Resume notes

(none)
