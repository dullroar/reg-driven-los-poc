---
id: s12-fig-export
status: done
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
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T23:53:42Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Verify the complete register and keep the filing claim accurate

## Read first

- `plans/archive/demo-correctness/reference/hmda-fig-edits.md`: the file format and each syntactical and validity edit. Run only edits that the note lists. Name the edits that the product runs.
- `plans/archive/role-pilot/reference/hmda-lar-fields.md`.
- The record of step `s11-fig-layout`.

## Change

Finish item 12 with a fictional golden transmittal line and register records. Include two applicants, a denial, and a lawful exemption. Exercise build, lock, download, draft and validation through HTTP. Keep an export marked draft when a required fact is absent, a code is invalid, the guide for that year is unavailable or an edit remains unresolved. Use the applicable year's published edits. No live submission is part of the demo.

## Done when

An independent parser verifies the text file against the guide. A complete synthetic example has the right columns, identities and valid codes. Invalid and incomplete records give a useful, field-specific reason on the screen. Any content-validation claim names the edits actually run.

## Record

Record the gate, result and date. If work stops, record the remaining work below.

- Use the published 2026 or 2027 v1.0 edit index for the year of the action. The local review names each check it runs and each published syntactical or validity edit it does not run. A missing fact, an invalid value, withheld data or an unrun edit keeps the output in draft. No live filing or platform certification is part of this step.
- The distinct fictional credit union establishes its simulated closed-end origination and insurance evidence before it elects the paired cost exemption. This example does not establish an exemption for the demonstration Farm Credit institution. The independent positional tests do not depend on the product formatter.
- The remaining application data gaps from the layout step are fields 73 through 77 (t10-hmda-cost-fields), field 80 (t11-dti) and field 95 (b03-organization), when the field applies. The independent local check and the quarter lock do not supply this data.

## Resume notes

- Read the [filing source audit](../records/hmda-filing-source-audit.md). The lawful exemption fixture needs separate evidence of institution eligibility. A valid code alone is not evidence.
