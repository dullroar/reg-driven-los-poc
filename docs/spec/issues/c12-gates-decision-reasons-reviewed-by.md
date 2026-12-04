# Issue: the catalog has no fact for the review of adverse reasons (G-04)

Step: c12-gates-decision. Specification: 7.3 G-04, requirement 023.

## What the specification says

G-04 needs "reasons selected from the code set and reviewed against the file". The data model (section 3.11) has
no attribute that records who reviewed the reasons.

## What the step builds

The step adds the attribute `credit_decision.reasons_reviewed_by` (a record: a list of user IDs). It is in
`data/reference/attributes.d/c12-gates-decision.csv`. Gate G-04 blocks until the list holds a user who is not a
decider (`decided_by`). This is the more restrictive reading.

## Other open points that the step settled on the restrictive side

- Alert status: an absent `alert_status`, or one other than `none`, needs at least one red flag, and each red flag
  needs a disposition. The specification does not say what an absent status means.
- Borrower: a party with primary liability, or with no `liability` fact, counts as a borrower for the identity check.
- Review-rights text: G-04 checks the parameters `review_request_days` and `ecoa_agency_name_address`. The N-01
  template holds the text. The parameter `institution_address` that N-01 prints is not in the reference data, so
  the rendering of N-01 stops until the operator sets it. G-04 does not check it.

## Proposed change

Add `reasons_reviewed_by` to section 3.11 of the specification. The operator decides.
