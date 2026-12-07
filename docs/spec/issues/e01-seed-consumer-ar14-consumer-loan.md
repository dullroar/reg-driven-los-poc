---
id: e01-seed-consumer-ar14-consumer-loan
spec_ids: ["AR-14", "096"]
kind: unclear
status: applied
---
## What the specification says

Rule AR-14 gives the YBS flags (young, beginning and small farmer or rancher) of a credit request. The beginning flag reads `year_began_farming` of each tested individual.

## The problem

The specification does not say what AR-14 gives for a consumer loan to a person who does not farm. The rule runs for each credit request. A consumer applicant has no `year_began_farming`. The code gives `indeterminate` and opens a task to resolve the missing fact.

## What this step did

The consumer scenarios (s01, s10, s06, s09) set no `year_began_farming`. A fake farming year would make a consumer a "beginning farmer" in the data, which is false. So `expected.csv` of each scenario records `indeterminate` for AR-14. This is the more restrictive reading: the loan is not marked as not YBS.

## Proposed change

State that AR-14 does not apply (outcome `not_applicable`) when AR-01 is `consumer`, because YBS reporting covers agricultural credit only. Add the outcome to the rule and then remove the AR-14 lines from the `expected.csv` files of the consumer scenarios.

## Resolution

Revision 2 stated the target in the AR-14 section: `not_applicable` when AR-01 is `consumer`.

Applied in code by step `b05-ar14-consumer` of plan `role-pilot`. AR-14 gives `not_applicable` when AR-01 is `consumer`, and `indeterminate` when AR-01 is `indeterminate`. The `expected.csv` files of the four consumer scenarios record `not_applicable`. The AR-14 section of the specification still says that the proof of concept does not build this. A specification revision step must remove that text. The effect on booking is in `b05-ar14-consumer.md`.
