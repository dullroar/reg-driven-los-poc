---
id: c01-roles
status: pending
depends_on: [b01-demo-clock, b02-deadline-rows-once, b03-deadlines-final-status, b04-conditions-applicability, b05-ar14-consumer, t01-terms, t02-ste-check, g02-data-dictionary]
touches:
  - data/reference/roles.csv
  - data/seed/00-institution
  - tests/fixtures/seed/00-institution
  - src/los/db/loader.py
  - src/los/db/schema/00_reference.sql
  - src/los/operations/registry.py
  - src/los/operations/users.py
  - src/los/operations/system.py
  - tests
  - docs/institution/decisions.md
  - docs/institution/decisions.csv
  - docs/spec/issues/c01-roles.md
  - data/reference/system_tables.d/c01-roles.csv
lane: loader
gate: python3 scripts/dev.py test tests/db tests/operations tests/api && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Add the roles customer service representative, appraiser and examiner, with labels and a read-only rule

## Why

The owner wants six job roles to test the product. Three have no system role today: the customer service representative, the appraiser and the examiner. The role names are a tuple in the code, and a screen shows the code (`loan_officer`).

## Read first

- `plans/role-pilot/reference/decisions.md`: D-1 to D-5.
- Specification section 7.4 (roles of the acts), IC-1, IC-2 and MI-2.
- `src/los/db/loader.py` (the tuple `ROLES` and the user loader), `src/los/db/schema/00_reference.sql` (`app_user`), `src/los/operations/registry.py` (the role check in `call_operation`), `src/los/operations/users.py`.

## Change

- Write the tests first.
- Add `data/reference/roles.csv` with the columns `role,label,read_only,description,sort_order` and one row for each role of D-1. The loader reads the roles from this file and no longer from the tuple. It refuses a user with a role that the file does not hold.
- Add the users of D-1 to `data/seed/00-institution/users.csv`: `u-officer2`, `u-csr`, `u-appraiser`, `u-exam`. Add a column `party_id` (empty for most users). Add the evaluator party "Prairie Benchmark Appraisal LLC" to the institution seed, with the party role `evaluator`, and link `u-appraiser` to it. Each name is invented.
- `users.list` and `users.get` give the label of each role and the `party_id`. Add an operation `system.roles` (public, `GET`) that lists the roles with label, description and the read-only mark.
- In `call_operation`: refuse each operation with the method `POST` for a user whose roles are all read-only. Use the status 403 and the error code `role`. An operation can carry a mark that allows a read-only role (step `h02-feedback` uses it). No operation has the mark in this step.
- Copy D-1 to D-5 of `plans/role-pilot/reference/decisions.md` into `docs/institution/decisions.md` and `docs/institution/decisions.csv` as P-13 to P-17, in the form of the decisions that exist. Say for each one that the owner chose it for the demonstration and that no published example applies.
- Write the issue file: the specification names three staff roles in section 7.4 and no read-only access for an audit. Propose the text.
- Do not give a role to an operation in this step. Step `c02-operation-roles` does that.

## Do not change

- The codes of the roles that exist. The specification. Files outside `touches`. The `gate` command.

## Done when

- `GET /api/v1/users` lists 15 users with role labels.
- A test proves that the examiner is refused on each `POST` operation of the registry and is not refused for that reason on a `GET` operation.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
