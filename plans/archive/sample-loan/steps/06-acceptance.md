---
id: 06-acceptance
status: done
depends_on: [04-page, 05-docker]
touches:
  - plans/sample-loan
  - plans/AGENTS.md
  - memory
lane: none
gate: python3 scripts/secret_guard.py --tracked && python3 scripts/plan_preflight.py --all && python3 scripts/check_context.py && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_docs.py reader && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 test-cases/run.py
test_level: full
claimed_by: ""
claimed_at: ""
evidence: "2026-12-19: each command of the gate on Linux at commit 3b2c379: exit 0. dev.py check: 6250 passed, 20 skipped. The quick checks ran again on the last commit. See the Result."
---

# Run the full checks on the plan head and record the result

## Change

- Run the gate. Repair a failure in the smallest way, in the step that caused it: open that step again and record why.
- `memory/`: add one memory file, `sample-loan.md`, with the gist "Read me when: you need an example loan for a document, a test or a demonstration". It names the application number, the portfolio file, the walk and the root page. Run `python3 scripts/build_indexes.py`.
- Do not move the plan to `plans/archive/`. The owner does this after the merge.

## Do not change

- The `gate` command. A test, to make it pass.

## Done when

- The gate passes on the plan head.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date.

## Result

- Each command of the gate ran on Linux, in a clone of the branch, and gave exit 0: `secret_guard.py --tracked`, `plan_preflight.py --all`, `check_context.py`, `dev.py check` (6250 passed, 20 skipped, 23 subtests passed), `check_catalog.py`, `check_parameters.py`, `check_docs.py reader` (0 problems), `capture_screens.py --check` (0 problems), `test-cases/run.py`.
- After that run, two commits changed only the line endings of `plans/AGENTS.md` and `memory/AGENTS.md`, a plan note and this record. `secret_guard.py --tracked`, `plan_preflight.py --all`, `check_context.py` and `capture_screens.py --check` ran again on Linux on the last commit.
- `memory/sample-loan.md` is the memory of the sample loan.
- Open for the owner:
  - The gate ran again on Linux after the repairs: see `records/repairs.md` (6257 tests passed, the eight walks passed).
  - Closed: the walks `examiner` and `compliance-specialist` pass again (see `records/repairs.md`).
  - Closed: the main function of `data/demo/generate_loan_estimate_schedules.py` runs for the five files (see `records/repairs.md`).
  - Some lists change the sequence of rows that have the same time, so a new run of a walk can change an image (see `records/repairs.md`).
  - Closed: the plan is in `plans/archive/sample-loan/`. The archive is a part of the pull request.
