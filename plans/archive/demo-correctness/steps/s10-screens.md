---
id: s10-screens
status: done
depends_on: [a04-flood-escrow]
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
  - docs/job-aids
lane: none
gate: python3 scripts/check_api_parity.py && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-09T22:51:38Z"
evidence: gate passed 2026-12-09 (driver-verified)
---

# Show the institution's local time and give a usable path from a mark

## Read first

- `plans/archive/demo-correctness/plan.md`, the row of this finding in "Findings that change the demo" ("Local time and the next action").
- `docs/spec/issues/s01-spec-revision-3-code-followups.md`, item 16.
- `plans/archive/role-pilot/reference/screen-standard.md`: the standard for text that a person reads.
- Specification section 7.5.

## Change

Format every visible instant in the institution zone, including the header, history, notices, reports and form defaults. Reuse the existing zone contract through the permitted layer. Keep date-only deadlines and birth dates as calendar dates. Keep the offset in machine records. Label the time zone where needed, including the repeated hour. Put the selected loan's reason, missing fact and responsible role within reach of the mark. Link the cited paragraph to its official text. Preserve the existing matrix, role permissions, shapes and text. Use a short scope label for green marks and simulated documents.

For revision 3 item 16 inventory displayed citations on the dashboard, rationales, deadlines and trace pages. Test that each link resolves to the correct section or paragraph on an official host. Use local mapping tests in CI and record a separate live link check.

## Added by the owner decisions of 2026-12-09

- Steps `d01` to `d04` build the 15 screen ideas of the owner later. Do not build them here.
- If a walk of a job aid changes, change the walk file in `docs/job-aids/walks/`. Step `a16-checkpoint` makes the images again.

## Done when

The same instant as Z and as an offset displays the same hour and date across midnight, summer, winter and a DST fold. Test a date-only input. Use a 1280-wide desktop and keyboard only to follow one red mark through its reason, its authority and the next action or role. The examiner can read the same evidence.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
