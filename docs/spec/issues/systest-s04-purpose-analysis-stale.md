---
id: systest-s04-purpose-analysis-stale
spec_ids: ["AR-01", "009", "AT-20", "F-4"]
kind: gap
status: applied
---
## What the specification says

AR-01: the primary purpose is the class that holds the majority of proceeds, unless a documented analysis concludes otherwise. Where the allocation is mixed, a named person records the conclusion and the reasons. AT-20: when a purpose allocation edit makes consumer use primary, AR-03 re-evaluates to `covered`.

## The problem

The specification does not say when a documented analysis stops being valid. System test cycle 1 (finding SYS-D04, case EC-15) recorded an analysis and then changed the allocations. The old analysis still decided AR-01, and AR-03 stayed exempt.

## What this step did (the working assumption, the more restrictive reading)

An analysis decides AR-01 only when it was recorded after the current value of each `amount`, `purpose_class` and `use_of_proceeds` fact of the purpose allocations of the credit request. The order of recording decides, not the clock time. Any new value counts, also a small one and also a change back to an earlier value. A new allocation row counts too, at the next run of the rules.

When the analysis is old:

- A mixed allocation gives `indeterminate`. The missing fact is `primary_purpose_analysis`, so the engine opens a task.
- One purpose class with all the proceeds needs no analysis. The class decides.
- One exception: the old analysis said `consumer` and the one class is not consumer. The result is then `indeterminate`, so that Regulation Z coverage does not stop with no new analysis.

A record with the same value as the current analysis makes no new fact version. To confirm an old conclusion, the analyst records new reasons.

## Proposed change to the specification

Add to AR-01: "An analysis applies to the purpose allocations on file when it is recorded. After a change of an amount, a purpose class or a use of proceeds, a named person records a new analysis." Say if a change below a stated size can keep the old analysis. Say how an analyst confirms a conclusion with no other change.

## Resolution

Applied in revision 4 under owner decision D-6. The specification records the policy and the distinct source predicates. Implementation and tests follow in the named product step. See `plans/demo-correctness/records/a01-source-audit.md` for qualifications and counsel questions.
