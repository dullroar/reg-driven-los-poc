---
id: c04-deadlines-engine-receipt-and-missing-determination
spec_ids: [DL-04, DL-06, DL-R2, DT-1]
kind: unclear
status: applied
---
## What the specification says

DL-04 has two parts: a revised Loan Estimate in 3 BD-G, and receipt at least 4 BD-P before consummation. DL-06 gives a new 3 BD-P wait after receipt of a corrected disclosure. DL-R2 takes the latest date of DL-02, DL-04, DL-05, DL-06, DL-14 and DL-16. DT-1 says that an indeterminate outcome is the most restrictive.

## The problem

1. The specification does not say what the DL-04 receipt wait runs from when the consumer receipt is not known. It also does not say how a deadline row with no date yet (receipt not on file) is shown.
2. The `applies_when` condition of a rule (for example `AR-04=covered`) has no stated reading when no determination exists yet.
3. DL-R2 reads rows by `method` `not_before`. DL-04 and DL-06 are described as functions.

## What this step did (the working assumption, the more restrictive reading)

1. DL-04 is two rows: `DL-04` (revised estimate due, a function) and `DL-04 receipt` (a `not_before` row, computed by a function). The receipt row appears only when the event `revised_le_received` is on file. Without `received_at` in its payload, receipt is presumed (CAL-2): 3 BD-P after the event day.
2. A condition with no determination counts as holding. This is the more restrictive reading. The row becomes `not_applicable` when a determination later says otherwise.
3. DL-06 and `DL-04 receipt` have `method` `not_before` and a function. The function decides the date.

## Proposed change to the specification

Say in DL-04 that the receipt wait is computed once the receipt event is known, and that receipt is presumed under CAL-2 when no actual receipt is recorded. Say in section 7.2 that a rule whose determination is missing applies.

## Resolution

Applied. The readings list after the table of 7.2 says that DL-04 has two rows, that receipt is presumed under CAL-2 when no actual receipt is recorded, that DL-06 and `DL-04 receipt` are `not_before` rows computed by a function, and that a rule with no determination applies (DT-1). The event `revised_le_received` is in 6.2.
