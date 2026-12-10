---
id: f03-review-deadlines-review-events
spec_ids: [DL-20, DL-21, DL-23]
kind: contradiction
status: applied
---
## Resolution

Applied (revision 2). Section 7.2, DL-20 to DL-23: the schedule gives DL-20 and the notice send stops it; the proof for DL-21 is a decision or meeting event; a separate `evaluator_list_received` event is needed for DL-23. The event `evaluator_list_received` is not built; the follow-up is in `g01-spec-revision-2-code-followups.md`.

Update (`demo-correctness`, `a12-completion-events`): a linked `evaluator_list_received` event now starts DL-23 on actual receipt. The list-send and historical selection events do not close it. Record an actual written contract for an evaluator from the received list. The act retains the applicant, named evaluator, contract evidence and an attestation to the lender's standards. A late contract stays visible without changing the deadline or converting the missed result to met. The current list operation records three named evaluators without independently verifying their prior approval.

## What the specification says

DL-20 gives a deadline before the committee meeting. DL-21 gives a deadline after the meeting. DL-23 counts from receipt of the evaluator list. Section 7.2 also lists the notice send, the scheduled meeting, and the list provided as triggers.

## The problem

A send cannot start the clock that tells staff when to send that notice. A scheduled meeting does not prove the meeting occurred on that date. Sending a list does not prove receipt when the list was mailed.

## What this step did (the working assumption, the more restrictive reading)

Keep the pre-meeting notice date based on the schedule and do not extend the committee decision date without evidence. The current evaluator list event represents provision of the list. It does not record a separate receipt.

## Proposed change to the specification

Use the schedule to compute DL-20 and the notice send to stop it. Define the event that proves the actual meeting for DL-21. Define a separate evaluator list receipt event for DL-23, and do not close the applicant's window on a send date alone.
