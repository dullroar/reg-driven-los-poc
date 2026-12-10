---
id: f03-review-deadlines-completion-evidence
spec_ids: [DL-07a, DL-07b, DL-11, DL-14b, DL-16, DL-31, DL-32]
kind: gap
status: applied
---
## Resolution

Deferred (revision 2). Section 7.2 states the reading: no completion is inferred, and a clock with no stop evidence stays open. It also states that each clock needs a completion event and an act. Who defines the events: the operator, with the institution, in a later revision. The code follow-up is in `g01-spec-revision-2-code-followups.md`.


Update (plan `role-pilot`, step `b03-deadlines-final-status`):

- DL-14b: the row ends when the copy of each completed valuation went out (`appraisal_copy_delivered`).
- DL-16: the copy row already ends with the delivery of the copy of that valuation. The row "DL-16 not closed" now ends in the same way as DL-14b.
- DL-07a, DL-07b, DL-11, DL-31 and DL-32: no change. The product records no event that proves the act. See `b03-deadlines-final-status.md`.

Update (`demo-correctness`, `a12-completion-events`): the new acts record an exact legal duty and its trigger, not an application-wide assertion. DL-07a records both the excess refund and the corrected disclosure, with the later act determining completion. DL-07b preserves the settlement date, sufficient information receipt and delivery separately. DL-11 ties the delivered reasons to the applicant's request and notice. DL-14b and DL-16 bind completed valuation copies to the required versions and verify delivery dates and recipients. DL-31 retains the exact stored register row and lineage for the recorded final action. DL-32 records separately evidenced external annual submission for the institution and filing year. Building, downloading, and locking do not establish filing. On-time evidence meets its occurrence, and a late act retains the original due date and missed status.

These are evidence-recording acts. They do not independently verify outside document contents, transmit a filing, or replace the product's separately reviewed applicability rules or reporting action-date model. The current consummation event does not attribute its evidence to individual loans in a multi-request file. The matching TRID acts leave those ambiguous cases unresolved rather than applying one request's correction to the whole file. Reprojection retires earlier clocks based solely on a list send or a credit decision without deleting their dates or source events.

## What the specification says

These deadlines name outcomes such as a refund and corrected disclosure, a statement of reasons, copies of appraisals when a loan will not close, and the recording or submission of a register.

## The problem

The event catalog does not say what evidence satisfies each of these clocks. For example, a corrected disclosure alone does not prove a refund. One appraisal copy does not prove that all copies went to the applicant. An export of a register does not prove submission. Without completion events, an applicable deadline can stay open even when staff did the work.

## What this step did (the working assumption, the more restrictive reading)

Do not infer completion from an unrelated activity. Keep the clocks open when there is no defined stop evidence.

## Proposed change to the specification

Define the stop evidence and the act that records it for each clock. Define how to match evidence to each refund, valuation, register row, and filing year.
