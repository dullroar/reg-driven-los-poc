---
id: a16-hmda-reporting-year-event-production
spec_ids: ["081", "DL-32"]
kind: gap
status: deferred
---
## What the specification says

The annual HMDA submission duty uses `reporting_year_ended`. The submission deadline is March 1 of the following year, moved to the next Monday when March 1 falls on a weekend. [Regulation C § 1003.5(a)(1)(i) and (iii)](https://www.consumerfinance.gov/rules-policy/regulations/1003/5/).

## The problem

The demo can assess the annual deadline from an existing event and record evidence of an external submission for its exact reporting year. No public operation or daily job currently creates the year-end trigger. Recording an external submission does not itself say that a DL-32 row was created, and does not send a filing.

## What this step did

The checkpoint tests recorded submission evidence over ordinary and weekend deadlines without modeling a live filing or assigning a year-end event to an arbitrary application.

## Proposed change

Choose the institution-year source of the annual filing obligation and the role or scheduled job that records it once. Make the occurrence independent of the application chosen to view it. Preserve the ability to reconcile existing external evidence against the matching date and year.

## Resolution

Deferred. The controlled deadline and evidence tests exercise a known `reporting_year_ended` trigger. The live HTTP case verifies weekday and both weekend boundaries, recorded proof by year and idempotence without inventing a trigger or making a regulatory submission.
