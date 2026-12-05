---
id: f04-review-workflow-denial-gate
spec_ids: [G-03, CD-1, CD-2, IC-1]
kind: unclear
status: open
---

## What the specification says

G-03 applies before a credit decision. Its conditions include borrower eligibility, permitted financing, and exposure within the lending limit.

## The problem

A failed condition can be the reason for a denial. If every approval condition also applies to denial, the system can prevent that denial and its notice.

## What this step did (the working assumption, the more restrictive reading)

Keep the approval conditions for offers and approvals. Preserve the existing denial path. It requires the workflow state, decision authority, separation of duties, and adverse reasons. G-04 still controls the notice.

## Proposed change to the specification

List the conditions that apply to every credit decision. Separately list the conditions that apply only to a decision to offer credit. State how to record an authorized denial when no exposure can be approved.
