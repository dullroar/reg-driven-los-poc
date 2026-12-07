---
id: b04-conditions-applicability
status: pending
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
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Show a condition before closing as open only when its rule says that it applies

## The finding (F-06, medium)

Read `plans/role-pilot/reference/findings.md`, row F-06. The denied agricultural operating loan `s07-app` of the seed shows the conditions "HPML escrow account established before consummation" and "Waiver of the DL-14 timing" as `open`. No rule ran for it, and an agricultural operating loan has no HPML duty.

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

(none yet)

## Resume notes

(none)
