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

Applied for the origination demo under D-8 in `a04-flood-escrow`. The original AR-16 assessment keeps the policy and form evidence. The rule projects each policy and building, joins the collateral links and policies, then joins the credit request. One known requirement controls. Otherwise any unresolved evidence keeps the answer unknown. A credit override does not change the original rule result or its versioned form facts, and it does not itself settle a statutory notice duty.

`escrow_exception_basis` is the single uniform basis when one exists. `escrow_exception_bases` retains the underlying policy decisions and all supported bases per credit request. A qualifying association policy only excepts its own coverage. If an additional borrower policy supplies required coverage, escrow still applies to that policy unless another exception covers it.

N-07 describes an escrow that is required now or one that may become required during the loan term. That notice is written and accompanies N-06 for the same credit request. Its delivery is distinct from the evidence of N-06 receipt. Unresolved applicability is neither an exemption nor proof that escrow is required now. The small-lender and July transition checks use the documented lender profile. This step does not implement servicing after a loss of an exception or the optional escrow offer for the historical loans in paragraph (d). See [12 CFR 614.4935](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-S/section-614.4935), [Appendix A model clauses](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-S/appendix-Appendix%20A%20to%20Subpart%20S%20of%20Part%20614), and the D-8 check in `plans/archive/demo-correctness/records/a01-source-audit.md`.
