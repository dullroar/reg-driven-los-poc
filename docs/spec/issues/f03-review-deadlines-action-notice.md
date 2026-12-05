---
id: f03-review-deadlines-action-notice
spec_ids: [DL-08, EV-10, EV-11]
kind: contradiction
status: applied
---
## Resolution

Applied (revision 2) as proposed. Section 6.2: EV-10 no longer stops DL-08; the send of EV-11 does. Section 7.2 has the reading. The code already builds it.


## What the specification says

Section 7.2 requires notice to the applicant within 30 calendar days of application completion. Section 6.2 lists the decision itself (EV-10) as the stop event for DL-08.

## The problem

A decision can be recorded without notice to the applicant. Stopping the clock at the decision hides an unsent or late notice.

## What this step did (the working assumption, the more restrictive reading)

EV-10 does not stop DL-08. The EV-11 send stops it. Keep the later receipt event separate.

## Proposed change to the specification

Move the DL-08 stop from EV-10 to the send form of EV-11 in section 6.2.
