---
id: t08-credit-revision-row
spec_ids: [N-08, 077]
kind: unclear
status: deferred
---

## What the specification says

The Loan Estimate has one rounded lender credits line. It retains exact
estimated amounts for tolerance comparisons. A revision resets a baseline only
when its reason and effect are established.

## The problem

The tolerance credit revision check requires separate exact component labels in
the sent text. The structured Loan Estimate prints one rounded aggregate line.
That line does not print the exact specific and general component amounts.

## What this step did (the working assumption, the more restrictive reading)

The notice prints the rounded aggregate and retains documented exact components
in its immutable snapshot. The existing tolerance revision check is unchanged.
A credit revision that lacks its required exact text evidence stays in review.
A revised notice alone does not reset the baseline.

## Proposed change to the specification

Define whether a verified aggregate row, an immutable component snapshot and
supporting allocation documents can establish the exact component amounts for
a credit revision. Update the evaluator and its tests only after that decision.

## Resolution

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.
