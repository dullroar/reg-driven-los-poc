---
id: c01-roles
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-07T20:17:36Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Add the roles customer service representative, appraiser and examiner, with labels and a read-only rule

## Why

The owner wants six job roles to test the product. Three have no system role today: the customer service representative, the appraiser and the examiner. The role names are a tuple in the code, and a screen shows the code (`loan_officer`).

## Read first

- `plans/archive/role-pilot/reference/decisions.md`: D-1 to D-5.
- Specification section 7.4 (roles of the acts), IC-1, IC-2 and MI-2.
- `src/los/db/loader.py` (the tuple `ROLES` and the user loader), `src/los/db/schema/00_reference.sql` (`app_user`), `src/los/operations/registry.py` (the role check in `call_operation`), `src/los/operations/users.py`.

## Change

- Write the tests first.
- Add `data/reference/roles.csv` with the columns `role,label,read_only,description,sort_order` and one row for each role of D-1. The loader reads the roles from this file and no longer from the tuple. It refuses a user with a role that the file does not hold.
- Add the users of D-1 to `data/seed/00-institution/users.csv`: `u-officer2`, `u-csr`, `u-appraiser`, `u-exam`. Add a column `party_id` (empty for most users). Add the evaluator party "Prairie Benchmark Appraisal LLC" to the institution seed, with the party role `evaluator`, and link `u-appraiser` to it. Each name is invented.
- `users.list` and `users.get` give the label of each role and the `party_id`. Add an operation `system.roles` (public, `GET`) that lists the roles with label, description and the read-only mark.
- In `call_operation`: refuse each operation with the method `POST` for a user whose roles are all read-only. Use the status 403 and the error code `role`. An operation can carry a mark that allows a read-only role (step `h02-feedback` uses it). No operation has the mark in this step.
- Copy D-1 to D-5 of `plans/archive/role-pilot/reference/decisions.md` into `docs/institution/decisions.md` and `docs/institution/decisions.csv` as P-13 to P-17, in the form of the decisions that exist. Say for each one that the owner chose it for the demonstration and that no published example applies.
- Write the issue file: the specification names three staff roles in section 7.4 and no read-only access for an audit. Propose the text.
- Do not give a role to an operation in this step. Step `c02-operation-roles` does that.

## Do not change

- The codes of the roles that exist. The specification. Files outside `touches`. The `gate` command.

## Done when

- `GET /api/v1/users` lists 15 users with role labels.
- A test proves that the examiner is refused on each `POST` operation of the registry and is not refused for that reason on a `GET` operation.
- The gate passes.

## Record

2026-12-07. The work of the step is complete and the gate passes.

Command (the `gate` of this file): `python3 scripts/dev.py test tests/db tests/operations tests/api && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py && python3 test-cases/run.py && python3 scripts/dev.py check`

Result: 289 tests of the three folders pass; 76 issue files with 0 problems; `check_api_parity` with 0 problems; 23 of 23 system test cases pass; `dev.py check` passes with 2025 tests.

The descriptions of the new table and column are in `data/reference/system_tables.d/c01-roles.csv`.

Decisions that later steps need:

- The table `app_role` holds the roles of `data/reference/roles.csv`. `load_reference` must run before `load_seed`.
- `app_user.party_id` is null for most users. `u-appraiser` links to the party `inst-party-appraiser`.
- The party `inst-party-appraiser` has no party role. A party role is a value of `application_party`, and the institution seed has no application. Step `c07-appraiser-desk` lists "only a party with the party role `evaluator`". It must decide how the evaluator of the institution gets into that list, for example through the user link.
- `users.list` and `users.get` give `roles` (codes), `role_labels` (same order) and `party_id`. `system.roles` is `GET /api/v1/roles`.
- A user with only read-only roles, or with no role, gets 403 `role` on each `POST` operation. The argument `read_only_allowed=True` of `@operation` removes that refusal. No operation has it.
- The institution decisions are P-13 to P-16, not P-13 to P-17. `reference/decisions.md` puts D-2 in P-13 and gives P-14 to D-3, P-15 to D-4 and P-16 to D-5.
- `docs/data-dictionary.md`, `docs/api.md` and `docs/openapi.json` are not changed.

## Resume notes

Closed on 2026-12-07: the orchestrator decision at the end of this section is done, and the gate passes. The text below is the history of attempt 1.

Blocked on one file that is not in `touches`: `data/reference/system_tables.csv`.

Results on 2026-12-07:

- `python3 scripts/dev.py check`: 2019 tests pass, 1 fails. The failure is `tests/tools/test_gen_data_dictionary.py::test_the_document_agrees_with_the_database`. It needs a description for each table and column of the SQL files.
- `python3 scripts/check_issues.py`, `python3 scripts/check_api_parity.py`, `python3 test-cases/run.py` (23 of 23), `python3 scripts/check_parameters.py` and `python3 scripts/check_context.py` pass.

Necessary decision (orchestrator): add `data/reference/system_tables.csv` to `touches`. Then add these rows at the end of that file and run the gate. Keep this branch, because the work is complete on it.

```csv
app_role,,"The system roles, with their labels."
app_role,role,"The code of the role."
app_role,label,"The name of the role that the screens show."
app_role,read_only,"1 when the role reads and does not change data."
app_role,description,"What a person with the role does."
app_role,sort_order,"The position of the role in a list."
app_user,party_id,"The party that the user works for. Empty for most users."
```

`python3 scripts/gen_data_dictionary.py` accepts these rows on a temporary copy of the input files. `docs/data-dictionary.md` is then not current until step `v02-sync-and-walk` makes it again, or add it to `touches` too.

### Orchestrator decision, 2026-12-07 (after attempt 1)

Attempt 2 was stopped by the orchestrator before it did work. Do not add `data/reference/system_tables.csv` to this step. The generator now also reads `data/reference/system_tables.d/*.csv`, so that steps in parallel do not change one shared file. This step has its own file in `touches`: create `data/reference/system_tables.d/c01-roles.csv` with the header `table,column,description` and the seven rows that attempt 1 wrote above. Leave `docs/data-dictionary.md` to step `v02-sync-and-walk`. Then run the gate.
