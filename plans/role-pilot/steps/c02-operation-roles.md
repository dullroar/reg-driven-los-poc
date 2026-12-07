---
id: c02-operation-roles
status: pending
depends_on: [c01-roles]
touches:
  - src/los/operations
  - src/los/monitoring.py
  - tests
  - test-cases/flows.py
  - test-cases/cases.py
  - test-cases/harness.py
  - docs/spec/issues/c02-operation-roles.md
  - data/reference/system_tables.d/c02-operation-roles.csv
lane: none
gate: python3 scripts/dev.py test tests/api tests/operations tests/web && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Give each operation that changes data its roles

## The finding (F-08, high)

Read `plans/role-pilot/reference/findings.md`, row F-08. Of 104 operations, 69 name no role. Each signed-in user can book a loan (`loans.book`), complete a valuation, change a fact or send a notice.

## Read first

- `plans/role-pilot/reference/role-matrix.md`. It gives the roles of each operation. Follow it.
- Specification section 7.4, IC-1, IC-2, CD-2, MI-2.
- `src/los/operations/registry.py` (`@operation`, `roles=`), `src/los/controls.py`, `src/los/monitoring.py` (`READ_ROLE`).
- `test-cases/flows.py` and `test-cases/harness.py`: which user does each act in the system test.

## Change

- Write a test first, in a new file `tests/api/test_operation_roles.py`: each operation with the method `POST` names one role or more; the roles of each operation are equal to a table in the test that you copy from `role-matrix.md`; the examiner can call no `POST` operation; the appraiser can call only the operations that the matrix gives.
- Add the roles to each `@operation` as the matrix says. Keep the checks of the services (separation of duties, authority, the monitoring store). A role on an operation is an added check. It replaces no control.
- `valuations.complete`: the service lets only the appraiser who is the evaluator of the order complete a valuation of the kind `appraisal` or `valuation`. The link is the `party_id` of the user (step `c01-roles`). The loan officer and the customer service representative complete the other kinds.
- The examiner reads what the staff roles read, but not the values of the monitoring information. The access log records a refused attempt.
- Run the system test. Where a case fails only because the acting user has the wrong role now, change the acting user in `test-cases/`. Do not change an expected result. Name each such change in the record.
- Repair each test in `tests/` that fails for the same reason, in the same way.
- Write the issue file: `loans.book` and each other operation for which the specification names no role, with the role that you gave and the reason.

## Do not change

- The file `docs/api.md` (step `v02-sync-and-walk` makes it current). The expected results in `test-cases/`. The screens. Files outside `touches`. The `gate` command.

## Done when

- No `POST` operation is open to each user.
- All cases of the system test pass.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
