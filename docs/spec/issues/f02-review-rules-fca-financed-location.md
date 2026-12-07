---
id: f02-review-rules-fca-financed-location
spec_ids: [AR-12, 090]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). AR-12 has a reading: a financed operation is a property that a use of proceeds names; a lien alone does not make an operation; a missing county gives `indeterminate`.


## What the specification says

AR-12 uses the location of each financed operation. Section 3.5 records the county of collateral.

## The problem

Section 3.4 can link a use of proceeds to a property. AR-12 does not say whether this property is an operation. A property that only secures the loan is not necessarily one that the loan finances.

## What this step did

The rule includes each property that a use of proceeds names. It does not infer an operation from a lien alone. When the named property has no county, the rule is indeterminate.

## Proposed change to the specification

Define a financed operation. State whether a property named in a use of proceeds counts. Specify the source of the county for property that does not secure the loan.
