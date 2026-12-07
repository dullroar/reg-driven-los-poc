---
id: v01-system-retest
status: done
depends_on: [s01-flood-escrow, s02-flood-coverage, s03-notice-address-and-admin, s04-purpose-analysis-stale, s05-denial-without-exception, s06-party-relationship-operation, s07-notice-incompleteness, s08-notice-applicability, s09-birth-date-future, s10-docs-and-questions]
touches:
  - test-cases/run.py
  - test-cases/cases.py
  - test-cases/flows.py
  - test-cases/README.md
  - test-cases/results/cycle-2-run.md
  - test-cases/results/cycle-2-summary.md
  - docs/traceability.md
lane: none
gate: python3 test-cases/run.py && test -s test-cases/results/cycle-2-run.md && test -s test-cases/results/cycle-2-summary.md && python3 scripts/check_docs.py reader && python3 scripts/dev.py check
agent: claude
fallback: operator
claimed_by: claude sonnet
claimed_at: "2026-12-07T17:04:46Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Remove ENV-1 and the workarounds, run the system test, write the cycle 2 record

## Why

Each fix step has its own regression test. This step proves the fixes together, from the outside, the way the system test found them.

## Read first

- `test-cases/README.md` (the plan, ENV-1, how to test again after a fix).
- `test-cases/results/2026-12-07-summary.md` (the findings).
- The records of steps `s01` to `s10`.

## Change

- Remove the environment fix ENV-1 from `test-cases/run.py` (the function `apply_env_fix`, the option `--no-env-fix` and its text). After step `s03` the database that `los load` makes needs no fix.
- Remove the workarounds from `test-cases/cases.py`: the exception before the denial in `deny()` (SYS-D05).
- Change case HP-02 to record each ownership with the new operation of step `s06` (`POST /parties/{party_id}/relationships`), and check that AR-14 then reads the owners.
- Change case EC-11 to look for a second administrator that the seed gives (not `u-test-admin2`).
- Update `test-cases/README.md`: remove the section on ENV-1 and the option, and add the new operation to the HP-02 row. Do not change any expected result.
- Replace the table in `docs/traceability.md` with the output of `python3 scripts/trace.py matrix`, and keep the text above it (steps that ran beside `s10` can have made it stale again).
- Run `python3 test-cases/run.py --report test-cases/results/cycle-2-run.md`.
- Write `test-cases/results/cycle-2-summary.md` in the form of the cycle 1 summary: the result table, and each finding SYS-D01 to SYS-D10 with the state `fixed` and the step that fixed it, or `open` with the failed check. List the issue files that the steps wrote.

## If the sandbox refuses a socket

The runner starts the API on 127.0.0.1. If the sandbox refuses it, write the error under "Resume notes", set the status `blocked`, and write "operator: run `python3 test-cases/run.py --report test-cases/results/cycle-2-run.md`" there. Do not change the runner to go around the API.

## Do not change

- An expected result of a case. If a case fails, the finding is not fixed: record it as `open`. Then the gate fails, and the plan stops for the owner.
- Files outside `touches`. The `gate` command.

## Done when

- All 23 cases pass on a database loaded from the repository.
- The gate passes.

## Record

2026-12-07. The gate passed: `python3 test-cases/run.py && test -s test-cases/results/cycle-2-run.md && test -s test-cases/results/cycle-2-summary.md && python3 scripts/check_docs.py reader && python3 scripts/dev.py check`. Results: 23 of 23 cases (811 checks, 0 failed), the reader check with 0 problems, then lint and 1913 tests. `check_context.py`, `check_api_parity.py --docs` and `check_issues.py --closed` passed too.

Decisions and notes for the operator (`v02-audit`):

- All findings SYS-D01 to SYS-D10 have the state `fixed` in `test-cases/results/cycle-2-summary.md`. SYS-D10 is a documentation finding. No case tests it; the state comes from the record of step s10.
- No expected result changed. HP-02 has one new check (AR-14 reads both owners), and records `material_influence` `Y`, which AR-14 needs.
- `docs/traceability.md` did not change. Its table was already equal to the output of `python3 scripts/trace.py matrix`.
- Read "Limits that remain" in the cycle 2 summary.

## Resume notes

(none)
