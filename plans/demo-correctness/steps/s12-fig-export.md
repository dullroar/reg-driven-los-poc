---
id: s12-fig-export
status: pending
depends_on: [s11-fig-layout]
touches:
  - src/los
  - data/reference
  - data/seed
  - data/demo
  - tests
  - test-cases
  - docs/spec/issues
  - docs/spec/deferred.csv
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
  - docs/glossary.md
  - docs/institution
lane: none
gate: python3 scripts/dev.py test tests/reports tests/api tests/web -k 'hmda or lar or filing or transmittal' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Verify the complete register and keep the filing claim accurate

## Read first

- `plans/demo-correctness/reference/hmda-fig-edits.md`: the file format and each syntactical and validity edit. Run only edits that the note lists. Name the edits that the product runs.
- `plans/archive/role-pilot/reference/hmda-lar-fields.md`.
- The record of step `s11-fig-layout`.

## Change

Finish item 12 with a fictional golden transmittal line and register records. Include two applicants, a denial, and a lawful exemption. Exercise build, lock, download, draft and validation through HTTP. Keep an export marked draft when a required fact is absent, a code is invalid, the guide for that year is unavailable or an edit remains unresolved. Use the applicable year's published edits. No live submission is part of the demo.

## Done when

An independent parser verifies the text file against the guide. A complete synthetic example has the right columns, identities and valid codes. Invalid and incomplete records give a useful, field-specific reason on the screen. Any content-validation claim names the edits actually run.

## Record

Record the gate, result and date. If work stops, record the remaining work below.

## Resume notes

- Read the [filing source audit](../records/hmda-filing-source-audit.md). The lawful exemption fixture needs separate evidence of institution eligibility. A valid code alone is not evidence.
