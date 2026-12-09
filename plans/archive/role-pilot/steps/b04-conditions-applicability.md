---
id: b04-conditions-applicability
status: done
depends_on: [b03-deadlines-final-status]
touches:
  - src/los/deadlines/conditions.py
  - src/los/operations/deadlines.py
  - tests/deadlines/test_conditions.py
  - tests/deadlines/test_conditions_applicability.py
lane: deadlines
gate: python3 scripts/dev.py test tests/deadlines tests/workflow tests/web && python3 test-cases/run.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-07T19:48:16Z"
evidence: gate passed 2026-12-07 (driver-verified)
---
# Show a condition before closing as open only when its rule says that it applies

## The finding (F-06, medium)

Read `plans/archive/role-pilot/reference/findings.md`, row F-06. The denied agricultural operating loan `s07-app` of the seed shows the conditions "HPML escrow account established before consummation" and "Waiver of the DL-14 timing" as `open`. No rule ran for it, and an agricultural operating loan has no HPML duty.

## Read first

- Specification section 7.3 (gate G-05) and rule DT-1 (an `indeterminate` outcome is the most restrictive outcome for a gate).
- `src/los/deadlines/conditions.py` and the operation in `src/los/operations/deadlines.py` that lists the conditions.

## Change

- Write the tests first.
- Give each condition one of these states: `not_applicable` (the determination says that the duty does not apply), `not_determined` (the rule has no determination, or its outcome is `indeterminate`), `open`, `met`, `waived`.
- A condition is `open` only when its rule has a determination that says that the duty applies and the duty is not done.
- For a gate, `not_determined` blocks in the same way as `open` (DT-1). Only the name of the state is new. Do not make a gate weaker.
- The operation gives the state and one sentence that says why, with the rule ID.

## Do not change

- What gate G-05 lets through. The templates (step `t04-screens-applications` shows the new states). Files outside `touches`. The `gate` command.

## Done when

- For `s07-app`, no condition of a regime that does not apply is `open`.
- The gate passes.

## Record

Date: 2026-12-07.

Command: `python3 scripts/dev.py test tests/deadlines tests/workflow tests/web && python3 test-cases/run.py && python3 scripts/dev.py check` (run as three commands, after `python3 scripts/dev.py fmt`).

Result: pass. 467 tests in the first part. 23 of 23 system test cases. Lint clean and 1998 tests in `check`.

Decisions that later steps need:

- `condition_state` did not change. The gates and the operation that lists the applicable notices still read `open`, `met` or `not_applicable`. No gate file changed.
- `condition_status` (new, `src/los/deadlines/conditions.py`) gives the state and the reason to a person. It splits the `open` of `condition_state` into `open`, `not_determined` and `waived`.
- `deadlines.list` gives `state` and `reason` for each condition.
- A condition that no determination rule controls (DL-25, DL-34) is `open` until its act is on file. This is also true for a denied application such as `s07-app`.
- The predicates in `PREDICATES` now give `applies`, `not_applicable` or `not_determined`, not true or false.
- For step `t04-screens-applications`: the template `30_deadlines.html` has no style for `not_determined`. It must show it as a state that blocks.
- For step `t04-screens-applications`: DL-14a is a waiver, not a duty to do. It is `open` when AR-07 says that the copy duty applies, also with no waiver on file. This step did not change that reading.
- No act of the product sets a condition row to `waived` now. If a later step adds one, check gate G-05: `_duty_blocker` also blocks when `condition_state` is `open`.
- `docs/api.md` and `docs/openapi.json` did not change. Step `v02-sync-and-walk` makes them current.

## Resume notes

(none)
