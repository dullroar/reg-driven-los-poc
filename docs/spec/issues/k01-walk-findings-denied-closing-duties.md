---
id: k01-walk-findings-denied-closing-duties
spec_ids: [DL-25, DL-30, AR-18]
kind: gap
status: open
---
## What the specification says

Section 7.2 gives DL-25 as "no later than loan closing" and DL-30 as "before consummation".
It does not say which status such a row has when the application is denied or withdrawn.

## The problem

A denied application shows DL-25 and DL-30 as `open`, and it shows an open task for AR-18. No loan closes.
The owner decision of 2026-12-07 puts each open legal deadline that ends with a notice, a disclosure or a copy
on a work list, also for a denied application. Thus such a row can stay on a work list.

A denial can still need a notice to the applicant, for example about the use of a credit score. The step cannot
decide which rows end with a denial.

## What this step did (the working assumption, the more restrictive reading)

No change. Each row stays `open` and visible.

## Proposed change to the specification

State, for each duty "before closing" or "before consummation", the status of its row after a denial or a
withdrawal. Name the duties that stay due.
