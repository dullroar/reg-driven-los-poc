---
id: e08-traceability-call-report-and-reconciliation-out-of-scope
spec_ids: ["215", "216", "218", "221", "223", "224", "225"]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). Scope limitations: the table "Out of scope for a first release" names the ledger reconciliation and Call Report group and says what a real system must send.

## What the specification says

Part I lists the subledger-to-general-ledger reconciliation (215) and the Call Report and capital reporting data (216 to 225).

## The problem

The proof of concept has no general ledger feed and no Call Report extract. The specification does not say that these are out of scope for a first release.

## What this step did (the working assumption)

The seven IDs are in `docs/spec/deferred.csv`. The interface control of IC-5 is built and carries 213.

## Proposed change to the specification

State that the ledger reconciliation and the Call Report data are out of scope for a first release. List the data that a real system must send.
