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

## What this step did (previous working behavior)

An analysis decides AR-01 only when it was recorded after the current value of each `amount`, `purpose_class` and `use_of_proceeds` fact of the purpose allocations of the credit request. The order of recording decides, not the clock time. Any new value counts, also a small one and also a change back to an earlier value. A new allocation row counts too, at the next run of the rules.

When the analysis is old:

- A mixed allocation gives `indeterminate`. The missing fact is `primary_purpose_analysis`, so the engine opens a task.
- One purpose class with all the proceeds needs no analysis. The class decides.
- One exception: the old analysis said `consumer` and the one class is not consumer. The result is then `indeterminate`, so that Regulation Z coverage does not stop with no new analysis.

A record with the same value as the current analysis makes no new fact version. To confirm an old conclusion, the analyst records new reasons.

## Proposed change to the specification

Add to AR-01: "An analysis applies to the purpose allocations on file when it is recorded. After a change of an amount, a purpose class or a use of proceeds, a named person records a new analysis." Say if a change below a stated size can keep the old analysis. Say how an analyst confirms a conclusion with no other change.

## Resolution

Applied in revision 4 under owner decision D-6 and implemented in `a10-purpose-analysis`. An existing analysis is stale when the current allocation membership or one of its recorded fact versions changes. AR-01 stays indeterminate even if the changed allocation contains only one class. AR-03 waits on the actual revised analysis. Repeating an equal allocation value does not create a version or open a task.

An authorized loan officer or underwriter can confirm the existing conclusion and reasons or replace them. The operation records the authenticated analyst and the current allocation versions. An affirmation after an edit creates a new version while preserving the earlier one, even if the conclusion and reasons are unchanged. A stale analysis from an older record without allocation versions must be reviewed. The pending purpose-review task goes to underwriting and closes when a current analysis is on file.

The stale-analysis control is a demo policy for preserving the analysis trail. It does not turn a majority of proceeds into a legal safe harbor. See [Regulation Z comment 3(a)-3](https://www.consumerfinance.gov/rules-policy/regulations/1026/3/#3-a-Interp-3) for the factors in assessing acquisitions.
