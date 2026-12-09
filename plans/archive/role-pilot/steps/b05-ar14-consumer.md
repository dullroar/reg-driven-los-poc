---
id: b05-ar14-consumer
status: done
depends_on: [b03-deadlines-final-status]
touches:
  - src/los/rules/ar14_ybs.py
  - src/los/rules/engine.py
  - src/los/workflow/tasks.py
  - tests/rules/test_ar14.py
  - tests/rules/test_engine.py
  - tests/workflow/test_tasks.py
  - tests/seed/test_scenarios_consumer.py
  - data/seed/s01-rural-home/expected.csv
  - data/seed/s06-flood-home/expected.csv
  - data/seed/s09-hmda-home/expected.csv
  - data/seed/s10-hpml-purchase/expected.csv
  - tests/fixtures/seed/s01-rural-home/expected.csv
  - docs/spec/issues/e01-seed-consumer-ar14-consumer-loan.md
  - docs/spec/issues/b05-ar14-consumer.md
  - src/los/workflow/gates/g05_g07.py
  - src/los/workflow/closing.py
  - src/los/reports/ybs.py
  - tests/workflow/test_closing.py
  - tests/reports/test_reports.py
  - src/los/operations/determinations.py
  - tests/api/test_determinations.py
lane: none
gate: python3 scripts/dev.py test tests/rules tests/workflow tests/seed tests/acceptance && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T19:44:41Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Give AR-14 the outcome not_applicable for a consumer loan, and close the task of a resolved rule

## The finding (F-16, medium)

Read `plans/archive/role-pilot/reference/findings.md`, row F-16. Each consumer loan gets AR-14 `indeterminate`, because the party has no `year_began_farming`. A task "Resolve AR-14 ..." stays open on a booked loan, also after an approved override. The compliance marks would show "Attention" for young, beginning and small farmers on each home loan.

## Read first

- Specification section 5, AR-14, with the reading of revision 2 for a consumer loan.
- `docs/spec/issues/e01-seed-consumer-ar14-consumer-loan.md` and the AR-14 line of `docs/spec/issues/g01-spec-revision-2-code-followups.md`.
- `src/los/rules/ar14_ybs.py`, `src/los/workflow/tasks.py`, and the place in `src/los/rules/engine.py` that makes a task for a missing fact.

## Change

- Write the tests first.
- When AR-01 gives `consumer` for the credit request, AR-14 gives `not_applicable`, with a rationale that names AR-01. It asks for no farming fact. When AR-01 is `indeterminate`, AR-14 stays `indeterminate`.
- Change the expected outcome of AR-14 in the four consumer scenarios and in the fixture copy. Change no other expected outcome.
- When a rule gets a determination that is not `indeterminate`, or an override of it is approved, close the open task that asked to resolve that rule for that subject. Write the reason in the task.
- The text of a task for a missing fact names the party or the collateral by a description and the attribute by its label, not by a raw path. Keep the raw path in a field of its own for programs.
- Set the old issue file to `applied` with a "Resolution" part. If the specification text is not clear on a point, write the new issue file.

## Do not change

- AR-14 for an agricultural or a business loan. The specification. Files outside `touches`. The `gate` command.

## Done when

- A consumer home loan has AR-14 `not_applicable` and no open task for AR-14.
- The gate passes.

## Record

Date: 2026-12-07. Attempt 2 starts from `keep/b05-partial` and applies the orchestrator decision below. The gate passes.

**Gate.** Each of the four commands of `gate` ran alone, in order, and passed:
rules, workflow, seed and acceptance tests (983 passed); `python3 scripts/check_issues.py` (75 files, 0 problems);
`python3 test-cases/run.py` (23 of 23 cases, 704 API calls); `python3 scripts/dev.py check` (1996 passed).
`python3 scripts/check_context.py` and `python3 scripts/check_api_parity.py` also pass.

**Decisions that later steps need.**

