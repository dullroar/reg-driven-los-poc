---
id: b05-ar14-consumer
status: pending
depends_on: []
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
lane: none
gate: python3 scripts/dev.py test tests/rules tests/workflow tests/seed tests/acceptance && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Give AR-14 the outcome not_applicable for a consumer loan, and close the task of a resolved rule

## The finding (F-16, medium)

Read `plans/role-pilot/reference/findings.md`, row F-16. Each consumer loan gets AR-14 `indeterminate`, because the party has no `year_began_farming`. A task "Resolve AR-14 ..." stays open on a booked loan, also after an approved override. The compliance marks would show "Attention" for young, beginning and small farmers on each home loan.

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

(none yet)

## Resume notes

(none)
