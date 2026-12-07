---
id: f02-review-rules-fca-shared-farm-income
spec_ids: [AR-14, 097]
kind: unclear
status: applied
---
## Resolution

Applied (revision 2). AR-14 has a reading: the rule sums the recorded shares and does not deduct shared receipts. Counting them once needs a source operation ID on each income line.


## What the specification says

AR-14 sums the farm income of primary obligors. It uses each obligor's ownership share. It uses the entity income if only the entity signs.

## The problem

The same receipts can be in the income facts of an entity and its owner when both sign. A derived statement total does not identify the operation that earned each receipt.

## What this step did

The rule still sums the recorded shares. It does not deduct income based on an ownership link alone. This is the more restrictive reading for the small flag.

## Proposed change to the specification

Define whether to count the shared receipts once. If so, require a source operation ID on each income line and define how to reconcile shared receipts.
