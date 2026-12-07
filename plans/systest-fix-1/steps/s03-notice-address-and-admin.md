---
id: s03-notice-address-and-admin
status: pending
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
claimed_by: ""
claimed_at: ""
evidence: ""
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

(none yet)

## Resume notes

(none)
