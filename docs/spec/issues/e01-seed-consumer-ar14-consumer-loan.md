---
id: e01-seed-consumer-ar14-consumer-loan
spec_ids: ["AR-14", "096"]
kind: unclear
status: deferred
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

Deferred (revision 2). The specification now states the target in the AR-14 section: `not_applicable` when AR-01 is `consumer`. It also states that the proof of concept gives `indeterminate`, which is the more restrictive reading. The follow-up for code is in `g01-spec-revision-2-code-followups.md`: add the outcome to the rule and remove the AR-14 lines from the `expected.csv` files of the consumer scenarios.
