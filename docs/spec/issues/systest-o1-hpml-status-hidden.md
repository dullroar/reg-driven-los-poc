---
id: systest-o1-hpml-status-hidden
spec_ids: [AR-05, G-05, AT-08, "133", "134"]
kind: unclear
status: applied
---
## What the specification says

AR-05 gives the test for a higher-priced mortgage loan (HPML): coverage, lien, size and rate spread. The same rule decides escrow, the appraisal and the second appraisal. The second appraisal depends on the date and the price of the seller's acquisition, and on the date and the price of the consumer's contract. AT-08 gives the rate boundary of HPML.

## The problem

AR-05 has one outcome for the HPML status and for the second appraisal. In system test case EC-02, the APR is 8.050 and the APOR is 6.550. The rate spread of 1.500 already makes the loan an HPML. But the rule answers `indeterminate` until the seller facts and the contract facts are on file. Those facts decide only the second appraisal. A user sees `indeterminate` when "HPML, second appraisal not yet decided" is true.

The specification does not say if the rule can give the HPML status while a part of its result is not decided.

The case records the four facts before it reads AR-05. To see the behavior, run AR-05 before those facts are on file.

## What this step did (the working assumption, the more restrictive reading)

The code is not changed. For a purchase of a dwelling that needs an HPML appraisal, absent seller or contract facts give `indeterminate`. An `indeterminate` determination blocks G-05.

## Proposed change to the specification

State in AR-05 which of these is correct:

- The outcome is `indeterminate` until each part of the result is decided.
- The outcome gives the HPML status. A separate value says that the second appraisal is not yet decided. This value still blocks G-05.

## Resolution

Applied in revision 4 under owner decision D-2. The specification records the policy and the distinct source predicates. Implementation and tests follow in the named product step. See `plans/demo-correctness/records/a01-source-audit.md` for qualifications and counsel questions.
