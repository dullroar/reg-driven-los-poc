---
id: k01-walk-findings-denied-closing-duties
spec_ids: [DL-25, DL-30, AR-18]
kind: gap
status: applied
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

## Resolution

Owner decision of 2026-12-08, applied to the specification (revision 3). It is marked **[P: owner decision 2026-12-08; counsel to confirm]** in the specification. Option (b) chosen: after a denial or a withdrawal, a "before closing" duty that needs a closing is `not_applicable`: DL-25, and DL-30 after an adverse action notice under section 615(a) of the FCRA (§ 1022.74(b) **[V]**). The spec names the duties that stay due (copies of valuations, the notice of action after a denial, the clocks of the review, the register duties) and keeps the owner decision of 2026-12-07 that due notices show on a work list. Applied in section 7.2 ("Rows after a denial or a withdrawal"). The status of the other rows that wait for a closing is not set by this decision. Code follow-up: `s01-spec-revision-3-code-followups`, item 15.

Owner decision of 2026-12-08: DL-24 (the effective interest rate disclosure, due no later than loan closing, § 617.7105) is also `not_applicable` after a denial or a withdrawal, like DL-25. Section 7.2 says so. Code follow-up: item 18 of `s01-spec-revision-3-code-followups`.
