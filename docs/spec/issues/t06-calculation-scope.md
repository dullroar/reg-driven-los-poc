---
id: t06-calculation-scope
spec_ids: [050]
kind: gap
status: deferred
---

## What the specification says

Compute loan calculations and projected payments from the transaction facts.

## The problem

The pricing record does not yet model all payment allocations or conditional adjustable-rate projections. A scheduled component record must not stand in for evidence of rate changes, fees paid by others or credits.

## What this step did (the working assumption, the more restrictive reading)

The initial calculation record accepts a complete fixed-rate monthly schedule and complete borrower-paid fee allocations. It records the input fact versions. It accepts fees included in the note face and fixed-rate mortgage insurance with explicit evidence. It accepts a specific credit against a cash-paid non-finance fee. It refuses credits against finance charges or financed fees and adjustable projections with mortgage insurance. It refuses nonprepaid finance fees. Signed prepaid interest requires a matching one-advance dated APR schedule. Combined dated evidence with mortgage insurance or multiple advances needs review. The adjustable-rate path requires a sourced index and contract caps. Its conditional bounds support one periodic cap and a lifetime ceiling and floor. Other cap and payment structures need review.

## Proposed change to the specification

Define the evidence and allocation rules for each unsupported case. Verify the calculated results and projected ranges against the governing disclosures.

## Resolution

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.
