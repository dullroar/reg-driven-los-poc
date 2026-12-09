---
id: k01-walk-findings-complete-application
spec_ids: ["059"]
kind: gap
status: applied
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

Owner decision of 2026-12-08, applied to the specification (revision 3). It is marked **[P: owner decision 2026-12-08; counsel to confirm]** in the specification. Option (b) chosen: before a user can mark an application complete, the system requires at least one party and one credit request. The checklist of the institution (option c) stays a later step. Applied in section 3.3 ("Mark an application complete"). Code follow-up: `s01-spec-revision-3-code-followups`, item 11. The mark-complete service (`src/los/services/intake.py`, `mark_complete`) checks only the status now.
