---
id: s09-flood
status: pending
depends_on: [s08-rights]
touches:
  - src/los/rules
  - src/los/workflow
  - src/los/services
  - src/los/operations
  - data/reference
  - tests/rules/test_ar16.py
  - tests/workflow
  - tests/api
  - tests/acceptance
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar16.py tests/workflow tests/acceptance tests/api -k flood
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Apply the flood-insurance minimum once across the loan

## Change

Use the agency's Amount 6 example. Count each covered building once, including across collateral links. Apply each applicable NFIP and insurable-value limit, then the outstanding loan balance once to the combined amount. Retain evidence of coverage on every required building. A stricter institutional limit is a separate policy. For an unsupported allocation, show that review is needed. Keep the working single-building path.

## Done when

The FCA example with three buildings worth $100,000 each and a $150,000 balance requires $150,000 in total whether represented by one link or several. A policy that omits a required building still fails. An exempt structure or a missing insurable value does not silently satisfy G-05/G-06.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
