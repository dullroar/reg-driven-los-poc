---
id: t09-closing-disclosure-settlement-evidence
spec_ids: [N-08, 070]
kind: gap
status: deferred
---

## What the specification says

The Closing Disclosure states actual terms and settlement costs. Its cash to
close table compares the last Loan Estimate with the final transaction amounts.
A corrected disclosure can start a new waiting period.

## The problem

The current data model does not establish the full settlement transaction
balance or the allocation of every charge among the borrower, seller and other
payers. The Loan Estimate is an estimate. It does not establish these actual
amounts. A change in a fee does not by itself establish the APR for the actual
payment schedule or the rate that corresponds to the disclosed finance charge.

## What this step did (the working assumption, the more restrictive reading)

Do not infer final settlement balances, payer allocations or an APR tolerance
result from estimates alone. Review missing evidence before a complete Closing
Disclosure or a corrected disclosure decision is represented as established.
The existing summary remains a summary until the settlement evidence and the
complete disclosure are connected.

## Proposed change to the specification

Define the source, validation and versioning of settlement balances, payer
allocations, finance charges and the related payment schedule. Define how a
corrected disclosure links its evidence to the same credit request and to the
previous disclosure.

## Resolution

Deferred. Keep the working limits and evidence review described above. The owner and counsel must resolve the proposed change before extending the supported path. A recorded or simulated result alone does not prove the missing evidence.
