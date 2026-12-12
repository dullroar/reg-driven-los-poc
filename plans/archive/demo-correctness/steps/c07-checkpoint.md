---
id: c07-checkpoint
status: done
depends_on: [c06-mla-terms]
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
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates && python3 scripts/check_docs.py reader && python3 scripts/check_docs.py walkthrough && python3 scripts/check_context.py && test -s test-cases/results/cycle-6-summary.md
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-10T23:56:46Z"
evidence: gate passed 2026-12-10 (driver-verified)
---

# Checkpoint C: make the documents, the walks and the system test current after RESPA and the Military Lending Act

## Read first

- The record of each step from `c01` to `c06`.
- `test-cases/README.md`; `docs/job-aids/README.md`; `docs/what-this-proves.md`.

## Change

- Run each command of the gate. Repair the cause of each failure in the smallest way. The RESPA escrow IDs that step `t07-escrow-estimate` builds are not built yet: for each one, add a row to `docs/spec/deferred.csv` with the reason "built by step t07-escrow-estimate of plan demo-correctness". That step removes the rows.
- Make `docs/traceability.md` again. In `docs/what-this-proves.md`, say that RESPA and the Military Lending Act are built for origination, and name the regimes that stay set aside.
- Run the walks. Change the walk files, the job aid text and the images where a screen changed. Add the new notices to the job aid of the role that sends them.
- Add black-box cases to `test-cases/`: a covered and an exempt RESPA loan, a covered borrower with a MAPR above the limit, and a covered borrower on a home loan. Write `test-cases/results/cycle-6-run.md` and `test-cases/results/cycle-6-summary.md`.
- Do not change the specification. Write an issue file if it is wrong.

## Done when

- Each command of the gate passes.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
