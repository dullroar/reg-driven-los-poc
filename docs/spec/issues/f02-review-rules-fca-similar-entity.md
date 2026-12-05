---
id: f02-review-rules-fca-similar-entity
spec_ids: [AR-10, 083]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). Section 4 and AR-10 say that the class `similar_entity_participation` is not granted: it has no fact set or decision table. The value stays in the code set and the gap is recorded.


## What the specification says

Section 4 lists the similar entity participation class. AR-10 does not give a test for it.

## The problem

The class has no fact set or decision path. A code set value is not evidence of eligibility.

## What this step did

AR-10 does not grant eligibility through this class. It still tests the classes that the specification defines.

## Proposed change to the specification

Add a verified decision table and the facts for this class, or remove the value from the code set and record the deferral.
