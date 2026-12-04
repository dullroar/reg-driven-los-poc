---
id: a03-institution-legal-interpretation
spec_ids: [OI-01, OI-04, OI-05, OI-07, OI-08, OI-12]
kind: improvement
status: applied
---
## What the specification says

Part III lists six open legal questions (OI-01, OI-04, OI-05, OI-07, OI-08 and OI-12). Each has a default and an owner. None has an answer.

## The problem

The proof of concept needs an answer to build and to demonstrate. No counsel has given one.

## What this step did (the working assumption, the more restrictive reading)

The project adopted a working answer for each item. See `docs/institution/decisions.md` for the basis and the sources.

- OI-01: the institution reports closed-end loans under HMDA. It does not report open-end lines.
- OI-04: the general business day (Monday to Friday, without observed federal holidays and closed days). Saturday does not count.
- OI-05: required flood coverage is capped at insurable value. With several buildings, compute each, add, and cap at the loan balance.
- OI-07: record the Reg Z comment 3(a)-3 factors, the written statement of purpose and the homestead share of value.
- OI-08: loans are held in portfolio as small-creditor portfolio qualified mortgages.
- OI-12: a reduced approval is an adverse credit decision and a counteroffer. One combined notice.

## Proposed change to the specification

Add to each row of Part III the working answer of the proof of concept as an "adopted for the proof of concept" note. State that a counsel must confirm each one. Do not remove the open status of the item.

## Resolution

Applied. Part III has the six working answers under "Questions of legal interpretation". The note says "adopted for the proof of concept; counsel to confirm". The questions stay open, and the "Working assumption" column keeps the default of the specification.
