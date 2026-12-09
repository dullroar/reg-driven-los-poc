---
id: c04-application-number
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-07T22:23:44Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Give each application a number that a person can read

## The finding (F-12, medium)

Read `plans/archive/role-pilot/reference/findings.md`, row F-12. An application that a user makes has a 32-character ID. A person cannot read it to a customer or find it in a list.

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

Date: 2026-12-07. State: the gate passes.

Results of the gate commands:

- `python3 scripts/dev.py test tests/api tests/services tests/test_catalog.py`: 457 passed.
- `python3 scripts/dev.py check`: lint passed, 2230 tests passed.
- `python3 test-cases/run.py`: 23 of 23 cases passed.
- `check_catalog.py`, `check_parameters.py`, `check_issues.py` and `check_api_parity.py`: 0 problems.
- `python3 scripts/check_context.py`: passed.

Decisions that later steps need:

- The attribute is `application.application_number`. `applications.create` sets it. A user cannot record it.
- `load_seed` numbers the applications of the seed, in its transaction. A read writes no data.
- `@after_seed` in `src/los/db/loader.py` registers a function `(conn, store)` for the load of the seed. The module must be imported before the load. `los load` and `all_operations()` import it. A test that calls `load_seed` and needs the numbers must import `los.services.intake` or run discovery.
- A database that was loaded before this step gets no numbers at start. Load it again (`los load --reset`).
- No new table and no new operation.

## Resume notes

The notes below are history. Nothing remains to do.

Date: 2026-12-07. State: blocked. The change is written and committed. The gate fails on 3 tests in files that are not in `touches`.

### Results

- `python3 scripts/dev.py check`: lint passed. 2224 tests passed, 3 failed.
- `python3 test-cases/run.py` (23 of 23), `check_catalog.py`, `check_parameters.py`, `check_issues.py` and `check_api_parity.py`: passed.

### The 3 failures

1. `tests/api/test_names.py::test_an_application_shows_its_principal_applicant` expects `Rowan Meadowbrook`. The text is now `A-2027-0001 Rowan Meadowbrook`.
2. `tests/api/test_names.py::test_an_application_with_no_party_has_a_text` expects `Application with no applicant`. The text of a new application is now its number, `A-2027-0002`.

   `src/los/operations/names.py` (step t03) already puts the number before the name. Thus the two new texts are correct, and the two tests are old.

3. `tests/api/test_reports.py::test_retention_report_deletes_nothing` counts the facts before and after a read. The count goes from 35 to 36. The cause is the design of this step: `number_applications` in `intake.py` runs at the first start of the runtime, which here is that read. The seed loader is not in `touches`, so a start-up hook was the only place.

### Decision that is necessary (orchestrator)

Add these files to `touches`. No pending step names them.

- `tests/api/test_names.py`: change the two expected texts as shown above.
- `src/los/db/loader.py`: number the seed applications in `load_seed`. This is the "first load" of the step text, and then a read never writes data.

How to do the loader change: the database layer must not import the services. Add a registry for functions that run after the seed rows, as `reference_loader` does for reference files. `load_seed` calls them in its transaction. Register the numbering from `intake.py` in place of `@on_startup`. The function then needs the connection and the fact store, not a `Runtime`. Update `test_an_application_with_no_number_gets_one_once` in `tests/services/test_intake.py`, and the comment about the first start in `tests/api/test_application_number.py`. Change "when the product first opens the database" in the issue file to "at the load of the seed". Failure 3 then goes away with no change to `test_reports.py`.

If the start-up hook must stay, add `tests/api/test_reports.py` to `touches` in place of the loader, and make one read before the first count. This is not the recommended way: a `GET` of a user who can only read would still cause a write at the first start.

If the driver starts this step again from the plan head, keep this branch or copy these notes first.

### Other notes

- No new table and no new operation. Thus the step needs no file in `system_tables.d` or `operation_roles.d`.
- The "Record" section waits for a gate that passes.

### Orchestrator decision, 2026-12-07 (after attempt 1)

Take the recommended way. `tests/api/test_names.py`, `src/los/db/loader.py` and `tests/db/test_loader.py` are now in `touches`.

1. Number the seed applications at the load of the seed, in the transaction of `load_seed`, through a registry of functions that run after the seed rows (the database layer imports no service). Register the numbering from `intake.py` and remove the `@on_startup` hook. A read must never write data, also not the first read of a user who can only read. Prove it with a test in `tests/db/test_loader.py` or `tests/services/test_intake.py`.
2. Change the two expected texts in `tests/api/test_names.py` as attempt 1 wrote above.
3. Do not change `tests/api/test_reports.py`: its count must stay equal before and after a read.
4. Update the test and the comment that attempt 1 named, and the issue file text ("at the load of the seed"). Then run the gate.
