---
id: s05-denial-without-exception
status: done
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
claimed_by: claude sonnet
claimed_at: "2026-12-07T16:33:30Z"
evidence: gate passed 2026-12-07 (driver-verified)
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

Date: 2026-12-07. SYS-D05 is repaired.

- Gate: `python3 scripts/dev.py test tests/workflow/test_decision.py tests/services/test_decision.py tests/api/test_decisions.py tests/acceptance && python3 scripts/dev.py check`. Result: pass (155 tests, then lint and 1844 tests). The two parts ran as two commands, after `python3 scripts/dev.py fmt`.
- Before the repair, 7 of the new tests failed.

Decisions:

- CD-1 asks for an exception only when the decision offers credit: the new state is not `denied`. A reduced approval that the applicant asked for is an offer.
- `decide` (service) does not add the exceptions on file to a denial. So the decider does not approve an exception when they deny, and needs no exception authority. The standard results are still recorded on the denial.
- For each decision, the form of the standard results is checked. An exception that a direct caller of `record_decision` gives with a denial still needs an approver with authority.
- IC-1, IC-2 and the adverse reasons still apply to a denial. The exposure for IC-1 did not change.
- The old API test `test_a_standard_that_is_not_met_needs_an_exception` expected CD-1 for a denial. Specification 7.3 ("G-03 for a denial") does not support that. The test now uses a counteroffer.

For the owner:

- The CD-1 text in specification 3.11 says "A decision cannot be recorded with an unmet standard and no exception record". Section 7.3 limits CD-1 to an offer of credit. This step follows 7.3 and this step file. It wrote no issue file, because `docs/spec/issues/` is not in `touches`. The 3.11 text can say "an offer of credit" in a later revision.
- The text of the operation `decisions.record` (`src/los/operations/decisions.py`, not in `touches`) says that 403 `control` occurs when "a standard has no exception (CD-1)". It does not say that this applies only to an offer.

## Resume notes

(none)
