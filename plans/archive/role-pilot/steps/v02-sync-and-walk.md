---
id: v02-sync-and-walk
status: done
depends_on: [v01-system-test, g06-reader-documents, s02-gist-sync-3]
touches:
  - docs/api.md
  - docs/openapi.json
  - docs/data-dictionary.md
  - docs/traceability.md
  - data/reference/system_tables.csv
  - docs/job-aids/images
  - .github/workflows/test.yml
  - tests/tools/test_check_docs.py
  - plans/archive/role-pilot/records/final-checks.md
  - docs/what-this-proves.md
  - docs/walkthrough/01-fact-pattern.md
  - docs/walkthrough/02-one-rule-ar03.md
  - docs/walkthrough/03-a-deadline-dl01.md
  - docs/walkthrough/04-a-gate-g05.md
  - docs/walkthrough/05-a-notice-n01.md
  - data/reference/system_tables.d/v02-sync-and-walk.csv
  - tests/api/operation_roles.d/v02-sync-and-walk.csv
lane: none
gate: python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 scripts/check_api_parity.py --docs && python3 scripts/check_docs.py reader && python3 scripts/check_docs.py walkthrough && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/trace.py coverage --strict && python3 scripts/trace.py reqs --strict && python3 scripts/check_ci.py && python3 scripts/spec_sync.py check && python3 scripts/dev.py run -- python tools/capture_screens.py --all && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 scripts/check_terms.py docs/job-aids docs/glossary.md src/los/web/templates && test -s plans/archive/role-pilot/records/final-checks.md && python3 test-cases/run.py && python3 scripts/check_context.py && python3 scripts/dev.py check
agent: claude
fallback: claude
claimed_by: claude sonnet
claimed_at: "2026-12-08T20:04:31Z"
evidence: gate passed 2026-12-08 (driver-verified)
---
# Make each generated document current, add the checks to CI, and run each walk and each check one more time

## Why

Many steps added operations, attributes and tables. The rule of this plan was that no step changes a generated document, so that steps in parallel do not conflict. This step makes each generated document current and runs each check of the plan together.

## Read first

- The records of steps `g01-openapi` and `g02-data-dictionary`: the two scripts.
- `scripts/trace.py` (the command `matrix`), `scripts/check_docs.py`, `scripts/check_ci.py`, `.github/workflows/test.yml`.

## Change

- Run `python3 scripts/dev.py run -- python scripts/gen_api_docs.py`. It writes `docs/openapi.json` and the table of operations in `docs/api.md`.
- Add to `data/reference/system_tables.csv` a description for each table and each column that the plan added. Then run `python3 scripts/gen_data_dictionary.py`.
- Replace the table in `docs/traceability.md` with the output of `python3 scripts/trace.py matrix`. Keep the text above it.
- Add two steps to `.github/workflows/test.yml`, after the step for the API routes: the check of the API documents (`gen_api_docs.py --check`, through `python3 scripts/dev.py run`) and the check of the data dictionary. Add the check of the job aids with no browser (`tools/capture_screens.py --check`). Do not remove or weaken a step. `python3 scripts/check_ci.py` must pass.
- Run each walk: `python3 scripts/dev.py run -- python tools/capture_screens.py --all`. Each image is new, from the product as it is now.
- If `python3 scripts/check_docs.py walkthrough` finds an excerpt that is not exact, copy that excerpt again from its source file and check that the text around it is still true. Do not change the source file or the check.
- Make the numbers in `docs/what-this-proves.md` (tests, system test cases and the like) equal to the counts of this run. Change no other text of that file.
- Run the gate. Write `plans/archive/role-pilot/records/final-checks.md`: each command of the gate with its result and the date, the count of tests, of system test cases, of operations, of walks and of images.
- If a check fails because a part of the product is wrong, do not repair the product here. Write the failed check under "Resume notes". The orchestrator opens a repair step.

## Do not change

- The product. A check, to make it pass. Files outside `touches`. The `gate` command.

## Done when

- Each generated document is equal to what its script makes.
- The gate passes.

## Record

- 2026-12-08: each command of the gate passed. `plans/archive/role-pilot/records/final-checks.md` has each result and the counts.
- The test workflow has three new steps: the API documents, the data dictionary and the job aids with no browser. `tests/tools/test_check_docs.py` proves that these three commands are in the workflow.
- For later steps: `python3 scripts/dev.py check` took 16 minutes on this day. Give the gate enough time.

## Resume notes

(none)
