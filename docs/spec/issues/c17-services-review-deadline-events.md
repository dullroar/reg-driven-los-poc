---
id: c17-services-review-deadline-events
spec_ids: [DL-13, DL-15, DL-20, DL-33, N-03, N-11]
kind: unclear
status: applied
---
## What the specification says

Section 7.2 gives the events that meet the deadlines (for example `appraisal_notice_sent`, `committee_notice_sent`, `territory_requirement_met`). Section 8 gives the notices. `notices.csv` names one send event for each notice (for example `notice_sent:N-03`).

## The problem

For N-03 the deadline rows DL-13 and DL-15 wait for `appraisal_notice_sent`, but `notices.csv` records `notice_sent:N-03` on the send. No deadline waits for `notice_sent:N-03`. DL-33 waits for `territory_requirement_met`, which is a concurrence or a notice; a sent N-11 alone may not meet it. DL-20 waits for `committee_notice_sent`, and no section says which act records it. Also, the parameter `institution_address` that N-01 prints is in no file of `data/reference/parameters/`; tests add it.

## What this step did (the working assumption, the more restrictive reading)

`send_appraisal_rights_notice` sends N-03 and also records `appraisal_notice_sent`. `record_committee_notice_sent` records `committee_notice_sent` as a separate act. `send_territory_notice` records the fact `territory_notice_sent_on` and does not record `territory_requirement_met`. The `institution_address` parameter is not added (the step may not change data files).

## Proposed change to the specification

Make the event of each notice in `notices.csv` equal to the event that its deadline waits for, or list both. Say which act meets DL-33. Add `institution_address` to the list of institution parameters in section 1.1.

## Resolution

Applied. Section 6.2 says that the event of a send must be the event that its deadline waits for (or both are recorded), that `committee_notice_sent` is a separate act, and that `territory_requirement_met` meets DL-33 (a sent N-11 alone does not). Section 1.1 lists `institution_address`. The data work is in `c20-spec-revision-1-notice-facts-and-events` and `c20-spec-revision-1-institution-address-parameter`.
