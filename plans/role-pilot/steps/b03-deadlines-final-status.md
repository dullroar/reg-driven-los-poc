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
  - docs/spec/issues/b03-deadlines-final-status.md
  - docs/spec/issues/f03-review-deadlines-completion-evidence.md
lane: deadlines
gate: python3 scripts/dev.py test tests/deadlines tests/workflow tests/acceptance && python3 scripts/check_issues.py && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: codex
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

Date: 2026-12-07. The step is not done. See "Resume notes".

**Cause of the `missed` DL-03.** The test flow is wrong, and the rule is right. `test-cases/` never records `settlement_provider_list_sent` for HP-01, although no record rules out shopping (specification 7.2, reading of DL-03). Gate G-05 does not read DL-03, and the list of G-05 in section 7.3 does not hold it.

For step `v01-system-test`: HP-01 must record the condition `settlement_provider_list_sent` not later than 2027-03-04.

**Repaired.**

- Consummation ends each "not before" row: `met` on or after the date, `missed` before it.
- At consummation an `open` DL-30, DL-14a or overdue DL-03 row gets a final status.
- DL-14b and "DL-16 not closed" end when the copy of each completed valuation went out.
- G-05 blocks when the state of a condition of its list is `open`, also when an old row says that it passes.

**Result on HP-01.** The booked loan has these class M rows that are not final or are `missed`: DL-03 `missed`, DL-07a `open` (due after closing), DL-31 `open` (due after the quarter). No other row is `open`.

**HP-02.** DL-12 and DL-18 stay `open` on its booked loan. The flow sends no notice of action. The duty remains, so this is correct. Step `e01-regime-status` will see these rows.

**For later steps.**

- `b04-conditions-applicability`: the list of conditions still shows DL-03, DL-30, DL-33 and DL-34, and G-05 does not read them. Thus the list and the gate do not agree for these four.
- `d06-score-notices`: add DL-30 and "DL-30 score" to G-05, as planned.

**Checks.** `python3 test-cases/run.py`: 23 of 23 cases pass. `python3 scripts/check_issues.py`: pass. `python3 scripts/dev.py check`: lint passes, 1938 tests pass, 1 fails (see below). The gate command therefore does not pass yet.

## Resume notes

**Failed check.** `tests/deadlines/test_engine.py`, test `test_mark_missed_marks_open_deadlines_only`, line 173. It asserts that DL-02 is `open` after consummation on 2027-03-20. This step demands `met`. The file is not in `touches`.

**Necessary decision (orchestrator).**

1. Add `tests/deadlines/test_engine.py` to `touches`. Then change line 173 to expect `met`. The rest of that test stays: `mark_missed` still counts only DL-07a. Then run the gate.
2. Decide if G-05 must also block on DL-33 and DL-34. If yes, add `"DL-33"` and `"DL-34"` to `CONDITION_RULES` in `src/los/workflow/gates/g05_g07.py`, and add these files to `touches`: `tests/workflow/test_closing.py`, `tests/api/test_closing.py`, `tests/web/test_closing.py`. Their fixtures need an AR-12 determination and the event `lending_limit_checked`. A trial showed 43 failed tests without this. The system test passed with the two rules in the gate.
3. The step text says that each `open` condition that applies blocks the closing. This cannot hold for DL-03 while `test-cases/` stays as it is: HP-01 would stop at a blocker that the flow cannot clear. Decide if the list of conditions must drop DL-03 (`src/los/operations/deadlines.py` and `tests/api/test_deadlines_events.py`).

### Orchestrator decision, 2026-12-07 (after attempt 1)

The three files and the decisions are now in `touches`. The work of attempt 1 stays in this worktree.

1. **DL-02 after consummation.** Yes. In `tests/deadlines/test_engine.py`, line 173 expects `met`. The rest of that test stays.
2. **DL-33 and DL-34 in G-05.** Yes: this is the more restrictive reading. Section 7.4 of the specification already names DL-34 among "the other conditions of G-05", and DL-33 is due "before the extension of credit". Add `"DL-33"` and `"DL-34"` to `CONDITION_RULES`. Repair the fixtures of `tests/workflow/test_closing.py`, `tests/api/test_closing.py` and `tests/web/test_closing.py` so that they record what a real closing has (an AR-12 determination and the event `lending_limit_checked`). Do not remove or weaken an assertion of those tests. The system test must still pass with no change to `test-cases/`.
3. **DL-03.** It is a dated duty at the time of the Loan Estimate, not a condition before closing: a block at closing cannot make a late list timely, and the list of G-05 in section 7.3 does not hold it. Take DL-03 off the list of conditions (`src/los/operations/deadlines.py`, with a test in `tests/api/test_deadlines_events.py`). Its deadline row stays, with its final status, so the compliance marks still see a missed DL-03. The test flow defect stays in the record for `v01-system-test`.
4. Write the three readings in `docs/spec/issues/b03-deadlines-final-status.md` as the working assumption. Step `s01-spec-revision-3` applies them to the specification (G-05 list in 7.3, DL-03 as a dated duty, the status of a "not before" row after EV-16).
