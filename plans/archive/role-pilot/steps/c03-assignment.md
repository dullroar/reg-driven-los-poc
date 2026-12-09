---
id: c03-assignment
status: done
depends_on: [c02-operation-roles]
touches:
  - data/reference/attributes.d/c03-assignment.csv
  - src/los/operations/applications.py
  - src/los/services/intake.py
  - tests/api/test_assignment.py
  - tests/api/test_applications.py
  - tests/services/test_intake.py
  - tests/test_catalog.py
  - docs/spec/deferred.csv
  - docs/spec/issues/c03-assignment.md
  - data/reference/system_tables.d/c03-assignment.csv
  - tests/api/operation_roles.d/c03-assignment.csv
lane: none
gate: python3 scripts/dev.py test tests/api tests/services tests/test_catalog.py && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T21:19:28Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Record the loan officer and the customer service representative of an application

## The finding (F-22, medium)

Read `plans/archive/role-pilot/reference/findings.md`, row F-22. An application has no assigned officer. Requirement 028 (originating institution, branch, loan officer and approver) is in `docs/spec/deferred.csv`. The list of applications filters by status only. A loan officer cannot see "my open applications".

## Read first

- Specification Part I, requirement 028, and section 3 for the entity `application`.
- `data/reference/attributes.csv` (the rows of `application`) and one file in `data/reference/attributes.d/` for the form.
- `src/los/operations/applications.py` (`applications.create`, `applications.list`) and `src/los/services/intake.py`.

## Change

- Write the tests first.
- Add two attributes of `application` in `data/reference/attributes.d/c03-assignment.csv`: `assigned_officer_user_id` and `assigned_csr_user_id`, with the requirement ID 028, labels and help text.
- `applications.create` sets `assigned_officer_user_id` to the acting user when that user is a loan officer. When a customer service representative makes the application, it sets `assigned_csr_user_id`, and the officer is not set.
- Add the operation `applications.assign` (`POST`, roles `loan_officer`, `customer_service_rep`, `compliance`): it sets one or both users. It refuses a user who does not have the right role. It records the change as a fact with a reason, as each fact change.
- `applications.list` takes the new filters `assigned_to` (a user ID, or `me`) and `open` (`true` gives each application that has no final status). It gives the display names of the two users in each row.
- Requirement 028 has parts that stay not built: the branch and the organization model. Change its row in `docs/spec/deferred.csv` to say what is built now and what is not, or remove the row if `python3 scripts/trace.py reqs --strict` then passes. Write the issue file with the reading that you built.

## Do not change

- The delegation rules (IC-1). The screens. Files outside `touches`. The `gate` command.

## Done when

- A test proves that two loan officers each see their own open applications with `assigned_to=me`.
- The gate passes.

## Record

State on 2026-12-07. The work is complete and the gate passes (attempt 2).

- `python3 scripts/dev.py test tests/api tests/services tests/test_catalog.py`: 406 tests pass.
- `python3 scripts/dev.py check`: lint passes, 2102 tests pass.
- These checks pass: `check_catalog.py`, `check_parameters.py`, `check_issues.py`, `check_api_parity.py`, `trace.py coverage --strict`, `trace.py reqs --strict`.
- The roles of `applications.assign` are in `tests/api/operation_roles.d/c03-assignment.csv`.

Decisions that later steps need:

- The new operation is `applications.assign`: `POST /applications/{application_id}/assignment`. Body: `assigned_officer_user_id`, `assigned_csr_user_id`, `change_reason`. A change of a user who is set needs `change_reason`. The first value needs none.
- `applications.list` rows have `assigned_officer_user_id`, `assigned_officer_name`, `assigned_csr_user_id` and `assigned_csr_name`. The filters are `assigned_to` (a user ID or `me`; officer or representative) and `open` (`true` removes each terminal state, which includes `denied`).
- A user with the roles loan officer and representative who takes an application is only the officer.
- `facts.record` refuses a change of the two assignment attributes. The check is in `decode_values`. A value that does not change passes.
- The generic fact edit screen shows the two attributes as text fields. A screen step (`t04`) can replace them with the assignment act. No screen calls `applications.assign` yet.
- The row 028 of `docs/spec/deferred.csv` stays. It now says what is built and what is not.
- No table or column is new. Thus there is no file in `data/reference/system_tables.d/`.

## Resume notes

No work remains. Attempt 2 did the orchestrator decision below, and the gate passes. The text of attempt 1 stays as history.

**Blocked (attempt 1, now resolved): one file that the step must change is not in `touches`.**

- Failed check: `tests/api/test_operation_roles.py::test_the_roles_are_those_of_the_matrix`.
- Cause: the test holds the exact list of `POST` operations and their roles (`POST_ROLES`). The step adds the operation `applications.assign`. Thus each correct form of this step fails the test until the list has the new operation.
- Necessary decision (orchestrator): add `tests/api/test_operation_roles.py` to `touches`.
- Then add this one entry to `POST_ROLES` in that file, and run the gate:
  `"applications.assign": (LO, CSR, CO),`
- No other work remains. Keep the commit of this branch: do not do the work again.
- `plans/archive/role-pilot/reference/role-matrix.md` does not name `applications.assign`. The roles come from the text of this step. The owner of the matrix can add the row.

### Orchestrator decision, 2026-12-07 (after attempt 1)

Do not add `tests/api/test_operation_roles.py` to this step. The test now also reads `tests/api/operation_roles.d/*.csv`, so that steps in parallel do not change one shared file (see the `README.md` there). This step has its own file in `touches`: create `tests/api/operation_roles.d/c03-assignment.csv` with the header `method,operation,roles` and this row: `POST,applications.assign,loan_officer customer_service_rep compliance`. Then run the gate. The rest of the work of attempt 1 stays.
