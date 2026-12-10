---
id: e01-seed-consumer-ar14-consumer-loan
spec_ids: ["AR-14", "096"]
kind: unclear
status: applied
---
## What the specification says

Rule AR-14 gives the YBS flags (young, beginning and small farmer or rancher) of a credit request. The beginning flag reads `year_began_farming` of each tested individual.

## The problem

The original specification did not say what AR-14 gives for a consumer loan to a person who does not farm. The rule looked for `year_began_farming` even in a documented non-farm scenario and opened a task when that fact was missing.

## What this step did

The consumer scenarios (s01, s10, s06, s09) set no `year_began_farming`. A fake farming year would make a consumer a "beginning farmer" in the data, which is false. So `expected.csv` of each scenario records `indeterminate` for AR-14. This is the more restrictive reading: the loan is not marked as not YBS.

## Proposed change

Decide the rule from documented YBS reporting scope, independent of the Regulation Z purpose classification. Distinguish a documented non-farm rural-home exclusion from an incomplete assessment or a separately eligible farmer loan.

## Resolution

Revision 2 and `b05-ar14-consumer` of plan `role-pilot` made a consumer purpose sufficient to exclude the loan. Revision 4 and `a11-ybs-delegation` replace that shortcut. The documented non-farm rural-home case remains `not_applicable`. A separately eligible farmer's consumer-purpose loan is evaluated when there is supported lending authority and filing classification. Missing borrower, authority, loan/record class or applicable-year evidence leaves an unresolved scope, not a verified negative or a verified YBS result.

For demo data, record `fca_lending_authority` separately from the `ybs_reporting_basis` record. The supported reporting evidence uses `title_i` or `title_ii` and the `loan` record type. The producer inclusion models `real_estate_mortgage`, `production_intermediate_term` and `processing_marketing`. The documented non-farm exclusion uses `rural_home`. The record also names the filing year, treatment and supporting document.

Section 613.3000 permits financing a bona fide farmer's other credit needs. The FCA's YBS Q&A separately considers primary obligors and lending authority, loan and record types, and applicable annual reporting instructions. The recorded demo evidence illustrates those distinctions. It is not a verified catalog of reporting-year exclusions or a basis to file. [12 CFR 613.3000](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-613/subpart-A/section-613.3000) and [FCA YBS Q&A, especially questions 1, 7, 9 and 11](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers).
