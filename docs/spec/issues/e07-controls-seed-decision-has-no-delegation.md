---
id: e07-controls-seed-decision-has-no-delegation
spec_ids: ["IC-1", "199"]
kind: gap
status: deferred
---
## Resolution

Deferred (revision 2). Section 10, IC-1: the test text now says that the seeded decision of `s07-denied-review` is known history and that every decision that the system records has a delegation. The code follow-up is in `g01-spec-revision-2-code-followups.md`: load EV-10 for a seeded decision and give `s07-dec-1` a decider and a delegation.

## What the specification says

Section 10 (IC-1): every decision references a delegation row valid for the approver, exposure, risk rating and exception status at the decision time. The test is a query of decisions without a matching delegation. The goal is zero rows.

## The problem

The scenario `s07-denied-review` seeds the denial `s07-dec-1` with the facts `decision` and `decided_at` only. The seed has no `authority_basis`, no `decided_by` and no event EV-10, and the seed loader loads no event. The IC-1 query lists this decision.

## What this step did

The IC-1 test keeps the restrictive reading. It asserts that the query lists the seeded decision and nothing else. It asserts that each decision that the system records has a delegation. The test names the seeded decision as known history.

## Proposed change

Give the seed loader a way to load the event EV-10 of a seeded decision, and give `s07-dec-1` a decider, a delegation and an event. Then remove the exception from the IC-1 test.