- AR-14 (rule version 2) is `not_applicable` when AR-01 is `consumer`. Such a loan has no `ybs_*` facts. G-07 does not ask for them. The YBS report does not count the loan and does not list it as `unflagged`. A compliance mark must not read the absent flags as a gap.
- The YBS report reads only the AR-14 result of the credit request of the loan. A snapshot can also hold the results of other requests.
- `determinations.approve_override` closes the open task of the rule and subject (`close_resolve_tasks`), unless the effective outcome is `indeterminate`. The temporary database trigger of attempt 1 is gone. A call of `determinations.approve_override` in `los.rules` alone closes no task.
- The reason of a closed task is at the end of its title, after "Closed:". The task table has no column for a reason.
- `Task.fact_paths` holds the raw paths of the missing facts. The task operations do not give this field.
- A later approved override to `indeterminate` does not open the task again. The gates still block.

**Open points outside this step.**

- `src/los/reports/lineage.py` (`_ybs_value`) takes the first AR-14 result of a snapshot. In an application with two or more credit requests, it can take the result of another request. The file is outside `touches`.
- The AR-14 section of the specification still says that the proof of concept does not build `not_applicable`. Step `s01-spec-revision-3` must remove that text and read `docs/spec/issues/b05-ar14-consumer.md`.
- `docs/spec/issues/g01-spec-revision-2-code-followups.md` still lists the AR-14 follow-up. The file is outside `touches`.
- `tests/fixtures/seed/s01-rural-home/expected.csv` does not exist. Nothing changed there.

## Resume notes

Nothing remains. The note below is history.

### Orchestrator decision, 2026-12-07 (after attempt 1)

Attempt 1 did the work inside the old `touches` and stopped correctly: gate G-07 blocked the booking of a consumer loan (`G07_YBS_FLAGS_MISSING`), and the files to repair were outside `touches`. The work of attempt 1 is kept at the tag `keep/b05-partial`. This step now runs after `b03-deadlines-final-status`, because both steps change `g05_g07.py` and `closing.py`.

1. Start from the work of attempt 1. Copy its files, but not this step file: `git checkout keep/b05-partial -- src/los/rules/ar14_ybs.py src/los/rules/engine.py src/los/workflow/tasks.py tests/rules/test_ar14.py tests/rules/test_engine.py tests/workflow/test_tasks.py data/seed/s01-rural-home/expected.csv data/seed/s06-flood-home/expected.csv data/seed/s09-hmda-home/expected.csv data/seed/s10-hpml-purchase/expected.csv docs/spec/issues/e01-seed-consumer-ar14-consumer-loan.md docs/spec/issues/b05-ar14-consumer.md`. Read `git show keep/b05-partial -- plans/archive/role-pilot/steps/b05-ar14-consumer.md` for the notes of attempt 1. Step `b03` changed `g05_g07.py` and `closing.py` since: read its record first.
2. Accepted reading (the issue file `docs/spec/issues/b05-ar14-consumer.md` keeps it for the specification revision): when the effective outcome of AR-14 is `not_applicable`, booking assigns no YBS flags, G-07 does not ask for them, and the YBS report neither counts the loan nor lists it under `unflagged`. An absent determination and `indeterminate` still block. Write the tests first (`tests/workflow/test_closing.py`, `tests/reports/test_reports.py`).
3. Remove the temporary database trigger `close_tasks_on_override`. The approval of an override closes the task in code: the operation that approves an override (`src/los/operations/determinations.py`) closes the open task of that rule and subject after the approval, with the reason, unless the new outcome is `indeterminate`. Prove it with a test in `tests/api/test_determinations.py` that carries `pytest.mark.operation`. Keep the tests of `tests/workflow/test_tasks.py` for `close_tasks`.
4. `tests/fixtures/seed/s01-rural-home/expected.csv` does not exist: leave it.
5. Do not add `fact_paths` to the task operations in this step. The API gives `missing_facts` of each determination already.
6. Then run the gate. `tests/api/test_headless_scenario.py` and the system test cases HP-01 and HP-05 must pass with no change to them.
