---
id: t08-historical-offer-boundary
spec_ids: [N-08]
kind: unclear
status: deferred
---

## What the specification says

A revision retains the earlier disclosure and its reason. The offer expiry is
blank on a revision after timely intent to proceed.

## The problem

A historical summary may not state the original cost offer expiry. An
application-level intent event may not identify one of multiple requests.
These records do not establish which offer an intent accepted.

## What this step did (the working assumption, the more restrictive reading)

The revision requires the original sent notice to contain the cost offer
expiry. It does not infer or add one to a historical notice. A new
request-scoped notice after an unscoped historical notice carries a baseline
review flag and does not claim to revise that record. An unscoped intent
can apply only when the application has one request. With several requests,
the intent must identify the request before it removes the offer expiry.

## Proposed change to the specification

Confirm the evidence and review process for a historical notice that lacks
original offer terms, and for an intent event on a multi-request application.

## Resolution

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.
