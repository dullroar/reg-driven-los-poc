---
id: c10-notices-rest-n04-n06-readings
spec_ids: [N-04, N-06, N-09, N-11]
kind: unclear
status: applied
---
## What the specification says

N-04 needs "the loan options available with the terms and borrower rights for each", and, for an external index, "how to obtain index information and when written notice of changes will be given". N-06 needs "whether federal disaster relief may be available". N-09 is the committee decision with reasons.

## The problem

1. The catalog has no attribute for the borrower rights of a loan option. The catalog has no attribute for the source of an external index. No parameter gives the time of the written notice of a rate change.
2. Whether federal disaster relief is available depends on the NFIP status of the community. The specification does not say how to word the two cases.
3. N-09 does not say which credit decision it reports when an application has more than one.
4. A credit request that is not fixed (adjustable, variable administered or step) needs the facts of an adjustable rate.

## What this step did (the more restrictive reading)

1. The rights of an option are two fixed sentences (explanation on request, the right to decline and choose another option) and the prepayment terms. The index text says that the borrower can ask the institution for the index information and that written notice comes before the new rate takes effect. It gives no number of days.
2. N-06 prints "may be available" when the community takes part in the NFIP and "may not be available" when it does not. The data function stops when the NFIP status is not Y or N.
3. N-09 reports the credit decision with the latest `decided_at` (the highest ID when the time ties). An adverse decision needs a ranked reason.
4. N-04 asks for the adjustable-rate facts when the rate type is not `fixed`. A missing fact stops the notice.

## Action needed

The operator should add attributes or parameters for the option rights, the index source and the notice time. A person should read the wording of N-04 and N-06 against 12 CFR 617.7120, 617.7130 and 614.4955.

## Proposed change

State the readings of N-04, N-06 and N-09 in section 8, and add the missing attributes or parameters.

## Resolution

Applied in part. Section 8 states the readings of N-04, N-06 and N-09 (the fixed rights sentences, the "may be available" wording tied to NFIP status, the latest committee decision event, the adjustable-rate facts). The new attributes and parameters need data work: see `c20-spec-revision-1-notice-facts-and-events`. A person must still read the wording against the three regulations.
