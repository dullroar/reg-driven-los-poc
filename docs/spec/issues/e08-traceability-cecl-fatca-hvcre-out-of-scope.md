---
id: e08-traceability-cecl-fatca-hvcre-out-of-scope
spec_ids: ["150", "181", "182", "189", "191", "192", "193", "194", "209"]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). Scope limitations: the table "Out of scope for a first release" names CECL, FATCA, HVCRE reclassification and stock accounting and says what a real system needs.

## What the specification says

Part I lists CECL measurement (183 to 197), FATCA (176 to 182), HVCRE reclassification (150) and the accounting of borrower stock (209).

## The problem

These requirements need models, ledgers or external classification that the proof of concept does not have. The specification does not say that a first release can leave them out.

## What this step did (the working assumption)

The nine IDs above are in `docs/spec/deferred.csv`. The CECL and FATCA IDs that already have a data row or code keep their markers.

## Proposed change to the specification

State that CECL calculation, FATCA classification, HVCRE reclassification and stock accounting are out of scope for a first release. Say what a real system needs.
