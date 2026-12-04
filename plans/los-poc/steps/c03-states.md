---
id: c03-states
status: done
depends_on: [c02-events]
touches:
  - src/los/workflow/states.py
  - tests/workflow/test_states.py
  - docs/spec/issues/c03-states-*.md
lane: none
gate: python3 scripts/dev.py check && python3 scripts/trace.py require WF-1 WF-2 WF-3 022
claimed_by: claude sonnet
claimed_at: "2026-12-04T17:59:27Z"
evidence: gate passed 2026-12-04 (driver-verified)
---

# Write the application state machine

The state diagram of specification section 6.1 as data and one function. Every later step changes the application status through this function.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II section 6.1.
- `plans/los-poc/architecture.md`: section 11.
- Read the modules that the steps in `depends_on` wrote before you write code. Their public functions are your interface; the `Record` section of each of those step files names them.

## Change

- `src/los/workflow/states.py`: the constant `TRANSITIONS`: a mapping from each state to the states that the diagram allows. `withdrawn` is allowed from each state that is not terminal. Terminal: `booked`, `denied` (except to `under_review`), `closed_incomplete`, `approved_not_accepted`, `withdrawn`.
- `transition(rt, application_id, to_state, *, by, event_type="state_changed", occurred_at=None, reason="") -> Event`: read the current status fact (absent means `inquiry`); refuse a transition that the diagram does not allow with `WorkflowError`; record the event (payload: from, to, reason); then set the fact `application.status` with the source `system_derived`. Mark with `@implements("WF-1")`. A test proves that the status fact can not be set by a staff source (it is class D).
- `ACTION_FOR_STATE`: `denied` gives `denied`, `closed_incomplete` gives `closed_incomplete`, `approved_not_accepted` gives `approved_not_accepted`, `withdrawn` gives `withdrawn`, `booked` gives `originated`. On entry to one of these states, set `action_taken` and `action_taken_date` when they are not yet set; never change them after that (WF-2, `@implements("WF-2", "022")`). A reversal after review (`denied` to `under_review` to `underwriting`) keeps the first values; the later decision is a new decision record.
- `state_for_decision(decision, applicant_requested_lower_amount) -> str`: `approve` gives `approved`; `deny` gives `denied`; `counteroffer` gives `counter_offered`; `approve_reduced` gives `counter_offered` unless the applicant requested the lower amount, then `approved` (WF-3). Honor the parameter `reduced_approval_is_adverse`: when it is false, `approve_reduced` gives `approved`. Mark with `@implements("WF-3")`.
- `status_of(rt, application_id)`, `is_terminal(state)`, `allowed_next(state)`.
- Tests with `pytest.mark.spec("WF-1", "WF-2", "WF-3")`: each arrow of the diagram is allowed; a sample of arrows that are not in the diagram is refused; each transition writes one event with the actor; `action_taken` is set once; withdrawal from each non-terminal state; the four decision cases.

## Do not change

- Files outside `touches`. The `gate` command. `pyproject.toml` and `uv.lock`.

## Already done by earlier steps

- c02-events: `record_event`.
- a01-catalog: the code sets `AppStatus` and `ActionTaken`.

## Done when

- The diagram in the module docstring and the constant `TRANSITIONS` agree with the specification.
- The gate passes.

## Record

Gate: `python3 scripts/dev.py check && python3 scripts/trace.py require WF-1 WF-2 WF-3 022`. Result: 895 tests passed; 4 IDs have their markers. Date: 2026-12-04.

Public names in `src/los/workflow/states.py`:

- `TRANSITIONS: dict[str, frozenset[str]]`, `TERMINAL_STATES`, `ACTION_FOR_STATE`.
- `transition(rt, application_id, to_state, *, by, event_type="state_changed", occurred_at=None, reason="") -> Event`. It raises `WorkflowError` for an arrow that is not in the diagram. Event payload: `from`, `to`, `reason`. A later step passes `event_type="EV-12"` for a withdrawal.
- `status_of(rt, application_id)`, `is_terminal(state)`, `allowed_next(state)`.
- `state_for_decision(decision, applicant_requested_lower_amount, *, rt=None) -> str`. Pass `rt` to honor the parameter `reduced_approval_is_adverse`. With no `rt`, the parameter is taken as true (the stricter reading).
- `action_taken` and `action_taken_date` are set by `transition` on entry to an action state, once, with the source `system_derived`. The date is the date of `occurred_at`.

## Resume notes

(none)
