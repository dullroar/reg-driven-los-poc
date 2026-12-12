---
id: d01-plain-rule-pages
status: done
depends_on: [c07-checkpoint]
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
gate: python3 scripts/dev.py test tests/web tests/api -k 'trace or stop or plain' && python3 scripts/dev.py check && python3 scripts/check_catalog.py && python3 scripts/check_parameters.py && python3 scripts/check_rule_reads.py && python3 scripts/check_issues.py && python3 scripts/check_api_parity.py --docs && python3 scripts/dev.py run -- python scripts/gen_api_docs.py --check && python3 scripts/gen_data_dictionary.py --check && python3 test-cases/run.py
agent: codex
fallback: codex
claimed_by: codex gpt-6.1-terra
claimed_at: "2026-12-11T01:19:25Z"
evidence: gate passed 2026-12-11 (driver-verified)
---

# Show a rule in plain words first, and say the next step on a stop screen

## Read first

- `plans/archive/role-pilot/records/container-audit.md`, the list "Ideas for the owner (not built)": ideas 1 and 5. `plans/archive/demo-correctness/reference/owner-decisions.md`, row D-14.
- `plans/archive/role-pilot/reference/screen-standard.md`.
- The pages in `src/los/web/templates/spec/` and the stop pages that a gate shows.

## Change

- Write the tests first. Give each new test a name that the `-k` expression of the gate selects. A gate that selects no test fails.
- On the trace page of a rule or a gate, show the plain rule text and its citations first. Put the Python source and the tests in a fold that is closed at the start. An examiner can still open it.
- A stop screen says the next step in plain words, for example "Ask the Loan Officer to order the valuation". It names the role that can do the step.
- The stop for approval authority names the limit that the decision exceeds, with both amounts.
- New data for a screen comes from an operation. Add the operation first, with its API test.
- Where a walk changes, change the walk file in `docs/job-aids/walks/`.

## Done when

- A test of each stop screen finds the next step and the role in the page text.
- A test of a trace page finds the rule text before the source, and the source inside a closed fold.

## Record

Run the gate. Record the command, date and result in `evidence`. Write the decisions that later steps need below this line. If work stops, record the next action below.

## Resume notes

(none)
