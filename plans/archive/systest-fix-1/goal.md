# Goal: fix the findings of system test cycle 1

## Ralph loop prompt

Use this prompt for each loop iteration. It has no chat history, so keep it complete.

> You work on plan `systest-fix-1` in this repository. Read `AGENTS.md`, then `plans/systest-fix-1/goal.md` and `plans/systest-fix-1/plan.md`.
> Open the step file you were given. Read its "Resume notes" and the worktree history. Work only in the worktree you were given, on its branch.
> Do only that step. Change only the files in `touches`.
> Each step repairs one finding of `test-cases/results/2026-12-07-summary.md`. Read the finding and the test case that found it in `test-cases/cases.py`. The specification (`docs/spec/regulation-driven-loan-origination-requirements.md`) decides what the code must do. Read only the sections that your step names. `plans/los-poc/architecture.md` decides how the code is built.
> First write a test that fails because of the finding. Then repair the code in the smallest way. The test stays as a regression test, with its `pytest.mark.spec(...)`.
> The tools of this plan are repository scripts that you run with `python3`: `python3 scripts/dev.py test`, `python3 scripts/dev.py fmt`, `python3 scripts/dev.py lint`, `python3 scripts/dev.py check`. Do not call `uv`, `pip` or `pytest` directly. Do not change `pyproject.toml` or `uv.lock`.
> The product must work with no screens. Each thing that a client can do is an operation in `src/los/operations/` (`plans/los-poc/architecture.md` section 13). Do not go around that rule.
> If the specification is wrong, silent or unclear, do not guess silently. Write the issue file that your step names, in the form of `plans/los-poc/architecture.md` section 15, build the more restrictive reading, and continue. Do not edit the specification.
> Do not change the expected results in `test-cases/`. Only step `v01-system-retest` changes `test-cases/`.
> Run `python3 scripts/dev.py fmt`, then the `gate` command from the repository root. If the gate fails, find the cause and fix it. Do not weaken, skip or delete the gate or a test that the specification supports.
> When the gate passes, write the command, the result, the date and the decisions that later steps need under "Record" in the step file, and commit.
> If you cannot finish, write what remains under "Resume notes" in the step file, and commit.
> If you are blocked, or a tool that the step needs is refused, write the failed check and the necessary decision under "Resume notes". Do not guess.
> Never write secrets, personal data or personal paths in any file. Write code comments and documents in Simplified Technical English.
> Leave pushing and publication to the owner.

## Goal

The system test of `test-cases/` found ten defects (SYS-D01 to SYS-D10) and four questions for the owner in its first cycle. When this plan is done, each defect is repaired with a regression test, each question is an issue file in `docs/spec/issues/` for the owner to decide, and the system test runs again on a database loaded from the repository with no test environment fix: all 23 cases pass.

## Done when

- `python3 scripts/dev.py check` passes: lint and all tests.
- `python3 test-cases/run.py` passes all cases, with no environment fix in the runner (ENV-1 is gone).
- `test-cases/results/` has the record of that run and a summary of cycle 2 that marks each finding `fixed`, with the step that fixed it.
- `python3 scripts/check_api_parity.py --docs` and `python3 scripts/check_issues.py --closed` pass.
- The operator record `plans/systest-fix-1/records/audit.md` is approved.

## Out of scope

- A change to the specification text and the gist. The steps write issue files; the owner decides them.
- The questions for the owner (observations O1 to O4). This plan records them. It does not answer them.
- New screens. The new operation of step `s06` needs no screen (`scripts/check_api_parity.py` allows an operation that no screen uses).
- The audit of plan `los-poc` (step `g08-audit`). It is a separate operator act.
