# The risk rating scale and the decision inputs

Step: c08-decision. Specification: 3.11 (`credit_decision.risk_rating`), IC-1, requirement 199.

## Gap

The step file says that risk ratings are the integers 1 (best) to 14 on a PD scale. The code set `credit_decision.risk_rating` has only the grades 1 to 5.

The specification does not say how a decision stores the term set of an approval. The facts of a credit request do not hold a payment amount.

## Reading that was built

- `record_decision` accepts a risk rating from 1 to 14. The delegations use the same scale (`weakest_risk_rating`). The decision writes the fact `credit_decision.risk_rating` only when the rating is a code of the code set (1 to 5). The event EV-10 always keeps the rating.
- A later step must widen the code set to 14 grades, or define the 1 to 5 grades as a map to the PD scale.
- An approval needs all seven term fields. The facts give the amount, the rate, the dates, the accrual basis and the payment frequency. The caller gives the rest in `approved_terms` (for example `payment_amount`). A missing field refuses the decision.
- Gate G-03 is not written yet. `record_decision` calls it when a registry entry for it exists at call time. Until then, the controls CD-1, IC-1 and IC-2 are the only checks.
