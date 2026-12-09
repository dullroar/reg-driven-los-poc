---
id: a16-checkpoint
status: pending
depends_on: [a15-notice-followups]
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
  - README.md
  - docs/README.md
  - docs/what-this-proves.md
  - docs/extending.md
  - docs/demo-script.md
  - docs/regulatory-reporting.md
  - docs/architecture.md
  - docs/run-with-docker.md
  - docs/traceability.md
  - docs/walkthrough
  - docs/job-aids
  - plans/demo-correctness/records
lane: none
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates && python3 scripts/check_docs.py reader && python3 scripts/check_docs.py walkthrough && python3 scripts/check_context.py && test -s test-cases/results/cycle-4-summary.md
agent: claude
fallback: claude
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Checkpoint A: make the documents, the walks and the system test current after the corrections

## Read first

- `plans/demo-correctness/plan.md`: the findings and the decisions D-1 to D-10.
- The record of each step from `s02-intake` to `a15-notice-followups`.
- `test-cases/README.md`; `docs/job-aids/README.md`; `memory/api-documents-stay-current.md`.

## Change

- Run each command of the gate. Repair the cause of each failure in the smallest way.
- Two checks failed before this plan started (2026-12-09): `python3 scripts/check_docs.py reader` (two lines of `docs/traceability.md` were stale) and `python3 scripts/check_docs.py walkthrough` (the code block at line 95 of `docs/walkthrough/07-a-change-in-the-law.md` was not an exact excerpt of `tests/controls/test_ic_7.py`). Repair both here.
- Make `docs/traceability.md` again with `python3 scripts/trace.py matrix`. Make the numbers of `docs/what-this-proves.md` true.
- Run the walks. Where a screen changed, change the walk file and the job aid text, and make the images again.
- Add one black-box case to `test-cases/` for each changed regulatory result of this phase: the eight findings of `plan.md` and the decisions D-2 to D-10. Each case has an expected result that does not come from the code.
- Write `test-cases/results/cycle-4-run.md` and `test-cases/results/cycle-4-summary.md`.
- Do not change the specification. If a check fails because the specification is wrong, write an issue file.

## Done when

- Each command of the gate passes.
- Each ID of the specification has code and a test (`trace.py coverage --strict`).

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
