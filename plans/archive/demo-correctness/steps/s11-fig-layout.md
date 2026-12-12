---
id: s11-fig-layout
status: done
depends_on: [s10-screens]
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
gate: python3 scripts/dev.py test tests/reports tests/api tests/db -k 'hmda or lar or transmittal' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T23:26:19Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Map every FIG field and code for the filing year

## Read first

- `plans/archive/role-pilot/reference/hmda-lar-fields.md`: the fields of the 2027 guide. `plans/archive/demo-correctness/reference/hmda-fig-edits.md`: the editions of the guide, the file format, the check digit of the loan identifier and the edits. You have no web access. These two notes are your source.
- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, items 9 and 12.
- Specification section 4 (the HMDA register) and `data/reference/hmda_fig_codes.csv`.

## Change

Implement revision 3 item 12, including related item 9. Use the FFIEC Filing Instructions Guide for the data collection year. Start with the pilot's archived hmda-lar-fields reference. Record the official guide version and effective year. Build a field-by-field map for the transmittal sheet and loan/application register. Include position, type, valid codes, conditional applicability and allowed missing/exempt values. Identify applicant and co-applicant explicitly. Store transmittal-sheet fields as institution data. Cover denial reason mappings where the guide requires them. Preserve old records and report the fields still missing.

Before using the pilot's 2027 demo date, identify the guide for the year the action was taken. Use the published 2026 FIG for 2026 data. If a later guide is unavailable, show which year can be validated and which remains draft.

## Added by the owner decisions of 2026-12-09

- Later steps of this plan add data that the register needs: the originator identifier (step `b03-organization`), the cost fields of the Closing Disclosure (step `t10-hmda-cost-fields`) and the debt-to-income ratio (step `t11-dti`). Until then, give each of those positions a precise missing-data error. Record the list of those positions under "Record".

## Done when

Every position in the applicable official layouts maps to a source or a precise missing-data error. Tests compare the order, count, codes, applicant roles and conditional fields to expectations derived from the guide. A changed field count or a swapped applicant fails.

## Record

Record the gate, result and date. If work stops, record the remaining work below.

## Resume notes

- Read the [filing source audit](../records/hmda-filing-source-audit.md). Check the exact reporting-year edits and keep parser claims separate from the official guide.
