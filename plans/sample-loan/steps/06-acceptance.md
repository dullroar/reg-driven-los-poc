---
id: 06-acceptance
status: pending
depends_on: [04-page, 05-docker]
touches:
  - plans/sample-loan
  - plans/AGENTS.md
  - memory
lane: none
gate: python3 scripts/secret_guard.py --tracked && python3 scripts/plan_preflight.py --all && python3 scripts/check_context.py && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_docs.py reader && python3 scripts/dev.py run -- python tools/capture_screens.py --check && python3 test-cases/run.py
test_level: full
claimed_by: ""
claimed_at: ""
evidence: ""
---

# Run the full checks on the plan head and record the result

## Change

- Run the gate. Repair a failure in the smallest way, in the step that caused it: open that step again and record why.
- `memory/`: add one memory file, `sample-loan.md`, with the gist "Read me when: you need an example loan for a document, a test or a demonstration". It names the application number, the portfolio file, the walk and the root page. Run `python3 scripts/build_indexes.py`.
- Do not move the plan to `plans/archive/`. The owner does this after the merge.

## Do not change

- The `gate` command. A test, to make it pass.

## Done when

- The gate passes on the plan head.

## Record

Set `status: done`. Fill `evidence` with the gate command, the result and the date.

## Resume notes

(none)
