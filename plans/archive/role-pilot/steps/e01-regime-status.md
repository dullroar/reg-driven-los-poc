---
id: e01-regime-status
status: done
depends_on: [c02-operation-roles]
touches:
  - data/reference/regimes.csv
  - data/reference/regime_outcomes.csv
  - src/los/reports/regimes.py
  - src/los/operations/regimes.py
  - tests/reports/test_regimes.py
  - tests/api/test_regimes.py
  - docs/spec/issues/e01-regime-status.md
  - data/reference/system_tables.d/e01-regime-status.csv
  - tests/api/operation_roles.d/e01-regime-status.csv
lane: none
gate: python3 scripts/dev.py test tests/reports tests/api && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T21:05:20Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Compute the compliance mark of each regime of an application

## Why

The owner wants a compliance dashboard: one row for each loan, and for each regime a red, yellow or green mark, or a mark that says that the regime does not apply. No operation reads the determinations of more than one application today. This step makes the marks. Step `e02-dashboard-screen` shows them.

## Read first

- `plans/archive/role-pilot/reference/decisions.md`, D-5. It defines the four marks and the regimes. Follow it.
- Specification section 3.9 (the determination and DT-1), section 3.10 (the deadline record and its statuses), section 5 (the rules AR-01 to AR-19 and their outcomes), section 7.3 (the gates).
- Each module `src/los/rules/ar*.py`: the outcomes that the rule can give.
- `src/los/operations/determinations.py`, `src/los/operations/deadlines.py`, and the records of steps `b02-deadline-rows-once` to `b04-conditions-applicability`.
- `data/reference/notices.csv` and the code that reads it, as an example of a reference file that the product reads with no table.

## Change

- Write the tests first.
- Add `data/reference/regimes.csv` with the columns `regime_id,label,short_label,regulator,citation,rules,deadlines,sort_order`. Fill it from the table of D-5. Take the regulator and the citation from the specification. Where the specification does not name the regulator, write `to verify`.
- Add `data/reference/regime_outcomes.csv` with the columns `rule,outcome,applies`. `applies` is `Y` (the regime applies), `N` (it does not apply) or `Unknown` (`indeterminate`). It holds each outcome that each rule of a regime can give. A test reads the rule modules and fails when an outcome has no row.
- Write `src/los/reports/regimes.py`: a function that gives, for one application, the mark of each regime with its reasons. Follow D-5:
  - Read the outcome after an approved override.
  - An application with more than one credit request or collateral gets the worst mark of its subjects.
  - A reason names the rule or the deadline, the subject, a sentence and the citation.
  - The function reads the current rows only. It writes nothing.
- Add two operations in `src/los/operations/regimes.py`:
  - `regimes.status` (`GET /applications/{application_id}/regimes`): the marks of one application with the reasons.
  - `regimes.dashboard` (`GET /regimes/dashboard`): one row for each application, with the application number, the principal applicant, the status, the assigned officer and the mark of each regime. Filters: `only=problems` (a row with a red or yellow mark), `status`, `assigned_to`, `regime`. A count of each mark for each regime is in the answer.
  - Roles: each staff role and the examiner. Not the appraiser.
- Write the issue file: the specification defines no compliance mark. Give the definition of D-5, each reading that you made, and each regime whose regulator is `to verify`.

## Do not change

- A rule, a deadline or a gate. Files outside `touches`. The `gate` command.

## Done when

- Tests prove each of the four marks: a missed legal deadline gives red; an `indeterminate` outcome gives yellow; an agricultural loan gives "does not apply" for Regulation Z; a home loan with each duty met gives green.
- The gate passes.

## Record

2026-12-07. The gate command passed: 316 tests of `tests/reports` and `tests/api`, 0 issue problems, 0 parity problems, and `dev.py check` with 2078 tests.

Decisions that later steps need:

- `regimes.status` and `regimes.dashboard` name no `roles`. This follows the role matrix for a read: each staff role and the examiner can call them, and the registry refuses a user who is only an appraiser. `tests/api/test_operation_roles.py` holds the list of reads that name roles.
- Both answers give the regimes in the order of `regimes.csv`, with `label`, `short_label`, `regulator` and `citation`. A screen needs no other source for the column heads.
- A reason has `mark`, `rule` (an `AR` or `DL` ID), `subject_entity`, `subject_id`, `subject` (text for a person), `text` and `citation`. A green or grey mark has reasons too.
- A dashboard row has `application_number` and `assigned_officer`. They read the facts `application_number` (step c04) and `assigned_officer_user_id` (step c03). They are null until those facts exist. `assigned_to` filters on the officer.
- `counts` counts the applications before the filter `only=problems`.
- Demonstration data (steps g03, g04): a booked loan can be red for a real reason, for example a missed DL-03. For `fca_borrower_rights`, AR-09 `not_required` gives "does not apply".
- The readings and their limits are in `docs/spec/issues/e01-regime-status.md`. The step added no table and no column.

## Resume notes

(none)
