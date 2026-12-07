---
id: c04-application-number
status: pending
depends_on: [c03-assignment]
touches:
  - data/reference/attributes.d/c04-application-number.csv
  - src/los/operations/applications.py
  - src/los/services/intake.py
  - tests/api/test_application_number.py
  - tests/api/test_applications.py
  - tests/services/test_intake.py
  - tests/test_catalog.py
  - docs/spec/issues/c04-application-number.md
  - data/reference/system_tables.d/c04-application-number.csv
  - tests/api/operation_roles.d/c04-application-number.csv
  - tests/api/test_names.py
  - src/los/db/loader.py
  - tests/db/test_loader.py
lane: none
gate: python3 scripts/dev.py test tests/api tests/services tests/test_catalog.py && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Give each application a number that a person can read

## The finding (F-12, medium)

Read `plans/role-pilot/reference/findings.md`, row F-12. An application that a user makes has a 32-character ID. A person cannot read it to a customer or find it in a list.

## Read first

- Specification Part I, requirement 001 (unique application identifier).
- `src/los/services/intake.py` (how an application gets its ID) and `src/los/operations/applications.py` (`applications.list`, `applications.get`).

## Change

- Write the tests first.
- Add the attribute `application.application_number` (requirement 001) in `data/reference/attributes.d/c04-application-number.csv`. It is a derived value: the product sets it, and a user cannot change it.
- The form is `A-<year>-<four digits>`, for example `A-2027-0012`. The year is the year of the clock at the time of the application. The number counts up from 0001 in each year. Find the next number from the numbers on file: do not add a table.
- The ID of an application does not change. Each address and each operation still takes the ID.
- `applications.create` sets the number. An application of the seed that has no number gets one at the first load, in the order of the application IDs, so that the same seed always gives the same numbers.
- `applications.list` and `applications.get` give the number. `applications.list` takes a filter `number`.
- Two applications never get the same number. Prove it with a test that makes many applications.

## Do not change

- The ID of an application. The screens. Files outside `touches`. The `gate` command.

## Done when

- Each application has a number of the form `A-2027-0001`, and a load of the same seed gives the same numbers.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
