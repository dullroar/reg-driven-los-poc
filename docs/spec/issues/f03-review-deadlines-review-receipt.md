---
id: f03-review-deadlines-review-receipt
spec_ids: [DL-19, EV-11, EV-13]
kind: contradiction
status: applied
---
## Resolution

Applied (revision 2) as proposed. Section 7.2, "Clock of DL-19": the fallback to the send day is removed. A receipt event carries its date and basis. The code already builds the restrictive reading.


## What the specification says

Sections 6.2 and 7.2 start DL-19 when the applicant receives the notice. Section 6.2 distinguishes the send event from the receipt event. The later reading in section 7.2 lets the system use the event day when only delivery is known.

## The problem

The system cannot tell that an EV-11 send without `received_at` proves delivery to the applicant. A mailed notice can arrive days after the send.

## What this step did (the working assumption, the more restrictive reading)

Do not start DL-19 from a send alone. Use the receipt day and count 30 calendar days. A timely written request stops the clock.

## Proposed change to the specification

Remove the fallback to the send day. If an act proves delivery to the applicant, record it as a receipt with its date and basis.
