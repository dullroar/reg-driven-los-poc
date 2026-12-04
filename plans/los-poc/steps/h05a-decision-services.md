---
id: h05a-decision-services
status: pending
depends_on: [c12-gates-decision, c17-services-review]
touches:
  - src/los/services/underwriting.py
  - src/los/services/decision.py
  - tests/services/test_underwriting.py
  - tests/services/test_decision_h05a.py
  - data/reference/attributes.d/h05a-decision-services.csv
  - docs/spec/issues/h05a-decision-services-*.md
lane: none
gate: python3 scripts/dev.py test tests/services/test_underwriting.py tests/services/test_decision_h05a.py tests/services/test_decision.py tests/workflow && python3 scripts/dev.py check
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Write the four service functions that the decision operations need

The orchestrator added this step on 2026-12-04. Step `h05-api-decision` stopped as blocked: four of its operations have no service function below them. Read `docs/spec/issues/h05-api-decision-missing-service-functions.md` on the plan branch if it exists; the table below repeats what it says. An operation holds no rule, so the rules go here, in the service layer. Step `h05` then writes thin operations over these functions.

## Read first

- `docs/spec/regulation-driven-loan-origination-requirements.md`: Part II sections 3.11, 6.1, 7.3 (G-04) and 10 (CD-1, IC-1, IC-2).
- `plans/los-poc/architecture.md`: the sections on services and on the fact store.
- `src/los/workflow/decision.py`: `record_decision`, `_check_standards` (CD-1), `_check_separation` (IC-1, IC-2), the `exceptions` argument.
- `src/los/controls.py`: `record_compensating_control`. `src/los/db/schema/45_decision.sql`: the table `compensating_control` is append-only, `approved_by NOT NULL`.
- `src/los/workflow/gates/g01_g04.py`: what G-04 reads (`reasons_reviewed_by` on the decision).
- `src/los/services/decision.py`: `decide` and the other functions of step `c17`. Keep their signatures.
- `src/los/facts.py`: how to write a fact with its source and user.

## Change

- `src/los/services/underwriting.py` (new):
  - `get(rt, application_id) -> dict`: the result of each underwriting standard now (`met`, `not_met` or `indeterminate`, with the standard name and the value that was compared), and the exceptions on file (recorded with `add_exception`). Compute the standards with the same code as `record_decision` uses. If that code is private in `workflow/decision.py`, call it; do not copy the thresholds. If it cannot be called without a change to `workflow/decision.py`, stop as blocked and say so.
  - `add_exception(rt, application_id, *, standard, compensating_factors, by) -> str`: record an exception to one standard before the decision, as an entity `underwriting_exception` in the fact store (one fact for each attribute, source the user `by`). Refuse an unknown standard name and empty `compensating_factors` with `ValidationError` (or the error class that the services use). The exception has no approver yet: the approver of an exception is the user who records the decision (CD-1).
- `src/los/services/decision.py`:
  - `decide` reads the exceptions on file with `underwriting.get` and passes them to `record_decision` together with the exceptions of its own arguments. The approver of each exception from the file is `by` of the decision. Keep the signature.
  - `confirm_reasons(rt, decision_id, *, by) -> None`: set the fact `reasons_reviewed_by` of the decision to `by`. Refuse the user who made the decision (`ControlError` with spec ID `G-04`). Refuse a decision with no ranked reasons.
  - `request_compensating_control(rt, application_id, pair, *, reason, first_users, second_user, by) -> str`: record a request as an entity `compensating_control_request` in the fact store, with status `pending`. Check the pair name and the reason as `record_compensating_control` does.
  - `approve_compensating_control(rt, request_id, *, by) -> str`: refuse when `by` is the requester, one of `first_users` or `second_user` (`ControlError`, IC-2), or when the request is not `pending`. Else call `los.controls.record_compensating_control` with `approved_by=by`, set the request status to `approved` with the ID of the control, and return the control ID. The table `compensating_control` and `_check_separation` do not change: a control exists only after the approval by another user.
- `data/reference/attributes.d/h05a-decision-services.csv`: the attributes of the entities `underwriting_exception` and `compensating_control_request`, and `reasons_reviewed_by` if the catalog does not have it. Use the column layout of the other files in that folder.
- Tests (with `pytest.mark.spec(...)` of the IDs above):
  - `tests/services/test_underwriting.py`: `get` before any exception; `add_exception` then `get` lists it; an unknown standard and empty factors are refused; a decision with a standard not met passes CD-1 when an exception is on file, and fails without it.
  - `tests/services/test_decision_h05a.py`: `confirm_reasons` by the decider is refused and by another user passes, and then G-04 has no reviewer blocker; a request by user A approved by A is refused; approved by one of the duty users is refused; approved by user C gives a control row with `approved_by` C; a second approval of the same request is refused.

## Do not change

- `src/los/workflow/`, `src/los/controls.py`, the schema files, the operations, the web.
- Files outside `touches`. The `gate` command.

## Done when

- The gate passes. Step `h05` can call `underwriting.get`, `underwriting.add_exception`, `decision.confirm_reasons`, `decision.request_compensating_control` and `decision.approve_compensating_control`.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date. List the five functions with their signatures, for step `h05`.

## Resume notes

(none)
