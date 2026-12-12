---
id: t14-checkpoint
status: done
depends_on: [t13-disclosure-screens]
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
gate: python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates && python3 scripts/check_docs.py reader && python3 scripts/check_docs.py walkthrough && python3 scripts/check_context.py && test -s test-cases/results/cycle-8-summary.md
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-12T10:15:59Z"
evidence: gate passed 2026-12-12 (driver-verified)
---

# Checkpoint T: make the documents, the walks and the system test current after TRID and ability to repay

## Read first

- The record of each step from `t01` to `t13`.
- `test-cases/README.md`; `docs/job-aids/README.md`; `docs/extending.md`, Part 1 item 5.

## Change

- Run each command of the gate. Repair the cause of each failure in the smallest way.
- Make `docs/traceability.md` again. Make the numbers and the limits of `docs/what-this-proves.md` true: the disclosures have the content and not the official layout.
- Run the walks. Change the walk files, the job aid text and the images where a screen changed.
- Add black-box cases to `test-cases/`: a tolerance excess with its refund, an irregular APR, a corrected Closing Disclosure with a new waiting period, a debt-to-income ratio, and a loan that fails the qualified mortgage test. Write `test-cases/results/cycle-8-run.md` and `test-cases/results/cycle-8-summary.md`.
- Do not change the specification. Write an issue file if it is wrong.

## Done when

- Each command of the gate passes.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

- On December 12, 2026, the [cycle 8 run](../../../../test-cases/results/cycle-8-run.md) passed all 61 HTTP cases with 2,935 calls. The five new cases passed both alone and in that run.
- All eight browser walks passed and the image reference check passed. The strict traces found 218 completed coverage IDs and 213 built requirements, with 27 deferred. The focused acceptance selection passed 97 tests. See the [check record](../records/t14-progress.md).
- On December 12, 2026, the driver ran the full gate on `98b5f32`. All 4,947 tests, 23 subtests, 61 HTTP cases, 2,935 HTTP calls and eight browser walks passed. The strict traces and the catalog, parameter, rule, issue, parity, document, image reference, term, context and scope checks passed. The driver merged the step at `601656d`.

## Resume notes

(none)
