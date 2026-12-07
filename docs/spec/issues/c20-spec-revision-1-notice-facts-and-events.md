---
id: c20-spec-revision-1-notice-facts-and-events
spec_ids: ["N-04", "N-03", "DL-13", "DL-15", "6.2"]
kind: improvement
status: deferred
---
## What the specification says

Section 8 now states the readings of N-04 and N-06. Section 6.2 now says that the event of a notice send must be the event that its deadline waits for.

## The problem

- The catalog has no attribute or parameter for the borrower rights of a loan option, the source of an external index, or the time of the written notice of a rate change. N-04 uses fixed sentences.
- `notices.csv` records `notice_sent:N-03` on the send. The deadlines DL-13 and DL-15 wait for `appraisal_notice_sent`. The send function records both, but the data file does not say so.

## What this step did

The specification states the readings. This step may not change data or code.

## Proposed change

Add the attributes or parameters for the option rights, the index source and the notice time. Make the `notices.csv` send event equal to the event of its deadline, or list both.

## Resolution

Deferred. The operator or a later step owns the data. A person must also read the wording of N-04 and N-06 against 12 CFR 617.7120, 617.7130 and 614.4955. Raised by the issues `c10-notices-rest-n04-n06-readings` and `c17-services-review-deadline-events`.
