---
id: f05-review-data-controls-report-lineage
spec_ids: [IC-4, G-08]
kind: unclear
status: applied
---
## Resolution

Applied for new locked HMDA rows in a06-register-lineage. Section 10, IC-4 defines the sources by field type. The register build stores each row with the exact fact, parameter and determination version IDs it used. A direct fact copy needs no synthetic determination. A source that is not a fact uses its actual record identifier or an explicit basis. A missing fact does not get an invented version.


## What the specification says

IC-4 says every report attribute traces to fact versions through a determination. G-08 locks a quarter. Section 3.13 defines a snapshot for YBS flags but does not define one for the HMDA register.

## The problem

Some report fields copy facts. Some use parameters or calculations and have no determination of their own. An HMDA row in a locked quarter keeps its values. The system does not keep the input versions for all those values. A lookup of current facts can give a different answer from the locked row.

## What this step did

The open HMDA lineage query uses the same collateral and income selection as the report. It does not prove the source of a locked row. YBS still reads the booking snapshot. No synthetic determinations are added.

## Proposed change to the specification

Define sources by field type. Store the fact, parameter and determination version IDs used in a register row when it is built. Store all inputs to a calculated field. Keep that evidence with the locked row. For a direct copy, show the fact version without a synthetic determination.

## Implementation

The build stores register values and evidence in one transaction. G-08 refuses a new lock if a stored field has no captured evidence. The database prevents a locked quarter, its rows or their captured evidence from changing. An open row with missing evidence must be rebuilt. Run `init-db` to install the new table and its controls in an existing database. Previously locked rows are preserved. If they have no captured evidence, lineage is unavailable for them. The system does not fill that gap with current values.

Lineage for a locked row reads the saved values and follows the captured version IDs. It does not include later supersession timestamps in the locked view. It does not guess earlier determination IDs that were not recorded. A fact version from monitoring information remains restricted to the Compliance Specialist role and its access is logged. This preserves the original register row. It does not freeze the institution's later annual transmittal profile or certify a filing.
