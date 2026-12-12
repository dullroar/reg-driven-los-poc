---
id: t06-finance-charge-evidence-limits
spec_ids: [050]
kind: gap
status: deferred
---

## What the specification says

Classify finance charges under Regulation Z from the facts.

## The problem

The existing fee facts do not identify all evidence needed for each exclusion or for the timing of a charge. Existing fixtures use a payee-based flag. That flag is not proof of a Regulation Z classification. The evidence model does not yet cover every special exclusion or every shared payment.

## What this step did (the working assumption, the more restrictive reading)

The partial implementation marks legacy decisions unverified. A new evidence-based decision reports missing proof. It keeps a supported included amount and the timing of that amount separate from the FCA effective-interest-rate flag. It does not establish that a legacy result is a valid finance charge.

## Proposed change to the specification

Define the required evidence, payer allocations and supported special exclusions for each fee type. Require review when the facts do not support a decision.

## Resolution

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.
