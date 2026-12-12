---
id: d05-checkpoint
status: done
depends_on: [d04-form-polish]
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
  - plans/archive/demo-correctness/records
lane: none
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates && python3 scripts/check_docs.py reader && python3 scripts/check_docs.py walkthrough && python3 scripts/check_context.py && test -s test-cases/results/cycle-7-summary.md && test -s plans/archive/demo-correctness/records/screen-ideas.md
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T17:21:25Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Checkpoint D: make the job aids and the walks current after the screen changes

## Read first

- `plans/archive/role-pilot/records/container-audit.md`, the list "Ideas for the owner (not built)".
- The record of each step from `d01` to `d04`.
- `docs/job-aids/README.md`; `tools/capture_screens.py`.

## Change

- Run each command of the gate. Repair the cause of each failure in the smallest way.
- Run each walk. Change each walk file and each job aid so that the text, the steps and the images agree with the screens.
- Write `plans/archive/demo-correctness/records/screen-ideas.md`: one row for each of the 15 ideas, with the step that built it, the test that proves it and the page where a person sees it.
- Write `test-cases/results/cycle-7-run.md` and `test-cases/results/cycle-7-summary.md`.

## Done when

- Each of the 15 ideas has a row with a test.
- Each command of the gate passes.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- 2026-12-11: The driver ran the full gate above on `41dea1e`. All 4,569 tests, 23 subtests, 56 HTTP system cases, and eight browser walks passed. The strict trace, document, scope, and secret checks passed. The driver regenerated ten screenshots during the replay.
- The [screen ideas record](../records/screen-ideas.md) maps each of the 15 ideas to a test and page. The [cycle 7 summary](../../../../test-cases/results/cycle-7-summary.md) links the generated system report. This is automated evidence only.

## Resume notes

(none)
