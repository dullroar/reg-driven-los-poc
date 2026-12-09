---
id: b02-deadline-rows-once
status: done
depends_on: []
touches:
  - src/los/deadlines/engine.py
  - src/los/operations/deadlines.py
  - tests/deadlines/test_engine.py
  - tests/deadlines/test_rows_once.py
  - docs/spec/issues/b02-deadline-rows-once.md
lane: deadlines
gate: python3 scripts/dev.py test tests/deadlines tests/workflow tests/acceptance && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T18:53:24Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Keep one current row for each deadline of each subject

## The finding (F-03, high)

Read `plans/archive/role-pilot/reference/findings.md`, row F-03. On a booked loan of the system test, the list of legal deadlines shows DL-25 and DL-26 19 times each, DL-17 16 times, and DL-24 and DL-30 8 times each. Each run of the rules records an event `determinations_changed`, and the deadline engine adds a row for it.

## Read first

- Specification section 7 (the deadline rules) and section 3.10 (the deadline record).
- `src/los/deadlines/engine.py`, near the two places that test `rule.trigger == "determinations_changed"`.
- `src/los/operations/deadlines.py` (the list that the screens and the gates read).
- `data/reference/deadline_rules/c06-deadlines-conditions.csv`.

## Change

- Write a test first: run the rules three times on one application with a change of a fact between the runs. The list of deadlines then holds one row for each pair of deadline rule and subject. Its status and its due date come from the latest run.
- Repair the engine: when the trigger event of a rule comes again for the same subject, update the row that exists, or close it and make one new row. Do not keep two current rows.
- Keep the history that the specification needs. If an old row must stay as a record, give it a status or a mark that the list, the gates and the earliest consummation date do not read as current. Say in the issue file which way you chose and why.
- Check each reader of the table `deadline`: the gates, the conditions, the daily job. Each one reads only the current rows.
- A row that a user or a notice set to `met` or `waived` does not go back to `open` because the rules ran again, unless the determination changed in a way that makes the duty new. Write that case in the issue file.

## Do not change

- The due date of a deadline. The specification. Files outside `touches`. The `gate` command.

## Done when

- A new test proves one current row for each deadline rule and subject after many runs of the rules.
- The system test passes.
- The gate passes.

## Record

2026-12-07. The gate passed:
`python3 scripts/dev.py test tests/deadlines tests/workflow tests/acceptance && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/dev.py check`.
Result: 411 tests of the first part passed; 73 issue files with 0 problems; 23 of 23 system cases passed; `check` passed with 1918 tests.

Decisions that later steps need:

- A rule with the trigger `determinations_changed` has one row for each rule, subject and class. The engine updates it in place. No row is only history, so no reader of the table `deadline` changed. `src/los/operations/deadlines.py` needed no change.
- The row keeps the `trigger_event_id` of the event that first made it.
- `met`, `waived` and `missed` rows do not become `open` again. DL-30 keeps its own check of a `met` row.
- Rules with an act as the trigger still have one row for each event.
- The open cases are in `docs/spec/issues/b02-deadline-rows-once.md`. One of them: DL-30 has one row for each application, but section 7.2 asks for one for each credit request.
- The comment in `src/los/db/schema/42_deadlines.sql` still says "one row for each trigger event". The file was not in `touches`. Step `g02-data-dictionary` or a later step can correct it.

## Resume notes

(none)
