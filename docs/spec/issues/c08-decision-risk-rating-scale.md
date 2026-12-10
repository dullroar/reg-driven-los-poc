---
id: c08-decision-risk-rating-scale
spec_ids: ["3.11", "IC-1", "199", "042"]
kind: gap
status: applied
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

Applied to the specification in B01. The accepted demo policy uses one 1–14 decision and delegation ordering. The existing decision-grade codes remain. The explicit borrower PD code set gains grades 6 through 14. A facility's LGD and actual exposure classification are separate evidence, not outcomes silently inferred from the nominal map. Historical numeric LGD ratings keep their original values.

The runtime now uses the exact 1–14 catalog for new decisions and delegation comparisons. Every accepted
decision records the grade as a fact as well as in EV-10. The views label the map as a current demo nominal
class and keep the original booking snapshot unchanged. A separate assessment records the named analyst's
borrower, request and documentary evidence. It does not verify the evidence independently or supply a missing
historical decision grade from the current map.

The calibration and verification gap remains in [b01-lgd-calibration](./b01-lgd-calibration.md).
