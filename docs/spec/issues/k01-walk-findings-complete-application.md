---
id: k01-walk-findings-complete-application
spec_ids: ["059"]
kind: gap
status: deferred
---
## What the specification says

The lender marks an application complete. That day starts the deadlines for the notice of action.

## The problem

The specification does not say what an application must hold before the lender can mark it complete. The product
accepts an application with no party and no credit request.

## What this step did (the working assumption, the more restrictive reading)

The product did not change. A mark of completeness starts the legal deadlines, so it is the earlier start. The job
aid says that the product does not check the content.

## Proposed change to the specification

The owner decides the minimum content of a complete application, or says that the institution's procedures decide.

## Resolution

Deferred: owner to decide. No change. Section 3.3 already says that an application is complete when the institution has all the information that it regularly obtains and considers. The institution has not listed that information.

Question: what must an application hold before a user can mark it complete? Options: (a) the procedures decide, with no system check; (b) the system requires at least one party and one credit request; (c) the institution gives a checklist that the system checks.
