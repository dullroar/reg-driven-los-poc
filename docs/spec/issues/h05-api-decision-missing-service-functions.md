# Issue: four operations of h05-api-decision have no service function below them

Step: h05-api-decision. Specification: 3.11, 7.3 G-04, section 10 (IC-2), 6.1.

## What the step needs

An operation holds no rule. It calls one service function or one process function. These functions do not exist:

| Operation | Missing function | What is there now |
| --- | --- | --- |
| `decisions.confirm_reasons` | A function that adds the reviewer to `credit_decision.reasons_reviewed_by`. It must refuse the decider (G-04: `G04_REVIEWER_IS_DECIDER`). | The gate G-04 reads the fact. Only tests write it, with `rt.store.set`. |
| `decisions.approve_compensating_control` | A function that approves a recorded control. The approver must be another user. | `los.controls.record_compensating_control` needs `approved_by` at once. The table `compensating_control` has `approved_by NOT NULL`, and a trigger refuses each update. A control cannot be pending. |
| `underwriting.get` | A function that returns the result of each underwriting standard and the exceptions on file. | `record_decision` writes `underwriting_standard_results` and `exceptions` only as part of a decision. |
| `underwriting.add_exception` | A function that records an exception to a standard with its reason, before the decision. | None. `record_decision` takes `exceptions` as an argument. |

## What the step builds

Nothing for these four. The step stops as blocked, as its text says.

## Proposed change

Add the functions to `los.services.decision` (or `los.controls`) in a step that names them in `touches`. For the
compensating control, the operator decides one of two readings:

1. Keep the table. `decisions.record_compensating_control` takes `approved_by` in the body, and
   `decisions.approve_compensating_control` is dropped.
2. Add a pending state (a second table or an append-only `compensating_control_approval` row), so that record and
   approval are two acts.

The rest of the operations of the step (`gates.check`, `decisions.record`, `decisions.get`,
`decisions.record_compensating_control`, `decisions.send_notice`, `decisions.record_notice_receipt`, the counteroffer
and commitment operations, and the seven `reviews.*` operations) have service functions and can be built.
