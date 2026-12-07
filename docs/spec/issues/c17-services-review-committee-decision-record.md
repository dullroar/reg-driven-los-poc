---
id: c17-services-review-committee-decision-record
spec_ids: [DL-21, N-09, WF-2]
kind: gap
status: applied
---
## What the specification says

N-09 states the committee decision and its reasons. WF-2 says that the first `action_taken` stays when a review reverses a denial. Section 3.11 defines `credit_decision` for the credit decision (CD-1, IC-1).

## The problem

The specification does not say if a committee decision is a `credit_decision` record. If it is, it needs a risk rating, a delegation and the gate G-03, and the state diagram has no arrow from `under_review` to `approved`. The step interface also gives `committee_decision(rt, application_id, upheld, reasons, *, by)` with no risk rating. The data function `n09_data` reads the latest `credit_decision`, so it would print the first denial and not the committee decision.

## What this step did (the working assumption, the more restrictive reading)

`committee_decision` writes no `credit_decision` row. It builds the N-09 data itself ("Denial upheld" or "Denial reversed", and the ranked `DenialReason` codes for an upheld denial), sends N-09, records the event `committee_decision_made` and moves the application: `denied` when upheld, `underwriting` when reversed. The first `action_taken` stays. A new credit decision after a reversal goes through `record_decision` as usual.

## Proposed change to the specification

State in section 3.11 that a committee decision is an event with a payload and not a `credit_decision`, or add the attributes that a committee decision needs. Say which record `n09_data` must read.

## Resolution

Applied, by the first option. Section 3.11 says that a committee decision is the event `committee_decision_made` with a payload, not a `credit_decision`, and what happens to the application state. Section 8 says that N-09 reads this event. The current `n09_data` reads the latest `credit_decision`; the notice function builds its own data for the committee decision. If `n09_data` must read the event too, a later code step must change it.
