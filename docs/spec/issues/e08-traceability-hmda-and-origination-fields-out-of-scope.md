---
id: e08-traceability-hmda-and-origination-fields-out-of-scope
spec_ids: ["027", "028", "038", "041", "106", "107", "110", "111", "113", "114", "116", "117", "118", "119", "120", "132"]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). Scope limitations: the table "Out of scope for a first release" names the group of the 16 HMDA and origination fields.

## What the specification says

Part I lists these requirements as data or duties of origination: credit enhancements, branch and officer, debt-to-income ratio, classifications, several HMDA fields and the escrow estimate.

## The problem

The specification does not say which requirements a first release must build. The proof of concept does not build these 16. It builds the HMDA fields of AR-08 only. Nothing in the repository says that the other fields are out of scope.

## What this step did (the working assumption)

Each ID is in `docs/spec/deferred.csv` with a reason. No marker claims code that does not exist.

## Proposed change to the specification

Add a list of requirements that are out of scope for a first release. Name each group. A reader can then tell a gap from a choice.
