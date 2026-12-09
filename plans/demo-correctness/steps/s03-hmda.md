---
id: s03-hmda
status: pending
depends_on: [s02-intake]
touches:
  - src/los/rules/ar08_hmda.py
  - src/los/rules
  - data/reference
  - src/los/operations
  - src/los/web
  - data/demo
  - data/seed
  - tests/fixtures
  - tests/rules/test_ar08.py
  - tests/api
  - tests/web
lane: none
gate: python3 scripts/dev.py test tests/rules/test_ar08.py tests/api tests/web -k 'hmda or agricultural_property'
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Decide HMDA coverage from loan purpose and property use

## Change

AR-01 gives the purpose of the proceeds. Record the primary use of the real property securing the dwelling, with its evidence and effective date. Reuse an existing fact only if its meaning fits. Under comment 3(c)(9)-1 either agricultural test can exclude. Do not infer the land use from a mailing address or a borrower's occupation. Preserve AR-07's independent monitoring and valuation decisions. Supply the fact for the illustrated portfolio. Leave an unknown fact unresolved when it can change the result.

## Done when

With other facts fixed, consumer-purpose credit secured by a home on a working farm is excluded. A home on residential land is reportable for the demo reporter. Agricultural proceeds on residential land are excluded. A missing decisive property fact asks for evidence. Re-evaluation updates the register and the mark.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
