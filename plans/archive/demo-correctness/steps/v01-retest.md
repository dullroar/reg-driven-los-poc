---
id: v01-retest
status: done
depends_on: [z02-reader-documents, o01-gist]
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
  - docs/spec/gist-sync.json
lane: none
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates && python3 scripts/check_docs.py reader && python3 scripts/check_docs.py walkthrough && python3 scripts/check_context.py && python3 scripts/spec_sync.py check && python3 scripts/check_issues.py --closed && test -s test-cases/results/cycle-9-summary.md && test -s plans/archive/demo-correctness/records/final-checks.md
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T13:37:26Z"
evidence: gate passed 2026-12-12 (driver-verified)
---

# Run the tour and record what the automated evidence shows

## Read first

- `plans/archive/demo-correctness/plan.md`: each finding, each owner decision and the phase table.
- The records of the checkpoint steps `a16`, `b07`, `c07`, `d05` and `t14`.
- `test-cases/README.md` and `docs/demo-script.md`.

## Change

Regenerate changed reference documents and screenshot assets through the existing tools. Run all job-aid walks, each on a new demonstration. Repeat the existing 20-minute tour. Add black-box cases for each changed regulatory result. Reconcile the list of revision 3 follow-ups in `plan.md` against the implementation and flag remaining limits in the tour at the point of use. Record image revision, expected and actual results, and failures. Record automated evidence only. Record human usability as not verified (decision D-15).

## Added by the owner decisions of 2026-12-09

- You cannot start a container. Run each walk with `python3 scripts/dev.py run -- python tools/capture_screens.py --all`, which makes a new demonstration for each walk. Step `v02-container-audit` runs the walks against a container.
- Decision D-15: people test the product in a separate plan after this one. Do not ask a person, and do not write that a person tried a task. Write in the record that human usability is not verified by this plan.
- Write the system test record `test-cases/results/cycle-9-run.md` and the summary `test-cases/results/cycle-9-summary.md`. Write `plans/archive/demo-correctness/records/final-checks.md` with each command of the gate and its result.
- Do not change `docs/spec/gist-sync.json` by hand. It is in `touches` only because the copy to the gist changed it in step `o01-gist`.

## Done when

Each regression has an independent expected result, and all walks finish. Screenshot evidence shows the date, reason and next action. The HMDA file stays draft while its FIG mapping is incomplete. The record makes no claim that a person tried a task.

## Record

Run the gate. Record the command, date and result in `evidence`. If work stops, record the next action below.

## Resume notes

(none)
