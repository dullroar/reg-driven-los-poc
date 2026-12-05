---
id: f02-review-rules-fca-flood-building-data
spec_ids: [AR-16, OI-05, 160]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). AR-16 has a reading of the per-building limit and cap. The allocation of the loan-level cap across structures, and own unit count and flood determination for each structure, stay open as a stated gap. The code follow-up is in `g01-spec-revision-2-code-followups.md`.


## What the specification says

AR-16 needs the NFIP limit by property type. OI-05 uses a limit for each building and caps the sum at the loan balance.

## The problem

The structure records have no unit count or flood zone of their own. The rule runs per collateral link, but the cap is for the loan. The specification does not say how to allocate coverage across links.

## What this step did

The rule applies a separate limit and cap to each covered building on one collateral link. Non-residential structures use the non-residential limit. Residential structures use the unit count and flood determination of their collateral.

## Proposed change to the specification

Give each structure its own unit count and flood determination. Define how to allocate the loan-level cap among all covered structures, including those on different collateral links.
