---
id: h05-api-decision-missing-service-functions
spec_ids: ["3.11", "G-04", "CD-2", "IC-2"]
kind: gap
status: applied
---
## What the specification says

Section 3.11 and gate G-04 need a reviewer of the adverse reasons who is not the decider. CD-2 needs a compensating-control record. Section 10 (IC-2) needs a second approver.

## The problem

Four operations of step h05-api-decision had no service function below them: `decisions.confirm_reasons`, `decisions.approve_compensating_control`, `underwriting.get` and `underwriting.add_exception`. The specification did not say how a compensating control is recorded: in one act with its approver, or in two acts.

## What this step did

The step built nothing for these four. It stopped as blocked for them.

## Proposed change

Add the service functions in a step that names them. For the compensating control, choose one act (record with approver) or two acts (pending state, then approval).

## Resolution

Applied, in section 3.11. A compensating control is recorded with its approver in one act, and the approver is not the recorder. The reviewer of the reasons is added by a separate act (G-04). An exception is recorded before the decision. The service functions are code work; the later steps `h05a-decision-services` and its successors carry it.
