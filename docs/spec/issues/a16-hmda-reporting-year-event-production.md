---
id: a16-hmda-reporting-year-event-production
spec_ids: ["081", "DL-32"]
kind: gap
status: deferred
---
## What the specification says

The annual HMDA submission duty uses `reporting_year_ended`. The submission deadline is March 1 of the following year, moved to the next Monday when March 1 falls on a weekend. [Regulation C § 1003.5(a)(1)(i) and (iii)](https://www.consumerfinance.gov/rules-policy/regulations/1003/5/).

## The problem

The demo can assess the annual deadline from an existing event and record evidence of an external submission for its exact reporting year. At the earlier checkpoint, no public operation or daily job created the year-end trigger. Recording an external submission does not itself say that a DL-32 row was created, and does not send a filing.

## What this step did

The checkpoint tests recorded submission evidence over ordinary and weekend deadlines without modeling a live filing or assigning a year-end event to an arbitrary application.

## Proposed change

Choose the institution-year source of the annual filing obligation and the role or scheduled job that records it once. Make the occurrence independent of the application chosen to view it. Preserve the ability to reconcile existing external evidence against the matching date and year.

## Resolution

At the earlier checkpoint this issue was deferred. The controlled deadline and evidence tests exercise a known `reporting_year_ended` trigger. The live HTTP case verifies weekday and both weekend boundaries, recorded proof by year and idempotence without inventing a trigger or making a regulatory submission.

## Institution-year projection

The daily job records one event for each explicitly attested synthetic reporter institution and year after year end. The effective date is December 31. The job records the actual run and record times separately. A future job date cannot advance the clock. Unknown and nonreporter attestations do not create events. The event does not name an application.

A compliance user can record a synthetic scope attestation and an external submission attestation. Both name the institution and year. The system stores the author and the stated evidence. It does not verify those statements or determine real reporter eligibility. Missing submission evidence stays distinct from an attestation. The earlier year-only evidence remains separate because its institution is not known. The annual deadline remains a draft projection; it does not submit a report. The LAR remains global and is outside this step.
