---
id: c02-operation-roles
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-07T20:46:49Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Give each operation that changes data its roles

## The finding (F-08, high)

Read `plans/archive/role-pilot/reference/findings.md`, row F-08. Of 104 operations, 69 name no role. Each signed-in user can book a loan (`loans.book`), complete a valuation, change a fact or send a notice.

## Read first

- `plans/archive/role-pilot/reference/role-matrix.md`. It gives the roles of each operation. Follow it.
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

2026-12-07. The gate passes: `python3 scripts/dev.py test tests/api tests/operations tests/web` passes, `check_issues.py` and `check_api_parity.py` have 0 problems, `test-cases/run.py` passes 23 of 23 cases, `dev.py check` passes 2044 tests.

Decisions that later steps need:

- Each `POST` operation names its roles as a literal tuple. A new operation also goes into the table of `tests/api/test_operation_roles.py`.
- `reviews.committee_decision` is `approver` only. The matrix also gives `compliance`, but specification section 7.4 does not, and the specification wins.
- The limit on the reads of the appraiser is in `registry.py`. A user whose only role is `appraiser` reads `users.*`, `system.*`, `catalog.*` and the names in `APPRAISER_READS`. Step `c07-appraiser-desk` adds the operations of the desk to that set. `monitoring.get` is in the set so that the store refuses the read and logs it.
- The examiner is added to `underwriting.get`, `hmda.quarter` and `monitoring.access_log`. `hmda.quarter` gives a user without the role `compliance` no monitoring values. For an open quarter it refuses the user (403), because the preview reads the monitoring store. Steps `e04` and `j06` need this.
- The rule of `valuations.complete` is in `src/los/operations/valuations.py`, not in the service, because `src/los/services` is not in `touches`. A valuation with no kind counts as an appraisal. `facts.record` refuses `value`, `valuation_kind`, `completed_at` and `evaluator_party_id` of a valuation.
- `monitoring.py` needed no change.
- No new table or column. `docs/api.md` is for step `v02-sync-and-walk`.

Gaps on the screens (not changed in this step; for `t05-screens-decision` and the other screen steps):

- The decision screen admits only `underwriter` and `approver`. From it, they can no longer send the notice of action, record its receipt, record the answer of the applicant, or record a request for review or an evaluation. The approval of a compensating control (`compliance`) is not reachable from it.
- Two tests in `tests/web/test_decision.py` give a credit analyst the added role `compliance` to use these acts. Remove that when the screen is repaired.
- Other screens can show an act that the role can no longer do (step `t03-screen-helpers`).

Changes to the acting user or input in `test-cases/` (no expected result changed):

- `flows.py`: the evaluator of the appraisal is the party `inst-party-appraiser`, not a new party with the name from the data. `u-appraiser` completes the appraisal (was the officer).
- `flows.py`: `u-closer` books the loan (was the officer).
- `cases.py`: `u-uw1` relies on the appraisal, in two places (was the officer).
- `cases.py`: the officer sends N-01, in four places (was `u-appr1`).
- `cases.py`: `u-comp` schedules the committee, in two places (was the officer).
- `harness.py`: new constants `APPRAISER` and `APPRAISER_PARTY`.

Changes in `tests/`: the same changes of the acting user. `test_decisions.py`: only `compliance` approves a compensating control now, so the test uses one request for each way in which that user is a party. `test_reviews.py`: an approver is the decider in the test that refuses the decider.

## Resume notes

(none)
