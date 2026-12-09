---
id: t05-screens-decision
status: done
depends_on: [t03-screen-helpers]
touches:
  - src/los/web/templates/decision
  - src/los/web/routes/decision.py
  - src/los/web/static/decision.css
  - tests/web/test_decision.py
  - tests/web/test_text_decision.py
  - data/reference/system_tables.d/t05-screens-decision.csv
  - tests/api/operation_roles.d/t05-screens-decision.csv
lane: none
gate: python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_terms.py src/los/web/templates/decision && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T02:50:15Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Apply the screen standard to the decision screens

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
- The form of a compensating control lets the user choose the users and the request from lists. It does not ask the user to type an ID.
- The part "Decision on file" shows who decided, by display name, and the authority, in words.
- Each gate shows its name in words before its ID, for example "Check before the decision (G-03)".

## Do not change

- What an act does. The operations (but the files of `touches`). Templates of another area. Files outside `touches`. The `gate` command.

## Done when

- The text test of the area passes for each page of the area.
- `python3 scripts/check_terms.py` finds no forbidden word in the template folders of the area.
- The gate passes.

## Record

Date: 2026-12-07. Gate: `python3 scripts/dev.py test tests/web tests/api && python3 scripts/check_terms.py src/los/web/templates/decision && python3 scripts/check_api_parity.py && python3 scripts/dev.py check`. Result: passed (886 web and API tests, 0 term problems, 0 parity problems, lint clean, 2739 tests in all).

The step is not complete. See "Resume notes".

What later steps need:

- The decision screen is open to the Credit Analyst, the Approver, the Loan Officer, the Customer Service Representative, the Compliance Specialist and the Examiner. This closes the gap that the record of step `c02-operation-roles` names. Each act shows only to a role that may do it.
- The heading "Decision on file" is now "Recorded decision". The glossary does not allow the word "file" in this sense.
- The monitoring line is now "Monitoring information is held apart from the credit decision."
- The macro `gate_list` of `decision/macros.html` shows each blocker with its rule and citation, with no code. The route gives it `rule_name` and `citation`. The old macro `blockers` did not change, because `tests/web/test_closing.py` expects the codes. Step `t06-screens-closing` can move the closing screens to the new form and then remove `blockers`.
- The form fields `accrual_basis` and `payment_frequency` of the terms are now lists. Their `id` and `name` did not change.
- `first_users` is now a list from which the user can select more than one user. `second_user` is a list.
- The route has the constant `WORDING`. It changes stored text that uses a word that the glossary does not allow, for example one label of `DenialReason`. A correction of the source text can remove it.

## Resume notes

Two items need files that are not in `touches`.

1. **The list of requests for a compensating control.** The step asks that the user chooses the request from a list. No operation gives the requests of an application. `decisions.record_compensating_control` writes no event and no task. Thus the screen cannot make the list.
   - Needed in `touches`: `src/los/operations/decisions.py` and `tests/api/test_decisions.py`.
   - Needed work: a `GET` operation that gives the pending requests of one application (request, duty pair, reason, users, requester). Add its roles to `tests/api/operation_roles.d/t05-screens-decision.csv`. Then replace the hidden field `request_id` of the template with a list.
   - What the screen does now: the user types no ID. After the request, the address of the page holds the request (`?control_request=`). The requester sends that link to a Compliance Specialist. A user who has no link cannot approve the request on the screen.
2. **The link to the decision screen.** `src/los/web/templates/applications/panels/40_decision.html` shows the link only when the user may record a decision. It says that only the Credit Analyst and the Approver can open the screen. That is not correct now.
   - Needed in `touches`: that template.
   - Needed work: show the link to the six roles of `ROLES` in `src/los/web/routes/decision.py`, and remove the old sentence. Without the link, a Loan Officer must type the address to record the answer of the applicant.
