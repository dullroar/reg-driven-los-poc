---
id: systest-s01-flood-escrow
spec_ids: [AR-16, DL-29, N-07, "164"]
kind: unclear
status: applied
---
## What the specification says

Section 3.12 says that `flood_determination.escrow_required` and `escrow_exception_basis` are derived values that AR-16 sets. DL-29 applies when "escrow is required or may become required". Section 8 says that N-07 stops when AR-16 does not set `escrow_required`.

## The problem

- AR-16 gives a result for each collateral link. The attribute is on the flood determination of a collateral. A collateral can have more than one link. The specification does not say how to join the results.
- When AR-16 is `indeterminate`, the specification does not say what value the attribute has. It does not say if N-07 can go out for a loan whose escrow "may become required".
- An approved override of AR-16 does not say what value the attribute has.
- The code set of `escrow_exception_basis` (`none`, `small_loan`, `small_lender`, `other`) does not hold the escrow exceptions that AR-16 item 7 gives.

## What this step did (the working assumption)

- The engine writes `escrow_required` on the latest flood determination of the collateral when it stores an AR-16 determination.
- One link that is a designated loan with escrow gives `true`. Else one `indeterminate` link gives `Unknown`, never `false`. Else the value is `false`.
- N-07 does not go out while the value is `Unknown`. This is the more restrictive reading: the system does not tell a borrower that federal law requires an escrow before the rule decides it. DL-29 stays open and gate G-05 stays blocked.
- N-07 reads the latest flood determination of each collateral and names each property that needs the escrow.
- The engine writes the value from the result of the rule, not from an override.
- The step does not write `escrow_exception_basis`.

## Proposed change

State in section 5 (AR-16) how the results of the links of one collateral join, and what the value is for an `indeterminate` result and for an override. State in section 8 if N-07 can go out when the escrow may become required. Align the code set of `escrow_exception_basis` with AR-16 item 7.

## Resolution

Applied in revision 4 under owner decision D-8. The specification records the policy and the distinct source predicates. Implementation and tests follow in the named product step. See `plans/demo-correctness/records/a01-source-audit.md` for qualifications and counsel questions.
