---
id: systest-o4-consumer-repayment-source
spec_ids: [AR-13, "016", "053"]
kind: unclear
status: applied
---
## What the specification says

AR-13 sets the type of the collateral evaluation from the transaction value. A business loan of $1,000,000 or less that does not depend on the sale or cash rent of real estate as its primary repayment source needs only a valuation. When the transaction value is more than $250,000 and the real estate supports the principal repayment source, the income and debt-servicing capacity of the property must be documented (§ 614.4265(c)).

## The problem

In system test case HP-01, a consumer home loan of 285,000 gave `indeterminate` for AR-13 until a rank 1 repayment source was on file. The file did not claim the business-loan exemption. The source was not needed to decide the evaluation type of that loan.

The rule also uses the repayment source to decide the income documentation of § 614.4265(c). The specification does not limit that sentence to business loans. It does not say if it applies to a consumer home loan.

## What this step did (the working assumption, the more restrictive reading)

The code is not changed. For each transaction value more than $250,000, AR-13 needs the rank 1 repayment source, for a consumer loan too. Without it the result is `indeterminate`.

## Proposed change to the specification

State in AR-13 if the income documentation of § 614.4265(c) applies to a consumer loan. If it does not apply, say that AR-13 needs the repayment source only for a loan that can be a business loan.

## Resolution

Applied in revision 4 under owner decision D-5 and implemented in `a09-evaluation-type`. A 285,000 consumer home request with no exemption claim gets its evaluation type without a primary repayment source. The business-loan exemption needs an explicit claim and recorded evidence of the borrower category. Regulation Z purpose alone does not establish that category. A qualifying claim needs evidence that the primary source does not depend on sale or cash rental of real estate. The fact that it does not depend on sale of the loan's collateral alone does not establish the broader test. [12 CFR 614.4240(e)](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-F/section-614.4240) and [12 CFR 614.4260(c)(2)](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-F/section-614.4260).

The property income and debt-servicing documentation duty is separate. It can apply regardless of loan purpose. The modeled test reads the role of the specific real estate and considers both regulatory paths. If the evidence is missing, the duty stays unresolved even when the evaluation type is known. The compliance view calls for review when the duty is unresolved or when the product has not verified the analysis it requires. This step does not add a new credit or closing gate for that proof. [12 CFR 614.4265(c)–(d)](https://www.ecfr.gov/current/title-12/chapter-VI/subchapter-B/part-614/subpart-F/section-614.4265).

The `fca_business_loan_evidence` record has `category` and `reference` keys. The supported category values are `business_entity`, `farming_individual` and `not_business`. The `income_capacity_basis` record has Boolean keys `integral_to_primary_repayment`, `supports_primary_repayment`, `rental_market_appeal` and `integral_to_agricultural_or_aquatic_operation`. Both records use `reference` for the supporting document identifier. The statutory lien fact is recorded separately on the collateral link.
