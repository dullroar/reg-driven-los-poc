---
id: v01-retest
status: pending
depends_on: [s13-override, o01-gist]
touches:
  - docs/demo-script.md
  - docs/what-this-proves.md
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
  - docs/traceability.md
  - docs/job-aids
  - test-cases
  - tests/fixtures
  - data/demo
  - plans/demo-correctness/records
lane: none
gate: python3 scripts/dev.py check && python3 scripts/check_context.py && python3 scripts/check_api_parity.py --docs && python3 scripts/spec_sync.py check && python3 test-cases/run.py
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Run the tour and record what an independent reader can do

## Change

Regenerate changed reference documents and screenshot assets through the existing tools. Run all eight job-aid walks against a fresh demo container, resetting its fictional data between walks. Repeat the existing 20-minute tour. Add black-box cases for each changed regulatory result. Reconcile the s01 list below against the implementation and flag remaining limits in the tour at the point of use. Record image revision, expected and actual results, and failures. Ask a fresh reader to find a bad mark, explain it and identify the next permitted act. Record human observation separately from automated evidence. If nobody tries it, record human usability as unverified.

## Done when

Each regression has an independent expected result, and all walks finish. Screenshot evidence shows the date, reason and next action. The HMDA file stays draft while its FIG mapping is incomplete. Any claim about staff usability names the tasks actually observed.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
