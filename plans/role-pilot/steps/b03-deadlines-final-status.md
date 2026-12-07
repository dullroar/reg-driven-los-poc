---
id: b03-deadlines-final-status
status: pending
depends_on: [b02-deadline-rows-once]
touches:
  - src/los/deadlines/engine.py
  - src/los/deadlines/trid.py
  - src/los/deadlines/notice_clocks.py
  - src/los/deadlines/conditions.py
  - src/los/workflow/closing.py
  - src/los/workflow/gates/g05_g07.py
  - tests/deadlines/test_final_status.py
  - tests/deadlines/test_trid.py
  - tests/workflow/test_gates_g05_g07.py
  - tests/deadlines/test_engine.py
  - tests/workflow/test_closing.py
  - tests/api/test_closing.py
  - tests/web/test_closing.py
  - src/los/operations/deadlines.py
  - tests/api/test_deadlines_events.py
  - tests/controls/conftest.py
  - docs/spec/issues/b03-deadlines-final-status.md
  - docs/spec/issues/f03-review-deadlines-completion-evidence.md
lane: deadlines
gate: python3 scripts/dev.py test tests/deadlines tests/workflow tests/acceptance && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Give each legal deadline of a closed loan a final status, and explain the missed DL-03

## The findings (F-04 and F-05, medium)

Read `plans/role-pilot/reference/findings.md`, rows F-04 and F-05.

- A booked loan keeps DL-02, DL-05 and "DL-14 waiting" in the status `open`. Each row says "consummation not before this date". Consummation after that date does not close it.
- The booked loan of system test case HP-01 has DL-03 (written list of settlement providers) in the status `missed`, and the condition is `open`. Gate G-05 let the loan close.

The compliance marks of step `e01-regime-status` read these rows. An `open` row on a booked loan gives a wrong mark for ever.

## Read first

- Specification section 7.2 (DL-02, DL-03, DL-05, DL-14, DL-16) and section 7.3 (gate G-05).
- `docs/spec/issues/f03-review-deadlines-completion-evidence.md`: the list of deadlines with no stop event.
- `src/los/deadlines/trid.py`, `src/los/deadlines/engine.py`, `src/los/workflow/gates/g05_g07.py`.
- `test-cases/flows.py`: what the happy path does before closing.

## Change

- Write the tests first.
- A row of the kind "not before a date" becomes `met` when consummation is recorded on or after that date. If consummation is before the date, the gate must have refused it: keep that proof.
- For DL-03, find the cause. One of these is true: the test flow does not give the list although shopping is permitted; or the rule has no fact that says if shopping is permitted; or gate G-05 does not read this condition. Repair the product where the product is wrong. If the test flow is wrong, do not change `test-cases/`: write the finding in the record for step `v01-system-test`.
- The panel "Conditions before closing" and gate G-05 must agree: a condition that is `open` and that applies blocks the closing.
- For each other deadline that `f03-review-deadlines-completion-evidence.md` names (DL-07a, DL-07b, DL-11, DL-14b, DL-16, DL-31, DL-32): give it a stop event where the product records that event already. Where it does not, leave the row and write the reason in the new issue file. Update the old issue file with what is done.

## Do not change

- The specification. `test-cases/`. Files outside `touches`. The `gate` command.

## Done when

- A booked loan of the happy path has no class M deadline in the status `open` that the consummation or the booking ends.
- The record says what caused the `missed` DL-03 and what was repaired.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
