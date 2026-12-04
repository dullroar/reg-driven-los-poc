---
id: c12-gates-decision-reasons-reviewed-by
spec_ids: ["G-04", "023", "3.11"]
kind: gap
status: applied
---
## What the specification says

G-04 needs "reasons selected from the code set and reviewed against the file". Section 3.11 has no attribute that records who reviewed the reasons.

## The problem

Without an attribute, the gate cannot test the review. Three other points were open: the meaning of an absent `alert_status`, who counts as a borrower for the identity check, and which parameters G-04 checks for the review-rights text.

## What this step did

The step added the attribute `credit_decision.reasons_reviewed_by` (a record: a list of user IDs). G-04 blocks until the list holds a user who is not in `decided_by`. Other readings, on the restrictive side:

- An absent `alert_status`, or one other than `none`, needs at least one red flag, and each red flag needs a disposition.
- A party with primary liability, or with no `liability` fact, counts as a borrower for the identity check.
- G-04 checks the parameters `review_request_days` and `ecoa_agency_name_address`. The N-01 template holds the text. The parameter `institution_address` is not in the reference data, so N-01 stops until the operator sets it. G-04 does not check it.

## Proposed change

Add `reasons_reviewed_by` to section 3.11. The operator decides.

## Resolution

Applied. Section 3.11 has the attribute `reasons_reviewed_by`. The data work for `institution_address` is in `c20-spec-revision-1-institution-address-parameter`. The other readings stay in the code as the restrictive choice.
