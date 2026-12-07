---
id: f05-review-data-controls-report-lineage
spec_ids: [IC-4, G-08]
kind: unclear
status: deferred
---
## Resolution

Deferred (revision 2). Section 10, IC-4: the specification now defines the sources by field type and requires the version IDs to be stored with a locked row. The proof of concept does not store them for the HMDA register. The code follow-up is in `g01-spec-revision-2-code-followups.md`.


## What the specification says

IC-4 says every report attribute traces to fact versions through a determination. G-08 locks a quarter. Section 3.13 defines a snapshot for YBS flags but does not define one for the HMDA register.

## The problem

Some report fields copy facts. Some use parameters or calculations and have no determination of their own. An HMDA row in a locked quarter keeps its values. The system does not keep the input versions for all those values. A lookup of current facts can give a different answer from the locked row.

## What this step did

The open HMDA lineage query uses the same collateral and income selection as the report. It does not prove the source of a locked row. YBS still reads the booking snapshot. No synthetic determinations are added.

## Proposed change to the specification

Define sources by field type. Store the fact, parameter and determination version IDs used in a register row when it is built. Store all inputs to a calculated field. Keep that evidence with the locked row. For a direct copy, show the fact version without a synthetic determination.
