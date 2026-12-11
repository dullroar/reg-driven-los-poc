---
id: t06-calculation-scope
spec_ids: [050]
kind: gap
status: open
---

## What the specification says

Compute loan calculations and projected payments from the transaction facts.

## The problem

The pricing record does not yet model all payment allocations or conditional adjustable-rate projections. A scheduled component record must not stand in for evidence of rate changes, fees paid by others or credits.

## What this step did (the working assumption, the more restrictive reading)

The initial calculation record accepts a complete fixed-rate monthly schedule and complete borrower-paid fee allocations. It records the input fact versions. It refuses financed fees, mortgage insurance, specific credits and adjustable-rate schedules. The separate adjustable-rate helper does not establish a disclosure projection.

## Proposed change to the specification

Define the evidence and allocation rules for each unsupported case. Verify the calculated results and projected ranges against the governing disclosures.
