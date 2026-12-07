---
id: f03-review-deadlines-settlement-event
spec_ids: [DL-07b]
kind: gap
status: applied
---
## Resolution

Applied (revision 2). Section 7.2, "DL-07b": the event `post_consummation_event_info` carries `settlement_event_on`. The time at which the creditor learns of the event is kept apart.


## What the specification says

Section 7.2 gives a 30-day window for the settlement event and 30 days from receipt of information to give the correction.

## The problem

The two dates can differ. The event contract does not name a field for the date of the settlement event.

## What this step did (the working assumption, the more restrictive reading)

Read the optional `settlement_event_on` payload date. When that date is missing, keep the duty open if information arrived on or after consummation. Do not use the information date to find that the settlement event was outside the window.

## Proposed change to the specification

Define the `post_consummation_event_info` event and its settlement event date. Keep the time the creditor learns of the event separate.
