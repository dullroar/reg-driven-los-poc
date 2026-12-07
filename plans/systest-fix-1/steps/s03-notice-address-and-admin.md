---
id: s03-notice-address-and-admin
status: done
depends_on: []
touches:
  - data/reference/parameters/systest-s03-notice-address.csv
  - data/seed/00-institution/users.csv
  - tests/api/test_headless_scenario.py
  - tests/test_params.py
  - docs/spec/issues/h09-headless-scenario-notice-of-action-address.md
lane: data
gate: python3 scripts/dev.py test tests/api/test_headless_scenario.py tests/test_params.py && python3 scripts/check_issues.py --closed && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: claude sonnet
claimed_at: "2026-12-07T16:25:43Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Give the reference data the institution address and the seed a second administrator

## The finding (SYS-D03, high; known as issue h09, deferred)

On a database loaded from the repository, no notice of action (N-01) can be sent. Notice N-01 reads the parameter `institution_address`, and the reference data has no such parameter. `parameters.propose` answers 404 "unknown parameter", so the API can not add it. The seed also has one administrator, so no parameter change can be approved (IC-7). With no N-01 there is no receipt (EV-11), so a denied applicant can not ask for a credit review: AT-16 and AT-17 can not be done through the product.

## Read first

- `docs/spec/issues/h09-headless-scenario-notice-of-action-address.md`.
- Specification section 1.1 (institution profile) and section 10, IC-7.
- `data/reference/parameters/base.csv` (the columns) and `docs/institution/decisions.md` (the institution profile).
- `src/los/db/loader.py` (how parameter files and `users.csv` load).

## Change

- Write a test first: on a database loaded from the repository files (not the test fixture), the parameter `institution_address` has a value, and `decisions.send_notice` for an approved loan returns 200.
- Add `data/reference/parameters/systest-s03-notice-address.csv` with the columns of `base.csv` and one row: `institution_address`, scope `institution`, a made-up address of the fictional institution (use `1204 S Duff Ave, Ames, IA 50010`, the address that the system test uses), type `Text`, effective from `2026-01-01`, mark `P`, source "Invented address of the fictional institution", decision `P-0`.
- Add a second administrator to `data/seed/00-institution/users.csv`: `u-admin2`, display name `Ainsley Ashgrove`, role `administrator`.
- In `tests/api/test_headless_scenario.py`, N-01 must now return 200. Remove the branch that accepts 403.
- Close the issue file h09: status `applied`, and a `## Resolution` that names this step.

## Do not change

- `tests/fixtures/seed/` (the fixed seed of the tests of code) unless a test needs it; then say why in the record.
- The specification. Files outside `touches`. The `gate` command.

## Done when

- `los load` gives a database on which N-01 can be sent, and two administrators exist.
- The gate passes.

## Record

Date: 2026-12-07.

Command: the `gate` command of this step. Result: pass. `python3 scripts/dev.py check` ran 1806 tests, all passed.

Test first: before the data change, 3 new or changed tests failed (N-01 answered 403, no `institution_address`, one administrator).

**Difference from the step text (the operator must check it):** the parameter row is effective from `2025-01-01`, not `2026-01-01`.

- The parameter table is unique on the name and `effective_from`.
- Older tests insert their own `institution_address` row with the date `2026-01-01`. Examples: `tests/services/test_decision.py`, `tests/notices/test_n01_n03.py`, `tests/api/test_decisions.py`.
- With `2026-01-01`, the full check gave 13 failed tests and 36 errors. Those tests are not in `touches`.
- With `2025-01-01`, the value is in effect on all dates of the demonstration. A test row of `2026-01-01` still takes precedence.
- To use `2026-01-01`, a step must first remove those inserts from the tests.

Decisions that later steps need:

- The second administrator is `u-admin2`. `tests/fixtures/seed/` did not change. Some tests insert their own `u-admin2` into that fixture.
- `tests/api/test_headless_scenario.py` now replaces the `db_path` fixture. It loads `data/seed/`.
- For `v01-system-retest`: ENV-1 in `test-cases/run.py` is not necessary now. It was not run or changed in this step.
- G-04 does not check `institution_address` (issue `c20-spec-revision-1-institution-address-parameter`). This step did not change that.

## Resume notes

(none)
