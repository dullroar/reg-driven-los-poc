---
id: g01-spec-revision-2-code-followups
spec_ids: ["AR-14", "AR-09", "AR-16", "AR-17", "DL-30", "G-05", "IC-1", "IC-4", "DL-23"]
kind: improvement
status: deferred
---
## What the specification says

Revision 2 states some targets that the code does not build yet. Each target is marked **[U]** in the specification.

## The problem

The specification and the code differ in these places. The code keeps the more restrictive reading in each.

## What this step did

It wrote the targets in the specification and made no code change.

## Proposed change

Follow-ups for code, one line each:

- AR-14: give `not_applicable` when AR-01 is `consumer`. Remove the AR-14 lines from the `expected.csv` files of the consumer scenarios (e01-seed-consumer-ar14-consumer-loan).
- IC-1: let the seed loader load EV-10. Give `s07-dec-1` a decider and a delegation (e07-controls-seed-decision-has-no-delegation).
- AR-09: record closing groups, shared costs and per-loan shares. Add a test with two loans that close together and one that does not (f01-review-rules-consumer-eir-shared-costs).
- AR-17 and AR-18: tie report use and scores to the decision and to the version of the terms (f01-review-rules-consumer-report-use).
- G-05 and DL-30: check DL-30 at the closing gate, and accept the notice only after the approval is communicated (f01-review-rules-consumer-risk-pricing-gate).
- AR-16: give each structure its own unit count and flood determination; allocate the loan-level cap (f02-review-rules-fca-flood-building-data).
- DL-23: add the event `evaluator_list_received` (f03-review-deadlines-review-events).
- DL-07a, DL-07b, DL-11, DL-14b, DL-16, DL-31, DL-32: add completion events and acts (f03-review-deadlines-completion-evidence).
- IC-4: store the version IDs with each locked HMDA register row (f05-review-data-controls-report-lineage).

## Resolution

Deferred. These items are for the operator to plan as code steps. No code changes in revision 2.
