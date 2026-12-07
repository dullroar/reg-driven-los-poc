---
id: e05-acceptance-fca-at14-business-exemption
spec_ids: ["AT-14", "AR-13"]
kind: gap
status: applied
---
## What the specification says

AT-14: at a real estate transaction value of $250,000.01, AR-13 gives a licensed or certified appraiser. The section 5 parameter table gives a business-loan exemption of $1,000,000 or less, if the loan does not depend on the sale or the rental of real estate (12 CFR 614.4260(c)(2)).

## The problem

The scenario `s03-farm-real-estate` is an agricultural loan. The repayment source is farm income and does not depend on real estate. At $250,000.01 the exemption applies, so AR-13 correctly gives `valuation`. AT-14 does not say that the exemption must not apply.

## What this step did

The code is not changed. The test of AT-14 sets `depends_on_real_estate_rental` to `Y` on the repayment source `s03-rs-1` before the second and third cases. The exemption then does not apply, and the test shows the thresholds of the specification. This is the more restrictive reading.

## Proposed change

Add to the Given of AT-14: "and the loan depends on the rental of real estate, or no business-loan exemption applies". The operator decides.

## Resolution

Applied (revision 2). Section 11, test AT-14: the thresholds hold when the loan depends on the rental of real estate, or when no business-loan exemption applies. The test in the code already sets `depends_on_real_estate_rental` to `Y`.
