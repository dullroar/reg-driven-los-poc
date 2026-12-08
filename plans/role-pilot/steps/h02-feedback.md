---
id: h02-feedback
status: pending
depends_on: [h01-start-page, c07-appraiser-desk]
touches:
  - src/los/db/schema/61_feedback.sql
  - src/los/services/feedback.py
  - src/los/operations/feedback.py
  - src/los/operations/registry.py
  - src/los/web/routes/feedback.py
  - src/los/web/templates/feedback
  - src/los/web/templates/base.html
  - tests/api/test_feedback.py
  - tests/api/test_operation_roles.py
  - tests/web/test_feedback.py
  - tests/web/test_text_feedback.py
  - tests/db/test_schema.py
  - data/reference/system_tables.d/h02-feedback.csv
  - tests/api/operation_roles.d/h02-feedback.csv
  - tests/api/test_roles.py
lane: none
gate: python3 scripts/dev.py test tests/api tests/web tests/db && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Let a tester write feedback on each page, and let the administrator get it as a file

## Why

The purpose of the pilot is to learn what is wrong or not clear. A tester who is not technical has no account on GitHub. The product must take the feedback at the place where the tester is.

This step is useful and not necessary (decision D-8).

## Read first

- `plans/role-pilot/reference/screen-standard.md`.
- The record of step `c01-roles`: the mark that lets a read-only role call one `POST` operation.
- One schema file in `src/los/db/schema/` and `src/los/db/schema.py` for how a table is made. `src/los/web/templates/base.html`.

## Change

- Write the tests first.
- Add a table `feedback` in `src/los/db/schema/61_feedback.sql`: an ID, the time of the computer, the demonstration time, the user, the roles of the user, the address of the page, the application if the page has one, and three texts: what the person did, what the person expected, what the product did. Add a kind: `problem`, `not clear`, `idea`.
- Add the operations `feedback.record` (`POST`, each role, with the mark that allows a read-only role) and `feedback.list` (`GET`, roles `administrator` and `compliance`).
- Each page has a link "Give feedback" in the footer. It opens a short form with the three texts and the kind. The form knows the page that the person came from. After the save, the person goes back to that page with the message "Thank you. Your feedback is recorded."
- Add a page that lists the feedback for the administrator, with a link "Download as a file". The file is CSV with a header line, in UTF-8.
- The form says in one sentence that the person must not type real personal data of a customer.
- Update the table of the role test (`tests/api/test_operation_roles.py`) for the one operation that the examiner may call.

## Do not change

- The rule that the examiner changes no data of a loan. Files outside `touches`. The `gate` command.

## Done when

- A test proves that the examiner records feedback and can call no other `POST` operation.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
