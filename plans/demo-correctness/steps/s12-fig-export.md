---
id: s12-fig-export
status: pending
depends_on: [s11-fig-layout]
touches:
  - src/los/reports
  - src/los/operations
  - src/los/web
  - tests/reports
  - tests/api
  - tests/web
  - data/demo
  - docs/institution
lane: none
gate: python3 scripts/dev.py test tests/reports tests/api tests/web -k 'hmda or lar or filing or transmittal'
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Verify the complete register and keep the filing claim accurate

## Change

Finish item 12 with a fictional golden transmittal line and register records. Include two applicants, a denial, and a lawful exemption. Exercise build, lock, download, draft and validation through HTTP. Keep an export marked draft when a required fact is absent, a code is invalid, the guide for that year is unavailable or an edit remains unresolved. Use the applicable year's published edits. No live submission is part of the demo.

## Done when

An independent parser verifies the text file against the guide. A complete synthetic example has the right columns, identities and valid codes. Invalid and incomplete records give a useful, field-specific reason on the screen. Any content-validation claim names the edits actually run.

## Record

Record the gate, result and date. If work stops, record the remaining work below.

## Resume notes

(none)
