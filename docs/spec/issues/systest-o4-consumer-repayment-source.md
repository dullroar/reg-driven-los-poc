---
id: systest-o4-consumer-repayment-source
spec_ids: [AR-13, "016", "053"]
kind: unclear
status: applied
---
## What the specification says

AR-13 sets the type of the collateral evaluation from the transaction value. A business loan of $1,000,000 or less that does not depend on the sale or cash rent of real estate as its primary repayment source needs only a valuation. When the transaction value is more than $250,000 and the real estate supports the principal repayment source, the income and debt-servicing capacity of the property must be documented (§ 614.4265(c)).

## The problem

In system test case HP-01, a consumer home loan of 285,000 gives `indeterminate` for AR-13 until a rank 1 repayment source is on file. The business-loan exemption can not apply to a consumer loan. So the repayment source does not change the evaluation type of this loan.

The rule also uses the repayment source to decide the income documentation of § 614.4265(c). The specification does not limit that sentence to business loans. It does not say if it applies to a consumer home loan.

## What this step did (the working assumption, the more restrictive reading)

The code is not changed. For each transaction value more than $250,000, AR-13 needs the rank 1 repayment source, for a consumer loan too. Without it the result is `indeterminate`.

## Proposed change to the specification

State in AR-13 if the income documentation of § 614.4265(c) applies to a consumer loan. If it does not apply, say that AR-13 needs the repayment source only for a loan that can be a business loan.

## Resolution

Applied in revision 4 under owner decision D-5. The specification records the policy and the distinct source predicates. Implementation and tests follow in the named product step. See `plans/demo-correctness/records/a01-source-audit.md` for qualifications and counsel questions.
