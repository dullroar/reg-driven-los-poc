---
id: audit-ybs-classification-evidence
spec_ids: [AR-14, 095, 103, 104]
kind: unclear
status: open
---

## What the specification says

AR-14 classifies the primary obligors using institution YBS definitions. The
booked-loan report uses frozen snapshots, with booking date selecting the period.
FCA's [YBS FAQ](https://www.fca.gov/bank-oversight/guidance-faqs/young-beginning-and-small-farmers-and-ranchers)
and [Bookletter BL-040](https://ww3.fca.gov/readingrm/Handbook/FCA%20Bookletters/BL-040%20REVISED.pdf)
are guidance used as institution policy. They are not statutory credit eligibility.

## The problem

`year_began_farming` has no month or day. The calendar-year approximation can
classify a person as beginning throughout a year even if ten years actually ended
earlier in that year. The institution must decide how to obtain and review a
precise start date and its policy for childhood experience. The newest income
statement is a proxy for normal annual gross cash farm income. It does not prove
that the amount is typical, current or correctly normalized for historical or
projected operations. It can also postdate a backdated origination. Evidence of
normal income and an as-of statement policy need a separate decision.

The 2026 FAQ leaves the definitions of closely held and material interest to
institution policy, and says not to recode existing loans. Counsel should confirm
how it applies before 2026 and how mixed entities and individual primary obligors
are classified. An absent ownership inventory is not proof that there is no
material owner. Income shares may overlap without a common source identifier.
The LOS checks whether a party is an individual or legal entity, and whether the
entity is closely held. It does not resolve a separate entity-kind question for
trusts or succession structures. Those classifications need policy review.

The LOS booked-loan report is an internal subset, not the annual FCA filing. It
selects the booking period; commitments, participations, portfolio and historical
servicing data need other sources. A current classification does not establish
that the association complies with its YBS program duties. Earlier frozen booking
snapshots are not rewritten when facts, policies or rules change.

## What this step did

Use each recorded loan's actual consummation date before a projected date, and
select dated classification parameters at that date. A first loan fact causes a
rule refresh before booking. Review contradictory loan dates and impossible birth
or farming-start dates. A closely held entity that signs alone uses its own income
for Small, independently of whether an owner supplies Young or Beginning.

## Proposed change

Set policy and collect dated experience and normal-income evidence. Define mixed
entity and historical FAQ handling with counsel. Reconcile the booked-loan subset
against the annual reporting instructions and the wider portfolio. Preserve
historical snapshots and disclose any correction process separately.
