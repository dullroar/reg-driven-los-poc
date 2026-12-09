---
id: s11-fig-layout
status: pending
depends_on: [s10-screens]
touches:
  - docs/institution
  - data/reference
  - src/los/db
  - src/los/reports
  - src/los/operations
  - tests/reports
  - tests/api
  - tests/db
lane: none
gate: python3 scripts/dev.py test tests/reports tests/api tests/db -k 'hmda or lar or transmittal'
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Map every FIG field and code for the filing year

## Change

Implement revision 3 item 12, including related item 9. Use the FFIEC Filing Instructions Guide for the data collection year. Start with the pilot's archived hmda-lar-fields reference. Record the official guide version and effective year. Build a field-by-field map for the transmittal sheet and loan/application register. Include position, type, valid codes, conditional applicability and allowed missing/exempt values. Identify applicant and co-applicant explicitly. Store transmittal-sheet fields as institution data. Cover denial reason mappings where the guide requires them. Preserve old records and report the fields still missing.

Before using the pilot's 2027 demo date, identify the guide for the year the action was taken. Use the published 2026 FIG for 2026 data. If a later guide is unavailable, show which year can be validated and which remains draft.

## Done when

Every position in the applicable official layouts maps to a source or a precise missing-data error. Tests compare the order, count, codes, applicant roles and conditional fields to expectations derived from the guide. A changed field count or a swapped applicant fails.

## Record

Record the gate, result and date. If work stops, record the remaining work below.

## Resume notes

(none)
