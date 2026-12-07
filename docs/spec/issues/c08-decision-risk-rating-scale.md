---
id: c08-decision-risk-rating-scale
spec_ids: ["3.11", "IC-1", "199", "042"]
kind: gap
status: deferred
---
## What the specification says

Section 3.11 has `credit_decision.risk_rating`. The code set has the grades 1 to 5. The step file of c08-decision says that risk ratings are the integers 1 (best) to 14 on a PD scale.

## The problem

The two scales differ. The specification does not say how a decision stores the term set of an approval. The facts of a credit request do not hold a payment amount.

## What this step did

- `record_decision` accepts a risk rating from 1 to 14. The delegations use the same scale (`weakest_risk_rating`). The decision writes the fact `credit_decision.risk_rating` only when the rating is a code of the code set (1 to 5). The event EV-10 always keeps the rating.
- An approval needs all seven term fields. The caller gives those that the facts lack in `approved_terms` (for example `payment_amount`). A missing field refuses the decision.
- Gate G-03 is called when a registry entry for it exists at call time.

## Proposed change

Widen the code set to 14 grades, or define 1 to 5 as a map to the PD scale.

## Resolution

Deferred. The rating scale is an institution choice. Section 3.11 now says so, and says that the proof of concept has 1 to 5 and that the decision step accepts 1 to 14. The institution must set the scale and the data step must widen the code sets, or define the map, before real use.
