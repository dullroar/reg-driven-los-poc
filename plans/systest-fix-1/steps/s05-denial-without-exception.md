---
id: s05-denial-without-exception
status: pending
depends_on: []
touches:
  - src/los/workflow/decision.py
  - src/los/services/decision.py
  - tests/workflow/test_decision.py
  - tests/services/test_decision.py
  - tests/api/test_decisions.py
lane: decision
gate: python3 scripts/dev.py test tests/workflow/test_decision.py tests/services/test_decision.py tests/api/test_decisions.py tests/acceptance && python3 scripts/dev.py check
agent: claude
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---
# Let a denial for an unmet standard go through without an exception

## The finding (SYS-D05, medium)

Cases HP-04 and EC-06: an underwriter records a standard that is not met (debt service coverage 0.94 against 1.25). An approver records `deny` with ranked reasons. `decisions.record` answers 403 `control` CD-1: "An exception with compensating factors and an approver is needed." The specification, section 7.3 ("G-03 for a denial"), says that CD-1 (standards met or exceptions approved) applies only to a decision to offer credit. A denial needs: the workflow state allows a decision, the approver has authority (IC-1), the duties are separate (IC-2), and the adverse reasons are selected.

## Read first

- Specification section 3.11 (CD-1) and section 7.3, the paragraph "G-03 for a denial".
- `src/los/workflow/decision.py` (the CD-1 check near the message "is not met. An exception").
- `src/los/services/decision.py`.

## Change

- Write tests first: (1) `deny` with an unmet standard and no exception succeeds; (2) `approve`, `approve_reduced` and `counteroffer` with an unmet standard and no exception are still refused with CD-1; (3) `deny` with no reasons is still refused; (4) IC-1 and IC-2 still apply to a denial.
- Apply the CD-1 check only when the decision offers credit.

## Do not change

- The specification. Files outside `touches`. The `gate` command.

## Done when

- The denial of case HP-04 is recorded with no exception, and an approval with an unmet standard is still refused.
- The gate passes.

## Record

(none yet)

## Resume notes

(none)
