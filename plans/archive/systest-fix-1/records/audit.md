# Audit record: systest-fix-1

approved-on: 2026-12-07

The owner approved the plan on 2026-12-07.

## What was checked

- `test-cases/results/cycle-2-summary.md` and `cycle-2-run.md`: 23 of 23 system test cases pass on a database loaded from the repository, with no environment fix. The findings SYS-D01 to SYS-D10 are `fixed`.
- `python3 test-cases/run.py` was run again on the plan branch: 23 of 23 cases passed, 708 API calls.
- The entry check `python3 scripts/dev.py check`: 1913 tests passed.
- `test-cases/cases.py`: no expected result was changed. The denial check became stricter (`need` in place of `expect`) when the workaround was removed.

## Open items for the owner

- The issue files `docs/spec/issues/systest-o1-*.md` to `systest-o4-*.md` (questions O1 to O4) and the issue files that steps s02, s04 and s07 wrote are `deferred`. A decision that changes the specification needs a specification revision and `python3 scripts/spec_sync.py push`.
- After a purpose edit, AR-01 stays `indeterminate` until a new analysis is recorded, but no task asks for one (cycle 2 summary, EC-15).
- Step s10 was reopened by hand: the plan did not give `docs/traceability.md` to a step, and the driver read `touches` from the commit where the step worktree started.
