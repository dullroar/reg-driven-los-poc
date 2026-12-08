---
id: b05-ar14-consumer
spec_ids: ["AR-14", "G-07", "095", "103"]
kind: gap
status: applied
---
## What the specification says

Gate G-07 (section 10) books a loan only when the YBS flags are assigned. Section 5, AR-14, gives as a target that the rule is `not_applicable` when AR-01 is `consumer`, because YBS reporting covers agricultural credit only. The loan record has `ybs_young`, `ybs_beginning` and `ybs_small`, which are copied at booking from the current AR-14 determination.

## The problem

The specification does not say what G-07, the loan record, the origination snapshot and the YBS report do when AR-14 is `not_applicable`. Such a determination has no flags. Thus G-07 can never pass for a consumer loan, unless a person overrides AR-14 to `ybs` or `not_ybs`.

## What this step did (the working assumption, the more restrictive reading)

Step `b05-ar14-consumer` made AR-14 give `not_applicable` for a consumer loan. When the effective outcome of AR-14 is `not_applicable`, booking assigns no YBS flags, G-07 does not ask for them, and the YBS report does not count the loan and does not list it under `unflagged`. An absent determination and `indeterminate` still block booking.

## Proposed change to the specification

Say in G-07 and in the loan record: the YBS flags are necessary only when AR-14 applies. When the effective outcome of AR-14 is `not_applicable`, booking assigns no flags and G-07 does not ask for them. The YBS report does not count the loan, and does not list it as a loan with missing flags. An `indeterminate` outcome still blocks.

## Resolution

Applied in revision 3. Section 5, AR-14, "Consumer loan". Section 7.3, G-07.
